"""BDD for complete native coverage, snapshot upgrades and exact version delivery."""
from concurrent.futures import ThreadPoolExecutor
import copy
import dataclasses
import hashlib
import io
import json
import os
from pathlib import Path
import tracemalloc
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import test_ios_preparation as harness
import test_ios_native_labels as label_harness
import test_ios_server as engine_harness
from ios_server import preparation as prep, native_tables as rules, native_registry as registry
from ios_server.table_codec import (
    BatchedMasterRowDecoder,
    CipherRowSpan,
    MasterRowDecoder,
    SerialMasterRowDecoder,
    append_master,
    master_rows,
    normalize_master,
    patch_master,
    validate_master,
)
from ios_server.table_delivery import serve


class CompleteTableCodecs(unittest.TestCase):
    def test_given_native_registry_when_inspected_then_cover_all_registered_cipher_and_text_families(self):
        doc,digest=registry.definitions()
        self.assertEqual(digest,rules.REGISTRY_SHA256)
        self.assertEqual(len(doc['tables']),364)
        self.assertEqual(sum(t.localized for t in rules.TABLES),145)
        self.assertEqual(sum(not t.localized and t.cipher=='ecb' for t in rules.TABLES),62)
        self.assertEqual(sum(not t.localized and t.cipher=='cbc' for t in rules.TABLES),157)
        for table in rules.LABEL_INPUT_TABLES:
            full=rules.BY_NAME[table.name]
            self.assertEqual((full.token,full.key,full.localized),(table.token,table.key,table.localized))

    def test_given_ecb_json_master_when_patched_then_preserve_padding_and_untouched_lines(self):
        raw=harness.master('fixture1',[{'id':'1','value':'old'},{'id':'2','value':'keep'}],mode='ecb')
        def update(row):
            if row['id']=='1': row['value']='new'
            return row
        out,changed=patch_master(raw,'fixture1',update,mode='ecb')
        rows=master_rows(out,'fixture1',mode='ecb')
        self.assertEqual(changed,1)
        self.assertEqual([row[2] for row in rows],[False,True])
        self.assertEqual(rows[0][1]['value'],'new')
        self.assertEqual(out.splitlines()[1],raw.splitlines()[1])
        self.assertNotIn(b'\r',out)
        with self.assertRaises(ValueError): master_rows(raw,'fixture1',mode='cbc')

    def test_given_passthrough_master_when_normalized_then_retain_encrypted_records_and_reject_mixed_cipher(self):
        for mode in ('cbc','ecb'):
            raw=harness.master('fixture1',[{'id':'1'},{'id':'2'}],mode=mode)
            self.assertEqual(normalize_master(raw,'fixture1',mode=mode).splitlines(),raw.splitlines())
        mixed=harness.master('fixture1',[{'id':'1'}])+harness.master('fixture1',[{'id':'2'}],mode='ecb')
        for mode in ('cbc','ecb'):
            with self.assertRaises(ValueError): normalize_master(mixed,'fixture1',mode=mode)

    def test_given_many_master_rows_when_checked_or_normalized_then_do_not_retain_decoded_table(self):
        # Wide rows make accidental retention of the decoded catalogue visible.
        rows = [{f'field{j}': str(i * 100 + j) for j in range(32)} for i in range(2048)]
        for mode in ('cbc', 'ecb'):
            raw = harness.master('fixture1', rows, mode=mode)
            for operation in (normalize_master, validate_master):
                with self.subTest(mode=mode, operation=operation.__name__):
                    tracemalloc.start()
                    try:
                        out = operation(raw, 'fixture1', mode=mode)
                        _, peak = tracemalloc.get_traced_memory()
                    finally:
                        tracemalloc.stop()
                    expected = raw.replace(b'\r\n', b'\n') if operation == normalize_master else None
                    self.assertEqual(out, expected)
                    # Includes encoded lines/output; excludes input/fixture setup.
                    self.assertLess(peak, 3 * len(raw) + 1024 * 1024)

    def test_given_mixed_padding_and_outer_whitespace_when_validated_then_keep_eager_reader_and_exact_lines(self):
        for mode in ('cbc', 'ecb'):
            lines = harness.master('fixture1', [{'id': '1'}, {'id': '2'}], mode=mode).splitlines()
            # Preserve str.splitlines() behavior, including uncommon ASCII breaks.
            raw = b' \t' + lines[0] + b' \v\f\x1c\x1d\x1e\r\n\t' + lines[1] + b'\t\r'
            self.assertIsNone(validate_master(raw, 'fixture1', mode=mode))
            out = master_rows(raw, 'fixture1', mode=mode)
            self.assertIsInstance(out, list)
            self.assertEqual([row[1] for row in out], [{'id': '1'}, {'id': '2'}])
            self.assertEqual([row[2] for row in out], [False, True])
            self.assertEqual(normalize_master(raw, 'fixture1', mode=mode), b'\n'.join(lines) + b'\n')

    def test_given_large_encrypted_master_when_validated_then_bound_temporary_text_allocations(self):
        for mode in ('cbc', 'ecb'):
            record = harness.master('fixture1', [{'id': '1', 'value': 'x' * 768}], mode=mode)
            raw = record * 4096
            for source in (raw, bytearray(raw)):
                with self.subTest(mode=mode, source=type(source).__name__):
                    tracemalloc.start()
                    try:
                        self.assertIsNone(validate_master(source, 'fixture1', mode=mode))
                        _, peak = tracemalloc.get_traced_memory()
                    finally:
                        tracemalloc.stop()
                    self.assertEqual(source, raw)
                    # Input is allocated before tracing. Validation needs records,
                    # not a second table-sized string and a list of every line.
                    self.assertLess(peak, 512 * 1024)

    def test_given_long_records_and_ascii_breaks_when_read_then_keep_exact_rows_and_padding(self):
        rows = [{'id': str(i), 'value': 'x' * size} for i, size in enumerate((1, 100003, 777, 200009))]
        for mode in ('cbc', 'ecb'):
            lines = harness.master('fixture1', rows, mode=mode).splitlines()
            for separator in (b'\n', b'\r', b'\r\n', b'\v', b'\f', b'\x1c', b'\x1d', b'\x1e'):
                raw = b' \t' + (separator + b'\t').join(lines) + b' \t' + separator
                for source in (raw, bytearray(raw)):
                    with self.subTest(mode=mode, separator=separator, source=type(source).__name__):
                        self.assertIsNone(validate_master(source, 'fixture1', mode=mode))
                        decoded = master_rows(source, 'fixture1', mode=mode)
                        self.assertEqual([row for _, row, _ in decoded], rows)
                        self.assertEqual([double for _, _, double in decoded], [False, True, False, True])
                        self.assertEqual(normalize_master(source, 'fixture1', mode=mode), b'\n'.join(lines) + b'\n')
                        self.assertEqual(source, raw)

    def test_given_invalid_tail_when_validated_then_reject_every_row_before_returning(self):
        for mode in ('cbc', 'ecb'):
            good = harness.master('fixture1', [{'id': '1'}], mode=mode)
            non_object = harness.master('fixture1', [['not an object']], mode=mode)
            for bad in (b'', b' \t\r\n', b'not-base64\n', good + b'AAAA\n',
                        good + b'!\n', good + b'\xff', good + non_object):
                for operation in (validate_master, normalize_master, master_rows):
                    with self.subTest(mode=mode, operation=operation.__name__), self.assertRaises(ValueError):
                        operation(bad, 'fixture1', mode=mode)
            transform = Mock()
            with self.assertRaises(ValueError):
                patch_master(good + b'!\n', 'fixture1', transform, mode=mode)
            transform.assert_not_called()
        with self.assertRaisesRegex(ValueError, 'Unsupported native master cipher'):
            validate_master(good, 'fixture1', mode='unknown')

    def test_given_duplicate_token_or_bad_cipher_when_registry_loads_then_fail_visibly(self):
        doc,_=registry.definitions()
        for change in ('token','cipher'):
            candidate=copy.deepcopy(doc);names=list(candidate['tables'])
            if change=='token': candidate['tables'][names[0]]['token']=candidate['tables'][names[1]]['token']
            else: candidate['tables'][names[0]]['cipher']='unknown'
            with patch.object(Path,'read_bytes',return_value=json.dumps(candidate).encode()),self.assertRaises(ValueError):
                registry.definitions()

    def test_given_batch_edges_and_oversized_row_when_decoded_then_match_serial_oracle(self):
        self.assertTrue(dataclasses.is_dataclass(CipherRowSpan))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            CipherRowSpan('x', 0, 16).line = 'y'
        rows = [
            {'id': '0', 'v': 'a'},
            {'id': '1', 'v': 'b' * 40},
            {'id': '2', 'v': 'c' * 200},  # oversized when batch_bytes=64
            {'id': '3', 'v': 'd'},
            {'id': '4', 'v': 'e' * 16},
        ]
        serial = SerialMasterRowDecoder()
        batched = BatchedMasterRowDecoder(batch_bytes=64)
        self.assertIsInstance(serial, object)
        for mode in ('cbc', 'ecb'):
            lines = harness.master('fixture1', rows, mode=mode).splitlines()
            raw = b'\r\n\r\n' + b'\r\n'.join(lines) + b'\r\n \t\r\n'
            with self.subTest(mode=mode):
                expected = master_rows(raw, 'fixture1', mode=mode, row_decoder=serial)
                actual = master_rows(raw, 'fixture1', mode=mode, row_decoder=batched)
                self.assertEqual(actual, expected)
                self.assertEqual(
                    normalize_master(raw, 'fixture1', mode=mode, row_decoder=batched),
                    normalize_master(raw, 'fixture1', mode=mode, row_decoder=serial),
                )

    def test_given_malformed_row_before_staging_error_when_batched_then_preserve_serial_error_ordering(self):
        serial = SerialMasterRowDecoder()
        batched = BatchedMasterRowDecoder(batch_bytes=64 * 1024)
        for mode in ('cbc', 'ecb'):
            bad_json = harness.master('fixture1', [['not-an-object']], mode=mode)
            good = harness.master('fixture1', [{'id': '1'}], mode=mode)
            for trailing in (b'not-base64!\n', b'AAAA\n'):
                raw = bad_json + trailing
                with self.subTest(mode=mode, trailing=trailing):
                    with self.assertRaisesRegex(ValueError, 'Native master row must be a JSON object'):
                        master_rows(raw, 'fixture1', mode=mode, row_decoder=serial)
                    with self.assertRaisesRegex(ValueError, 'Native master row must be a JSON object'):
                        master_rows(raw, 'fixture1', mode=mode, row_decoder=batched)
            for empty in (b'', b' \t\r\n'):
                with self.subTest(mode=mode, empty=empty):
                    with self.assertRaisesRegex(ValueError, 'no rows'):
                        master_rows(empty, 'fixture1', mode=mode, row_decoder=batched)
            with self.subTest(mode=mode, case='valid_before_staging_error'):
                for trailing in (b'not-base64!\n', b'AAAA\n'):
                    with self.assertRaises(ValueError):
                        master_rows(good + trailing, 'fixture1', mode=mode, row_decoder=batched)

    def test_given_concurrent_decoders_when_run_across_modes_then_remain_isolated_and_exact(self):
        serial = SerialMasterRowDecoder()
        batched = BatchedMasterRowDecoder(batch_bytes=128)
        cases = []
        for mode in ('cbc', 'ecb'):
            rows = [{'id': str(i), 'v': 'x' * (i * 11)} for i in range(12)]
            raw = harness.master('fixture1', rows, mode=mode)
            cases.append((mode, raw, master_rows(raw, 'fixture1', mode=mode, row_decoder=serial)))

        def decode_one(item):
            mode, raw, expected = item
            got = master_rows(raw, 'fixture1', mode=mode, row_decoder=batched)
            return got == expected

        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(decode_one, cases * 6))
        self.assertTrue(all(results))


class CompleteTablePreparation(unittest.TestCase):
    setUp=harness.NativePreparation.setUp
    fixture=harness.NativePreparation.fixture
    source=harness.NativePreparation.source
    pointer=harness.NativePreparation.pointer
    assert_shared=harness.NativePreparation.assert_shared
    saved=label_harness.NativeLabelPreparation.saved

    def version_file(self): return Path(self.config.engine_environment()['VERSION_TABLE_XML'])

    def test_given_invalid_final_passthrough_row_when_prepared_then_keep_published_generation(self):
        self.fixture()
        prep.prepare_data(self.config)
        before = self.pointer().read_bytes()
        for mode in ('cbc', 'ecb'):
            table = next(t for t in rules.TABLES if not t.localized and t.cipher == mode
                         and t.name not in {r.name for r in (*rules.CORE_TABLES, *rules.ECONOMY_TABLES)})
            original = self.source(table).read_bytes()
            self.source(table).write_bytes(original + b'not-base64\n')
            try:
                with self.assertRaises(ValueError):
                    prep.prepare_data(self.config)
                self.assertEqual(self.pointer().read_bytes(), before)
                self.assertIsNotNone(prep.load_prepared(self.config))
            finally:
                self.source(table).write_bytes(original)

    def test_given_full_build_when_batched_then_match_serial_oracle_bytes_versions_index_and_failures(self):
        from ios_server.native_inputs import collect
        from ios_server.native_tables import build, build_localized, build_masters, english_versions, validate
        from ios_server.update_tables import prepare as prepare_update_tables
        self.fixture()
        sources, records, _, context, labels = collect(self.config)
        kwargs = dict(labels=labels, economy=context['economy']['settings'], floors=records['registry']['versions'])
        batched_out = build(sources, 1, **kwargs)
        serial_out = build(sources, 1, **kwargs, row_decoder=SerialMasterRowDecoder())
        self.assertEqual(batched_out, serial_out)
        outputs, versions, changes = batched_out
        self.assertIsNone(validate(outputs, versions))
        self.assertIsNone(validate_master(outputs[rules.QUEST.name], rules.QUEST.key))
        self.assertEqual(normalize_master(outputs[rules.QUEST.name], rules.QUEST.key), outputs[rules.QUEST.name])
        self.assertEqual(english_versions(outputs[rules.INDEX.name]), {t.name: versions[t.name] for t in rules.TEXT_TABLES})
        loc_out, loc_chg, loc_res = build_localized(sources, 1, labels=labels, floors=records['registry']['versions'])
        loc_ver = {name: item.version for name, item in loc_res.items()}
        bm_out, bm_chg = build_masters(sources, loc_out, loc_chg, loc_ver, economy=context['economy']['settings'])
        self.assertEqual(bm_out[rules.INDEX.name], outputs[rules.INDEX.name])
        self.assertEqual(bm_chg[rules.QUEST.name], changes[rules.QUEST.name])
        upd_out = {rules.BY_NAME['F_UNIT_MST'].name: harness.master(rules.BY_NAME['F_UNIT_MST'].key, [{'3HriTp6B': '100000105'}]),
                   rules.BY_NAME['F_GACHA_SELECT_UNIT_MST'].name: harness.master(rules.BY_NAME['F_GACHA_SELECT_UNIT_MST'].key, [{'3HriTp6B': '100000105'}])}
        upd_chg = {name: 0 for name in upd_out}
        self.assertIsNone(prepare_update_tables(upd_out, upd_chg, (rules.BY_NAME['F_UNIT_MST'], rules.BY_NAME['F_GACHA_SELECT_UNIT_MST']), select_limited=False))
        index_rows = {row['a4hXTIm0']: row for _, row, _ in master_rows(outputs[rules.INDEX.name], rules.INDEX.key)}
        for table in rules.TABLES:
            if table.localized:
                raw = outputs[table.name]
                self.assertEqual(index_rows[table.name]['00zAYGYS'], str(versions[table.name]))
                self.assertEqual(index_rows[table.name]['zptmZGqa'], hashlib.md5(raw).hexdigest())
                self.assertEqual(index_rows[table.name]['MLOSu5E0'], str(len(raw)))
        corrupt = dict(sources)
        corrupt[rules.QUEST.name] = (sources[rules.QUEST.name][0], sources[rules.QUEST.name][1] + b'not-base64!\n')
        for decoder in (None, SerialMasterRowDecoder()):
            with self.subTest(decoder=type(decoder).__name__), self.assertRaises(ValueError):
                build(corrupt, 1, **kwargs, row_decoder=decoder)

    def test_given_full_364_table_corpus_when_inspected_then_match_serial_oracle_and_detect_non_label_tampering(self):
        import revival_summons
        from ios_server import native_inputs, native_text

        self.fixture()
        revival_summons.catalogue.cache_clear()
        self.addCleanup(revival_summons.catalogue.cache_clear)

        retain = ('F_RESOURCE_MST', 'F_RESOURCE_VERSION_MST_LOCALIZE', 'F_RESOURCE_CHECKSUM_MST')
        inspected = native_inputs.inspect(self.config, retain_tables=retain)
        self.assertEqual(revival_summons.catalogue.cache_info().currsize, 0)
        self.assertEqual(set(inspected.retained_sources), set(retain))
        self.assertEqual(len(inspected.provenance['tables']), 364)

        collected = native_inputs.collect(self.config)
        self.assertEqual(revival_summons.catalogue.cache_info().currsize, 0)
        self.assertEqual(len(collected[0]), 364)
        self.assertEqual(
            (inspected.provenance, inspected.fingerprint, inspected.context, inspected.labels),
            (collected[1], collected[2], collected[3], collected[4]),
        )

        # Non-label localized table edit with identical size and mtime fails MD5 or changes fingerprint.
        non_label = next(t for t in rules.TABLES if t.localized and t.name not in native_text.SHIPPED_TEXT_TABLES)
        non_label_path = self.source(non_label)
        st = non_label_path.stat()
        orig_raw = non_label_path.read_bytes()
        edited_raw = harness.text(non_label.key, ['original^K33p^K33p'])
        self.assertEqual(len(edited_raw), len(orig_raw))
        non_label_path.write_bytes(edited_raw)
        os.utime(non_label_path, ns=(st.st_atime_ns, st.st_mtime_ns))
        with self.assertRaisesRegex(ValueError, 'checksum disagrees'):
            native_inputs.inspect(self.config)

        # Even if F_LOCALIZED_TEXT_MST is updated to match, inspect() detects the SHA-256 / fingerprint change.
        idx_path = self.source(rules.INDEX)
        idx_rows = [row for _, row, _ in master_rows(idx_path.read_bytes(), rules.INDEX.key)]
        for row in idx_rows:
            if row.get('a4hXTIm0') == non_label.name:
                row['zptmZGqa'] = hashlib.md5(edited_raw).hexdigest()
                row['MLOSu5E0'] = str(len(edited_raw))
        idx_path.write_bytes(harness.master(rules.INDEX.key, idx_rows))
        reindexed = native_inputs.inspect(self.config, retain_tables=retain)
        self.assertNotEqual(reindexed.fingerprint, inspected.fingerprint)
        self.assertNotEqual(
            reindexed.provenance['tables'][non_label.name]['sha256'],
            inspected.provenance['tables'][non_label.name]['sha256'],
        )

        # Symlink escaping shared data on a non-retained ECB master table is rejected.
        ecb_master = next(
            t for t in rules.TABLES
            if not t.localized and t.cipher == 'ecb'
            and t.name not in {r.name for r in (*rules.CORE_TABLES, *rules.ECONOMY_TABLES)}
        )
        ecb_path = self.source(ecb_master)
        outside = self.root / 'outside_ecb.dat'
        outside.write_bytes(ecb_path.read_bytes())
        ecb_path.unlink()
        ecb_path.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, 'escapes shared data'):
            native_inputs.inspect(self.config, retain_tables=retain)

    def test_given_complete_snapshot_when_projected_then_advertise_only_unique_published_versions(self):
        self.fixture();prep.prepare_data(self.config);pack=prep.load_prepared(self.config)
        spec={'c1qYg84Q':[{'a4hXTIm0':rules.INDEX.name,'wM9AfX6I':'999'},
            {'a4hXTIm0':rules.INDEX.name,'wM9AfX6I':'1'},{'a4hXTIm0':'F_UNKNOWN','wM9AfX6I':'2'}]}
        original=copy.deepcopy(spec);out=pack.project_versions(spec)
        self.assertEqual(spec,original)
        self.assertEqual(len(out['c1qYg84Q']),364)
        self.assertEqual({row['a4hXTIm0'] for row in out['c1qYg84Q']},rules.BY_NAME.keys())
        for row in out['c1qYg84Q']:
            self.assertIsNotNone(pack.lookup(rules.BY_NAME[row['a4hXTIm0']].path(row['wM9AfX6I'])))
        self.assertEqual(pack.manifest['preparation']['coverage']['unregistered_localized'],['F_TEXT_CRAFT'])

    def test_given_global_version_rows_when_prepared_versions_project_then_preserve_bootstrap_metadata(self):
        self.fixture(); prep.prepare_data(self.config); pack = prep.load_prepared(self.config)
        globals = [{'a4hXTIm0': name, 'wM9AfX6I': value, 'keep': 'canonical'} for name, value in (
            ('F_MST_VERSION', '1'), ('F_RSC_VERSION', '2'),
            ('F_APP_VERSION_IOS', '1167'), ('F_APP_VERSION_AND', '0'))]
        spec = {'c1qYg84Q': globals + [{'a4hXTIm0': 'F_UNKNOWN', 'wM9AfX6I': '99'}]}
        original = copy.deepcopy(spec)
        out = pack.project_versions(spec)
        self.assertEqual(spec, original)
        by_name = {row['a4hXTIm0']: row for row in out['c1qYg84Q']}
        for row in globals:
            self.assertEqual(by_name.get(row['a4hXTIm0']), row)
        self.assertEqual(set(by_name), set(rules.BY_NAME) | {row['a4hXTIm0'] for row in globals})
        self.assertEqual(len(by_name), len(out['c1qYg84Q']))
        for name, row in pack.manifest['tables'].items():
            self.assertEqual(by_name[name]['wM9AfX6I'], str(row['version']))

    def test_given_upfront_pack_size_differs_when_prepared_then_match_served_bytes_and_detect_source_changes(self):
        self.fixture()
        def write(name, rows):
            table = rules.BY_NAME[name]
            self.source(table).write_bytes(harness.master(table.key, rows, mode=table.cipher))
        resource = rules.BY_NAME['F_RESOURCE_MST']
        rows = [row for _, row, _ in master_rows(self.source(resource).read_bytes(), resource.key)]
        rows.append({'9ZCEWn0z': '900', '81fTkEDP': 'PRE_TUTO', '3LHdc6Qa': 'resources', 'pJ56sAEo': 'patched.cpk'})
        write(resource.name, rows)
        versions = rules.BY_NAME['F_RESOURCE_VERSION_MST_LOCALIZE']
        rows = [row for _, row, _ in master_rows(self.source(versions).read_bytes(), versions.key)]
        rows.append({'9ZCEWn0z': '900', 'OzT5lSz3': '5', '86SWOBTb': '6'})
        write(versions.name, rows)
        checksum = rules.BY_NAME['F_RESOURCE_CHECKSUM_MST']
        write(checksum.name, [{'9ZCEWn0z': '900', 'JwbkKrjA': '1', 'MLOSu5E0': '2', 'mYtcPkQQ': 'unchanged'}])
        base = self.native / 'common_lang/sd/resources/Ver5_patched.cpk'
        english = self.native / 'en/sd/resources/Ver6_patched.cpk'
        for path, raw in ((base, b'CPK base'), (english, b'CPK english')):
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
        prep.prepare_data(self.config); snapshot = prep.load_prepared(self.config)
        row = master_rows(snapshot.lookup(snapshot.manifest['tables'][checksum.name]['path']), checksum.key)[0][1]
        self.assertEqual(row, {'9ZCEWn0z': '900', 'JwbkKrjA': '8', 'MLOSu5E0': '11', 'mYtcPkQQ': 'unchanged'})
        vtable = rules.BY_NAME['F_RESOURCE_VERSION_MST_LOCALIZE']
        vrow = next(r for _, r, _ in master_rows(snapshot.lookup(snapshot.manifest['tables'][vtable.name]['path']), vtable.key)
                    if r.get('9ZCEWn0z') == '900')
        self.assertEqual((vrow['OzT5lSz3'], vrow['86SWOBTb']), ('210005', '210006'))
        self.assertEqual(set(snapshot.manifest['upfront_packs']), {'900:JwbkKrjA', '900:MLOSu5E0'})
        self.assertEqual(base.read_bytes(), b'CPK base'); self.assertEqual(english.read_bytes(), b'CPK english')
        stat_before = english.stat()
        english.write_bytes(b'CPK changed')  # same length & mtime; freshness must re-read all bytes
        os.utime(english, ns=(stat_before.st_atime_ns, stat_before.st_mtime_ns))
        self.assertEqual(english.stat().st_size, stat_before.st_size)
        self.assertEqual(english.stat().st_mtime_ns, stat_before.st_mtime_ns)
        self.assertFalse(prep.verify_data(self.config)['ok'])

    def upfront_pack(self):
        self.fixture()
        checksum = rules.BY_NAME['F_RESOURCE_CHECKSUM_MST']
        self.source(checksum).write_bytes(harness.master(checksum.key,
            [{'9ZCEWn0z': '1', 'JwbkKrjA': '1', 'MLOSu5E0': '0', 'mYtcPkQQ': '991'}]))
        path = self.native / 'common_lang/sd/resources/Ver8_resources.cpk'
        path.parent.mkdir(parents=True); path.write_bytes(b'CPK base')
        return path, checksum

    def test_given_background_summon_dependencies_when_prepared_then_preload_exact_packs_and_bind_sizes(self):
        self.fixture()
        resource, versions, checksums = (rules.BY_NAME[name] for name in
            ('F_RESOURCE_MST', 'F_RESOURCE_VERSION_MST_LOCALIZE', 'F_RESOURCE_CHECKSUM_MST'))
        rows = {t.name: [row for _, row, _ in master_rows(self.source(t).read_bytes(), t.key)]
                for t in (resource, versions, checksums)}
        cases = (('900', 'gacha', 'gacha1_common.cpk', 'common_lang', 'OzT5lSz3', 'JwbkKrjA'),
                 ('901', 'gacha', 'gacha1.cpk', 'en', '86SWOBTb', 'MLOSu5E0'),
                 ('902', 'monster', 'monster3_common.cpk', 'common_lang', 'OzT5lSz3', 'JwbkKrjA'),
                 ('903', 'gacha', 'unrelated.cpk', 'common_lang', 'OzT5lSz3', 'JwbkKrjA'))
        for identity, directory, name, locale, version_field, size_field in cases:
            rows[resource.name].append({'9ZCEWn0z': identity, '3LHdc6Qa': directory,
                                       'pJ56sAEo': name, '81fTkEDP': 'BACKGROUND'})
            rows[versions.name].append({'9ZCEWn0z': identity, version_field: '7'})
            rows[checksums.name].append({'9ZCEWn0z': identity, size_field: '1', 'mYtcPkQQ': 'android'})
            path = self.native / f'{locale}/sd/{directory}/Ver7_{name}'
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(b'CPK fixture')
        for table in (resource, versions, checksums):
            self.source(table).write_bytes(harness.master(table.key, rows[table.name]))
        before = {p: p.read_bytes() for p in self.config.data.rglob('*') if p.is_file()}
        prep.prepare_data(self.config); pack = prep.load_prepared(self.config)
        def published(table):
            return {row['9ZCEWn0z']: row for _, row, _ in
                    master_rows(pack.lookup(pack.manifest['tables'][table.name]['path']), table.key)
                    if '9ZCEWn0z' in row}
        resources, sizes = published(resource), published(checksums)
        ver_rows = published(versions)
        for identity, _directory, _name, _locale, version_field, field in cases[:3]:
            self.assertEqual(resources[identity]['81fTkEDP'], 'TUTO')
            self.assertEqual(sizes[identity][field], str(len(b'CPK fixture')))
            self.assertEqual(sizes[identity]['mYtcPkQQ'], 'android')
            self.assertIn(identity + ':' + field, pack.manifest['sources']['upfront']['files'])
            self.assertIn(identity + ':' + field, pack.manifest['upfront_packs'])
            self.assertEqual(ver_rows[identity][version_field], str(pack.manifest['upfront_packs'][identity + ':' + field]['version']))
        self.assertEqual(resources['903']['81fTkEDP'], 'BACKGROUND')
        self.assertEqual(sizes['903']['JwbkKrjA'], str(len(b'CPK fixture')))
        self.assertIn('903:JwbkKrjA', pack.manifest['sources']['upfront']['files'])
        self.assertIn('903:JwbkKrjA', pack.manifest['upfront_packs'])
        self.assertEqual(ver_rows['903']['OzT5lSz3'], str(pack.manifest['upfront_packs']['903:JwbkKrjA']['version']))
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_given_background_unit_art_movie_and_define_packs_when_prepared_then_promote_all_cpks_and_preserve_sounds(self):
        self.fixture()
        resource, versions, checksums = (rules.BY_NAME[name] for name in
            ('F_RESOURCE_MST', 'F_RESOURCE_VERSION_MST_LOCALIZE', 'F_RESOURCE_CHECKSUM_MST'))
        rows = {t.name: [row for _, row, _ in master_rows(self.source(t).read_bytes(), t.key)]
                for t in (resource, versions, checksums)}
        cases = (
            ('9400506', 'unit', 'unit1_sg_common.cpk', 'common_lang', 'OzT5lSz3', 'JwbkKrjA', '4', b'CPK sg unit', len(b'CPK sg unit'), ''),
            ('101004', 'unit', 'unit4_common.cpk', 'common_lang', 'OzT5lSz3', 'JwbkKrjA', '15', b'CPK drifted unit', 1, ''),
            ('1101022', 'unit', 'unit22.cpk', 'en', '86SWOBTb', 'MLOSu5E0', '1', b'CPK en unit', len(b'CPK en unit'), ''),
            ('101501', 'unit', 'LBMovie100000225_common.cpk', 'common_lang', 'OzT5lSz3', 'JwbkKrjA', '3', b'CPK movie', 1, ''),
            ('101689', 'unit', 'movie_sg2_common.cpk', 'common_lang', 'OzT5lSz3', 'JwbkKrjA', '1', b'CPK sg movie', len(b'CPK sg movie'), ''),
            ('116002', 'banner', 'banner2_common.cpk', 'common_lang', 'OzT5lSz3', 'JwbkKrjA', '2', b'CPK banner', len(b'CPK banner'), 'DEFINE'),
            ('12', 'sound/bgm', 'Bgm001.acb', 'common_lang', 'OzT5lSz3', 'JwbkKrjA', '5', b'ACB bgm', 1, 'GAME'),
        )
        for identity, directory, name, locale, version_field, size_field, version, payload, advertised, phase in cases:
            rows[resource.name].append({'9ZCEWn0z': identity, '3LHdc6Qa': directory,
                                        'pJ56sAEo': name, '81fTkEDP': phase})
            rows[versions.name].append({'9ZCEWn0z': identity, version_field: version})
            rows[checksums.name].append({'9ZCEWn0z': identity, size_field: str(advertised), 'mYtcPkQQ': 'android'})
            if name.endswith('.cpk'):
                path = self.native / f'{locale}/sd/{directory}/Ver{version}_{name}'
                path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(payload)
        for table in (resource, versions, checksums):
            self.source(table).write_bytes(harness.master(table.key, rows[table.name]))
        before = {p: p.read_bytes() for p in self.config.data.rglob('*') if p.is_file()}
        prep.prepare_data(self.config); pack = prep.load_prepared(self.config)
        def published(table):
            return {row['9ZCEWn0z']: row for _, row, _ in
                    master_rows(pack.lookup(pack.manifest['tables'][table.name]['path']), table.key)
                    if '9ZCEWn0z' in row}
        resources, sizes, ver_rows = published(resource), published(checksums), published(versions)
        # Unit art and DEFINE banner packs are promoted to TUTO; movies stay empty-phase, and all 6 CPKs are audited.
        promoted_ids = {'9400506', '101004', '1101022', '116002'}
        for identity, _dir, _name, _loc, vfield, sfield, version, payload, advertised, _phase in cases[:6]:
            key = identity + ':' + sfield
            self.assertEqual(resources[identity]['81fTkEDP'], 'TUTO' if identity in promoted_ids else '')
            self.assertEqual(sizes[identity][sfield], str(len(payload)))
            self.assertEqual(sizes[identity]['mYtcPkQQ'], 'android')
            self.assertIn(key, pack.manifest['sources']['upfront']['files'])
            if len(payload) == advertised:
                self.assertNotIn(key, pack.manifest['upfront_packs'])
                self.assertEqual(ver_rows[identity][vfield], version)
            else:
                self.assertIn(key, pack.manifest['upfront_packs'])
                self.assertEqual(ver_rows[identity][vfield], str(pack.manifest['upfront_packs'][key]['version']))
        # Sound (.acb) rows stay GAME and out of upfront collection.
        self.assertEqual(resources['12']['81fTkEDP'], 'GAME')
        self.assertNotIn('12:JwbkKrjA', pack.manifest['sources']['upfront']['files'])
        self.assertEqual(sizes['12']['JwbkKrjA'], '1')
        self.assertEqual(ver_rows['12']['OzT5lSz3'], '5')
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_given_exact_overlay_pack_when_prepared_then_size_and_provenance_follow_served_overlay(self):
        base, checksum = self.upfront_pack()
        overlay = self.config.data / 'overlay/common_lang/sd/resources/Ver8_resources.cpk'
        overlay.parent.mkdir(parents=True); overlay.write_bytes(b'CPK overlay')
        prep.prepare_data(self.config); snapshot = prep.load_prepared(self.config)
        row = master_rows(snapshot.lookup(snapshot.manifest['tables'][checksum.name]['path']), checksum.key)[0][1]
        self.assertEqual((row['JwbkKrjA'], row['mYtcPkQQ']), ('11', '991'))
        record = snapshot.manifest['sources']['upfront']['files']['1:JwbkKrjA']
        self.assertEqual(record['path'], overlay.relative_to(self.config.data).as_posix())
        self.assertEqual(record['sha256'], hashlib.sha256(b'CPK overlay').hexdigest())
        self.assertEqual(base.read_bytes(), b'CPK base')

    def test_given_escaping_upfront_pack_when_preparing_then_preserve_current_snapshot(self):
        base, _ = self.upfront_pack()
        prep.prepare_data(self.config); before = self.pointer().read_bytes()
        outside = self.root / 'outside.cpk'; outside.write_bytes(b'private')
        base.unlink(); base.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, 'escapes shared content'):
            prep.prepare_data(self.config)
        self.assertEqual(self.pointer().read_bytes(), before)
        self.assertEqual(outside.read_bytes(), b'private')

    def test_given_higher_registered_floor_when_prepared_then_advance_above_it_without_changing_source_identity(self):
        self.fixture();target=rules.ECONOMY_TABLES[0]
        path=self.version_file();text=path.read_text()
        path.write_text(text.replace('name="key'+target.name+'">10','name="key'+target.name+'">230010'))
        prep.prepare_data(self.config);pack=prep.load_prepared(self.config);entry=pack.manifest['tables'][target.name]
        self.assertEqual((entry['source_version'],entry['version_floor'],entry['version']),(10,230010,440010))
        self.assertTrue(prep.verify_data(self.config)['ok'])
        path.write_text(text)
        prep.prepare_data(self.config);new=prep.load_prepared(self.config)
        self.assertEqual(new.manifest['tables'][target.name]['version'],entry['version'])
        self.assertEqual(new.manifest['generation'], 25)
        self.assertTrue(prep.verify_data(self.config)['ok'])
        self.saved(2)
        prep.prepare_data(self.config);bumped=prep.load_prepared(self.config)
        self.assertGreater(bumped.manifest['tables'][target.name]['version'],entry['version'])

    def test_given_invalid_registrations_when_prepared_then_keep_active_snapshot(self):
        self.fixture();prep.prepare_data(self.config);before=self.pointer().read_bytes()
        path=self.version_file();original=path.read_text();name=rules.TABLES[0].name
        cases=[original.replace('<string name="key'+name+'">10</string>',''),
            original.replace('</map>','<string name="keyF_UNKNOWN">1</string></map>'),
            original.replace('</map>','<string name="key'+name+'">10</string></map>'),'<map>broken']
        for raw in cases:
            path.write_text(raw)
            with self.assertRaisesRegex(ValueError,'registry'):prep.prepare_data(self.config)
            self.assertFalse(prep.verify_data(self.config)['ok'])
            self.assertEqual(self.pointer().read_bytes(),before)
            self.assertIsNotNone(prep.load_prepared(self.config))

    def test_given_overflowing_version_floor_when_prepared_then_refuse_without_publishing(self):
        self.fixture();prep.prepare_data(self.config);before=self.pointer().read_bytes()
        path=self.version_file();name=rules.TABLES[0].name
        path.write_text(path.read_text().replace('name="key'+name+'">10','name="key'+name+'">2147483647'))
        with self.assertRaisesRegex(ValueError,'out of range'):prep.prepare_data(self.config)
        self.assertEqual(self.pointer().read_bytes(),before)

    def test_given_missing_passthrough_table_when_prepared_then_refuse_incomplete_coverage(self):
        self.fixture();prep.prepare_data(self.config);before=self.pointer().read_bytes()
        table=next(t for t in rules.TABLES if not t.localized and t.cipher=='ecb')
        self.source(table).unlink()
        with self.assertRaisesRegex(ValueError,'Missing native'):prep.prepare_data(self.config)
        self.assertEqual(self.pointer().read_bytes(),before)

    def test_given_unknown_source_token_when_prepared_then_do_not_silently_omit_it(self):
        self.fixture();prep.prepare_data(self.config);before=self.pointer().read_bytes()
        (self.native/'mst/Ver10_unknown0.dat').write_bytes(b'not an allowed table')
        with self.assertRaisesRegex(ValueError,'Unmapped native'):prep.prepare_data(self.config)
        self.assertEqual(self.pointer().read_bytes(),before)

    def test_given_undeclared_localized_index_entry_when_prepared_then_refuse_new_unknown_metadata(self):
        self.fixture();prep.prepare_data(self.config);before=self.pointer().read_bytes()
        rows=[row for _,row,_ in master_rows(self.source(rules.INDEX).read_bytes(),rules.INDEX.key)]
        rows.append({'a4hXTIm0':'F_TEXT_FUTURE','00zAYGYS':'1'})
        self.source(rules.INDEX).write_bytes(harness.master(rules.INDEX.key,rows))
        with self.assertRaisesRegex(ValueError,'Unmapped localized'):prep.prepare_data(self.config)
        self.assertEqual(self.pointer().read_bytes(),before)

    def label_snapshot(self):
        sources,records,_,context,labels=prep._inputs(self.config)
        outputs,versions,changes=rules.build(sources,1,tables=rules.LABEL_TABLES,labels=labels,economy=context['economy']['settings'])
        context={key:context[key] for key in ('economy','labels')}
        sources={'tables':{table.name:records['tables'][table.name] for table in rules.LABEL_INPUT_TABLES},'documents':records['documents']}
        manifest={'version':2,'scope':'native-tables','reference_commit':prep.REVIVAL_COMMIT,'source_root':str(self.config.data),
            'pipeline_version':2,'generation':1,'fingerprint':'b'*64,'sources':sources,'preparation':context,'tables':{}}
        for table in rules.LABEL_TABLES:
            raw=outputs[table.name]
            manifest['tables'][table.name]={'path':table.path(versions[table.name]),'version':versions[table.name],
                'source_version':10,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                'md5':hashlib.md5(raw).hexdigest(),'changed_rows':changes[table.name]}
        prep._publish(self.config,manifest,outputs)

    def test_given_35_table_snapshot_when_upgraded_then_preserve_old_bytes_and_publish_complete_generation(self):
        self.fixture();self.label_snapshot();old=prep.load_prepared(self.config)
        self.assertEqual(len(old.files),35)
        partial=old.project_versions({'c1qYg84Q':[{'a4hXTIm0':'F_UNKNOWN','wM9AfX6I':'7'}]})
        self.assertIn({'a4hXTIm0':'F_UNKNOWN','wM9AfX6I':'7'},partial['c1qYg84Q'])
        with self.assertRaisesRegex(ValueError,'Complete native'):prep.open_prepared(self.config)
        report=prep.prepare_data(self.config);new=prep.load_prepared(self.config)
        self.assertEqual((report['generation'],report['tables']),(2,364))
        for name,row in old.manifest['tables'].items():
            self.assertGreaterEqual(new.manifest['tables'][name]['version'],row['version'])
            self.assertEqual((old.directory/row['path']).read_bytes(),old.files[row['path']])
        self.assertGreater(new.manifest['tables'][rules.INDEX.name]['version'], old.manifest['tables'][rules.INDEX.name]['version'])

    def test_given_prepared_consumer_when_policy_is_provisional_or_stale_then_require_explicit_preparation(self):
        self.fixture();prep.prepare_data(self.config)
        with self.assertRaisesRegex(ValueError,'Initialize this campaign'):prep.open_prepared(self.config)
        self.saved(5);prep.prepare_data(self.config);self.assertEqual(len(prep.open_prepared(self.config).files),364)
        self.saved(2)
        with self.assertRaisesRegex(ValueError,'stale'):prep.open_prepared(self.config)

    def test_given_active_snapshot_and_corrupt_non_label_table_when_prepared_then_reject_and_keep_prior_snapshot(self):
        import revival_summons
        from ios_server import native_inputs, native_text

        self.fixture()
        self.saved(5)
        prep.prepare_data(self.config)
        before_pointer = self.pointer().read_bytes()
        before_pack = prep.load_prepared(self.config)
        revival_summons.catalogue.cache_clear()
        self.addCleanup(revival_summons.catalogue.cache_clear)

        with patch.object(native_inputs, 'collect', side_effect=AssertionError('verify/open used collect')), \
                patch.object(native_inputs.SlimBannerLabelLoader, 'load', side_effect=AssertionError('fast-path loaded banners')):
            self.assertTrue(prep.verify_data(self.config)['ok'])
            self.assertEqual(len(prep.open_prepared(self.config).files), 364)
        self.assertEqual(revival_summons.catalogue.cache_info().currsize, 0)

        non_label = next(t for t in rules.TABLES if t.localized and t.name not in native_text.SHIPPED_TEXT_TABLES)
        corrupt_raw = b'valid^row\ncorrupt_missing_caret\n'
        self.source(non_label).write_bytes(corrupt_raw)
        idx_path = self.source(rules.INDEX)
        idx_rows = [row for _, row, _ in master_rows(idx_path.read_bytes(), rules.INDEX.key)]
        for row in idx_rows:
            if row.get('a4hXTIm0') == non_label.name:
                row['zptmZGqa'] = hashlib.md5(corrupt_raw).hexdigest()
                row['MLOSu5E0'] = str(len(corrupt_raw))
        idx_path.write_bytes(harness.master(rules.INDEX.key, idx_rows))

        self.assertFalse(prep.verify_data(self.config)['ok'])
        with self.assertRaisesRegex(ValueError, 'Invalid native text record'):
            prep.prepare_data(self.config)
        self.assertEqual(self.pointer().read_bytes(), before_pointer)
        after_pack = prep.load_prepared(self.config)
        self.assertEqual(after_pack.manifest, before_pack.manifest)
        self.assertEqual(after_pack.files, before_pack.files)

    def test_given_exact_table_get_and_head_when_served_then_preserve_headers_and_never_fallback(self):
        self.fixture();prep.prepare_data(self.config);pack=prep.load_prepared(self.config)
        relative=pack.manifest['tables'][rules.INDEX.name]['path'];raw=pack.lookup(relative)
        for method in ('GET','HEAD'):
            handler=SimpleNamespace(command=method,wfile=io.BytesIO(),headers={})
            handler.send_response=lambda status:setattr(handler,'status',status)
            handler.send_header=lambda name,value:handler.headers.update({name:value})
            handler.end_headers=lambda:None
            self.assertTrue(serve(handler,pack,relative));self.assertEqual(handler.status,200)
            self.assertEqual(handler.headers['Content-Length'],str(len(raw)))
            self.assertEqual(handler.wfile.getvalue(),raw if method=='GET' else b'')
            self.assertTrue(serve(handler,pack,rules.INDEX.path(10)));self.assertEqual(handler.status,404)
            self.assertFalse(serve(handler,pack,'common_lang/sd/pack.cpk'))
        handler.command='POST';self.assertFalse(serve(handler,pack,relative))


class PreparedEngineDelivery(unittest.TestCase):
    setUp=harness.NativePreparation.setUp
    fixture=harness.NativePreparation.fixture
    source=harness.NativePreparation.source
    pointer=harness.NativePreparation.pointer
    assert_shared=harness.NativePreparation.assert_shared
    child=engine_harness.IosServerBehavior.child

    def test_given_missing_or_provisional_snapshot_when_engine_starts_then_refuse_before_loading_state_and_release_lock(self):
        self.fixture()
        for relative in ('mst_decoded','text_decoded','client/files/common_lang'):
            (self.config.data/relative).mkdir(parents=True,exist_ok=True)
        script='''
import sys
from pathlib import Path
sys.path[:0]=sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
from ios_server.runtime import InstanceLock
config=Configuration(Path(sys.argv[3]),Path(sys.argv[4]))
def unexpected(name):raise AssertionError('engine imported before snapshot validation')
engine=Engine(config,prepared=True,import_module=unexpected)
try:engine.initialize()
except ValueError as exc:assert sys.argv[5] in str(exc),str(exc)
else:raise AssertionError('unready snapshot accepted')
assert not {'capture_server','data_paths','player_state'} & set(sys.modules)
assert not config.state_file.exists()
assert engine.tables is None
with InstanceLock(config.root):pass
'''
        for message in ('Complete native','Initialize this campaign'):
            if message.startswith('Initialize'):prep.prepare_data(self.config)
            done=self.child(script,str(self.config.root),str(self.config.data),message)
            self.assertEqual(done.returncode,0,done.stdout+done.stderr)

    def test_given_prepared_engine_when_initialized_then_deliver_every_advertised_version_without_writes(self):
        import test_ios_sound_delivery as sound_fixture
        import test_ios_vortex_art as art_fixture
        from ios_server import banner_inputs, banner_snapshots, home_banners, sound_snapshots
        art_fixture.VortexPreparation.artwork(self)
        sound_fixture.SoundTableDelivery.install(self)
        static=self.config.data
        for relative in ('mst_decoded','text_decoded','cpk_extract','client/files/common_lang'):
            (static/relative).mkdir(parents=True,exist_ok=True)
        engine_harness.IosServerBehavior.write_masters(self,static/'mst_decoded')
        prefix='''
import os,sys,json
from pathlib import Path
os.environ['EXVIUS_FREE_EVENT_UNITS']='0'
sys.path[:0]=sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
config=Configuration(Path(sys.argv[3]),Path(sys.argv[4]))
'''
        done=self.child(prefix+'''
engine=Engine(config)
try: engine.initialize_campaign()
finally: engine.close()
''',str(self.config.root),str(self.config.data))
        self.assertEqual(done.returncode,0,done.stdout[-4000:]+done.stderr)
        documents = json.loads((home_banners.HERE / 'event_art.json').read_bytes())
        _, row = next(iter(documents['events'].items()))
        (self.area / row['filename']).write_bytes(art_fixture.png())
        banner_dir = static / 'cpk_extract/en/banner'
        banner_dir.mkdir(parents=True, exist_ok=True)
        (banner_dir / banner_inputs.DEFAULT).write_bytes(art_fixture.png())
        sound_snapshots.prepare(self.config)
        banner_snapshots.prepare(self.config)
        home_banners.prepare(self.config)
        prep.prepare_data(self.config, vortex_art=True, sounds=True)
        done=self.child(prefix+'''
from ios_server import vortex_art
vortex_art.HERE=Path(sys.argv[5])
from local_game import LocalGame
import os
import ffbe_crypto as crypto
engine=Engine(config,prepared=True)
try:
    server=engine.initialize()
    assert server.State.native_tables is engine.tables
    ep=json.loads((Path(sys.argv[2])/'endpoints.json').read_text())['by_class']['InitializeRequest']
    key=crypto.key16(ep['encode_key'])
    body={'TEAYk6R1':{'z5hB3P01':ep['request_id'],'ytHoz4E2':'1','9K0Pzcpd':'1167'},
          't7n6cVWf':{'qrVcDe48':crypto.cbc_encrypt(key,b'{}',double_pad=True)}}
    response=LocalGame.request(engine,'POST',ep['url'],json.dumps(body))
    assert response.status==200
    encoded=json.loads(response.body)['t7n6cVWf']['qrVcDe48']
    out=json.JSONDecoder().raw_decode(crypto.cbc_decrypt(key,encoded).decode())[0]
    versions={row['a4hXTIm0']:int(row['wM9AfX6I']) for row in out['c1qYg84Q']}
    assert len(versions)==len(out['c1qYg84Q'])==len(engine.tables.manifest['tables'])+2
    assert {name:value for name,value in versions.items() if name not in engine.tables.manifest['tables']}=={'F_MST_VERSION':1,'F_RSC_VERSION':1}
    saved=config.state_file.read_bytes()
    def guard(event,args):
        if event.startswith('socket.'):raise AssertionError('asset query opened network')
        if event=='open' and len(args)>2 and isinstance(args[2],int) and args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
            raise AssertionError('asset query wrote a file')
        if event in ('os.mkdir','os.remove','os.rename'):raise AssertionError('asset query mutated filesystem')
    sys.addaudithook(guard)
    for name,entry in engine.tables.manifest['tables'].items():
        assert versions[name]==entry['version']
        for method in ('GET','HEAD'):
            response=LocalGame.request(engine,method,'/'+entry['path'])
            assert response.status==200,(method,name,response.status)
            assert response.headers['Content-Length']==str(entry['size'])
            assert response.body==(engine.tables.lookup(entry['path']) if method=='GET' else b'')
    entry=engine.tables.manifest['tables']['F_LOCALIZED_TEXT_MST']
    token=Path(entry['path']).name.split('_',1)[1]
    assert LocalGame.request(engine,'GET','/mst/Ver10_'+token).status==404
    assert LocalGame.request(engine,'GET','/mst/%2e%2e/private.json').status==400
    assert config.state_file.read_bytes()==saved
finally:
    engine.close()
assert server.State.native_tables is None
''',str(self.config.root),str(self.config.data),str(self.docs))
        self.assertEqual(done.returncode,0,done.stdout[-5000:]+done.stderr)

    def test_project_versions_full_364_tables_parity_and_immutability(self):
        import copy
        from ios_server import native_tables, preparation
        import reply_projection as rp

        manifest = {
            'version': 6,
            'generation': 1,
            'tables': {t.name: {'version': 210001 + i} for i, t in enumerate(native_tables.TABLES)},
        }
        tables = preparation.PreparedTables(self.config.root, manifest, {})
        spec = {
            'c1qYg84Q': [
                {'a4hXTIm0': 'F_MST_VERSION', 'wM9AfX6I': '100'},
                {'a4hXTIm0': 'F_RSC_VERSION', 'wM9AfX6I': '200'},
                {'a4hXTIm0': 'F_APP_VERSION_IOS', 'wM9AfX6I': '300'},
                {'a4hXTIm0': 'F_APP_VERSION_AND', 'wM9AfX6I': '400'},
                {'a4hXTIm0': native_tables.TABLES[0].name, 'wM9AfX6I': '1'},
            ],
            'unrelated_1000': [{'idx': str(i)} for i in range(1000)],
        }
        snap = copy.deepcopy(spec)
        out_t = tables.project_versions(spec)
        out_o = tables.project_versions(spec, cloner=rp.DeepCopyGroupCloner())
        self.assertEqual(spec, snap)
        self.assertEqual(json.dumps(out_t, sort_keys=True), json.dumps(out_o, sort_keys=True))
        self.assertIs(out_t['unrelated_1000'], spec['unrelated_1000'])
        self.assertEqual(len(out_t['c1qYg84Q']), len(native_tables.TABLES) + 4)


if __name__=='__main__':unittest.main()
