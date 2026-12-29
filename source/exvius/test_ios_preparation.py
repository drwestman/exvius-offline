"""BDD for explicit core native table preparation and immutable verified snapshots."""
import base64
import copy
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SOURCE), str(SOURCE/'server')]

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from ffbe_crypto import cbc_encrypt, key16
from ios_server.config import Configuration
from ios_server import native_tables as rules
from ios_server import preparation as prep
from ios_server.native_inputs import collect
from ios_server.runtime import InstanceLock
from ios_server.table_codec import master_rows, patch_master, patch_text, text_lines


def master(key, rows, *, mode='cbc'):
    lines=[]
    for i,row in enumerate(rows):
        plain=json.dumps(row).encode()
        if mode=='cbc':
            lines.append(cbc_encrypt(key16(key),plain,double_pad=bool(i%2)))
        else:
            for _ in range(2 if i%2 else 1):
                n=16-len(plain)%16; plain+=bytes([n])*n
            op=Cipher(algorithms.AES(key16(key)),modes.ECB()).encryptor()
            lines.append(base64.b64encode(op.update(plain)+op.finalize()).decode())
    return ('\r\n'.join(lines)+'\r\n').encode()


def text(key, records, layers=2):
    plain = ('\n'.join(records)+'\n').encode()
    for _ in range(layers):
        n=16-len(plain)%16; plain+=bytes([n])*n
    op=Cipher(algorithms.AES(key16(key)),modes.ECB()).encryptor()
    return base64.b64encode(op.update(plain)+op.finalize())+b'\r\n'


class NativeTableCodec(unittest.TestCase):
    def test_given_mixed_master_padding_when_patched_then_preserve_shapes_and_untouched_lines(self):
        raw=master('abcdefgh',[{'id':'1','reward':'old'},{'id':'2','reward':'keep'}])
        def update(row):
            if row['id']=='1': row['reward']='new'
            return row
        out,changed=patch_master(raw,'abcdefgh',update)
        self.assertEqual(changed,1)
        rows=master_rows(out,'abcdefgh')
        self.assertEqual([row[2] for row in rows],[False,True])
        self.assertEqual(rows[0][1]['reward'],'new')
        self.assertEqual(out.splitlines()[1],raw.splitlines()[1])
        self.assertNotIn(b'\r',out)

    def test_given_multicolumn_text_and_duplicate_shipped_keys_when_extended_then_retain_native_shape(self):
        raw=text('abcdefgh',['original^one^two','original^three^four','custom^old^old'])
        out,changed=patch_text(raw,'abcdefgh',{'custom':'new','added':'Fresh text'})
        lines=text_lines(out,'abcdefgh')
        self.assertEqual(changed,2)
        self.assertEqual(lines[0][1],['original^one^two','original^three^four','custom^new^new'])
        self.assertEqual(lines[1][1],['added^Fresh text^Fresh text'])
        self.assertEqual([row[2] for row in lines],[2,2])
        self.assertNotIn(b'\r',out)

    def test_given_invalid_encrypted_tables_when_read_then_fail_without_synthesizing_rows(self):
        for raw in (b'',b'not-base64\n',b'AAAA\n'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): master_rows(raw,'abcdefgh')
            with self.subTest(raw=raw), self.assertRaises(ValueError): text_lines(raw,'abcdefgh')

    def test_given_non_base64_character_in_otherwise_valid_master_when_read_then_reject_it(self):
        raw=master('abcdefgh',[{'id':'1'}])
        with self.assertRaises(ValueError): master_rows(raw[:4]+b'!'+raw[4:],'abcdefgh')

    def test_given_plaintext_master_and_text_when_decoded_and_patched_then_emit_encrypted_parity(self):
        from ios_server.table_codec import BatchedMasterRowDecoder, SerialMasterRowDecoder, normalize_master
        plain_master = (
            '{"id":"1","name":"Riko"}\n'
            '{"id":"2","name":"Marquis de Léon"}\n'
        ).encode('utf-8')
        serial = list(SerialMasterRowDecoder().iter_rows(plain_master, 'abcdefgh'))
        batched = list(BatchedMasterRowDecoder().iter_rows(plain_master, 'abcdefgh'))
        self.assertEqual(serial, batched)
        self.assertEqual([r[2] for r in batched], [True, True])
        ecb_batched = list(BatchedMasterRowDecoder().iter_rows(plain_master, 'abcdefgh', mode='ecb'))
        self.assertEqual([r[2] for r in ecb_batched], [False, False])
        self.assertEqual([r[1]['name'] for r in batched], ['Riko', 'Marquis de Léon'])
        normalized = normalize_master(plain_master, 'abcdefgh')
        self.assertEqual([r[1] for r in master_rows(normalized, 'abcdefgh')], [r[1] for r in batched])
        self.assertEqual([r[2] for r in master_rows(normalized, 'abcdefgh')], [True, True])
        patched, changed = patch_master(plain_master, 'abcdefgh', lambda r: {**r, 'name': 'Updated'} if r['id'] == '1' else r)
        self.assertEqual(changed, 1)
        self.assertEqual([r[1]['name'] for r in master_rows(patched, 'abcdefgh')], ['Updated', 'Marquis de Léon'])

        plain_text = 'MST_KEY_1^One^One\nMST_KEY_2^Two^Two\n'.encode('utf-8')
        lines = text_lines(plain_text, 'abcdefgh')
        self.assertEqual(lines[0][1], ['MST_KEY_1^One^One', 'MST_KEY_2^Two^Two'])
        self.assertEqual(lines[0][2], 1)
        patched_text, text_changed = patch_text(plain_text, 'abcdefgh', {'MST_KEY_2': 'Dos', 'MST_KEY_3': 'Tres'})
        self.assertEqual(text_changed, 2)
        decoded_text = text_lines(patched_text, 'abcdefgh')
        self.assertEqual(decoded_text[0][1], ['MST_KEY_1^One^One', 'MST_KEY_2^Dos^Dos'])
        self.assertEqual(decoded_text[1][1], ['MST_KEY_3^Tres^Tres'])
        self.assertEqual([row[2] for row in decoded_text], [1, 1])

    def test_given_readonly_payload_readers_when_decoding_plaintext_and_encrypted_then_match_write_codecs_without_reencrypting(self):
        from ios_server import table_codec
        from ios_server.table_codec import MasterPayloadReader, SerialMasterRowDecoder, iter_master_payloads, read_text_records

        self.assertTrue(hasattr(MasterPayloadReader, 'iter_master_payloads'))
        self.assertTrue(hasattr(MasterPayloadReader, 'read_text_records'))

        sample_rows = [{'id': '1', 'name': 'Riko'}, {'id': '2', 'name': 'Marquis de Léon'}]
        plain_master = '\n'.join(json.dumps(row, ensure_ascii=False) for row in sample_rows).encode('utf-8') + b'\n'
        for mode in ('cbc', 'ecb'):
            enc_master = master('abcdefgh', sample_rows, mode=mode)
            expected = [row for _, row, _ in master_rows(enc_master, 'abcdefgh', mode=mode)]
            self.assertEqual(list(iter_master_payloads(enc_master, 'abcdefgh', mode=mode)), expected)
            self.assertEqual(
                list(iter_master_payloads(enc_master, 'abcdefgh', mode=mode, row_decoder=SerialMasterRowDecoder())),
                expected,
            )
            self.assertEqual(list(iter_master_payloads(plain_master, 'abcdefgh', mode=mode)), sample_rows)

        sample_records = ['MST_KEY_1^One^One', 'MST_KEY_2^Two^Dos']
        plain_text = ('\n'.join(sample_records) + '\n').encode('utf-8')
        for layers in (1, 2):
            enc_text = text('abcdefgh', sample_records, layers=layers) + text('abcdefgh', ['MST_KEY_3^Three^Tres'], layers=layers)
            expected_records = [rec for _, lines, _ in text_lines(enc_text, 'abcdefgh') for rec in lines]
            self.assertEqual(list(read_text_records(enc_text, 'abcdefgh')), expected_records)
        self.assertEqual(list(read_text_records(plain_text, 'abcdefgh')), sample_records)

        with patch.object(table_codec, '_encrypt_master_row', side_effect=AssertionError('re-encrypted master')) as enc_spy, \
                patch.object(table_codec, '_ecb', side_effect=AssertionError('encrypted text')) as ecb_spy:
            self.assertEqual(list(iter_master_payloads(plain_master, 'abcdefgh', mode='cbc')), sample_rows)
            self.assertEqual(list(iter_master_payloads(plain_master, 'abcdefgh', mode='ecb')), sample_rows)
            self.assertEqual(list(read_text_records(plain_text, 'abcdefgh')), sample_records)
        enc_spy.assert_not_called()
        ecb_spy.assert_not_called()

        bad_masters = (
            b'',
            b' \t\r\n',
            b'{"id":\n',
            b'{"id":"1"}\n[1, 2]\n',
            b'[1, 2]\n',
            b'not-base64\n',
            b'AAAA\n',
            b'\xff\n',
            master('abcdefgh', [['not-an-object']], mode='cbc'),
            master('abcdefgh', [['not-an-object']], mode='ecb'),
            master('abcdefgh', [{'id': '1'}], mode='cbc') + b'AAAA\n',
        )
        for bad in bad_masters:
            for mode in ('cbc', 'ecb'):
                with self.subTest(kind='master', mode=mode, bad=bad):
                    with self.assertRaises(ValueError):
                        master_rows(bad, 'abcdefgh', mode=mode)
                    with self.assertRaises(ValueError):
                        list(iter_master_payloads(bad, 'abcdefgh', mode=mode))
        with self.assertRaisesRegex(ValueError, 'Unsupported native master cipher'):
            list(iter_master_payloads(plain_master, 'abcdefgh', mode='unknown'))

        bad_texts = (
            b'',
            b' \t\r\n',
            b'not-base64\n',
            b'AAAA\n',
            b'\xff\n',
            b'MST_KEY_1^One\nno_caret_here\n',
            b'^missing_key\n',
            text('abcdefgh', sample_records, layers=3),
            text('abcdefgh', ['no_caret_here'], layers=1),
            text('abcdefgh', ['^missing_key'], layers=2),
        )
        for bad in bad_texts:
            with self.subTest(kind='text', bad=bad):
                with self.assertRaises(ValueError):
                    text_lines(bad, 'abcdefgh')
                with self.assertRaises(ValueError):
                    list(read_text_records(bad, 'abcdefgh'))


class NativePreparation(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory(); self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        self.config=Configuration(self.root/'private',self.root/'content')

    def fixture(self, managed=False):
        static=self.config.data/'static' if managed else self.config.data
        static.mkdir(parents=True,exist_ok=True)
        native=self.config.data/'native' if managed else static/'client/files'
        rows={rules.RESOURCE.name:[
            {'9ZCEWn0z':'1','pJ56sAEo':'resources.cpk','81fTkEDP':''},
            {'9ZCEWn0z':'2','pJ56sAEo':'resources_common.cpk','81fTkEDP':'TUTO'},
            {'9ZCEWn0z':'3','pJ56sAEo':'unversioned.cpk','81fTkEDP':''}],
            rules.VERSIONS.name:[{'9ZCEWn0z':str(i),'OzT5lSz3':v,'86SWOBTb':'0'} for i,v in ((1,'8'),(2,'9'),(3,'0'))],
            rules.QUEST.name:[{'Z34jU7ue':'1','dX6cor8j':'50:1:20:100:0:extra,20:1:3:100:1','keep':'original'}],
            rules.URL.name:[{'gu8McTA6':'GACHA_RATE_URL','G4L0YIB2':'original','en':'<WEB>/old','empty':''},
                            {'gu8McTA6':'OTHER','en':'unchanged'}],
            rules.INDEX.name:[{'a4hXTIm0':t.name,'00zAYGYS':'10','zptmZGqa':'old','MLOSu5E0':'1',
                               '7aj3QkBT':'99'} for t in rules.INPUT_TABLES if t.localized] +
                             [{'a4hXTIm0':'F_TEXT_CRAFT','00zAYGYS':'2','zptmZGqa':'other','MLOSu5E0':'5'}]}
        for table in rules.INPUT_TABLES:
            path=native/table.path(10); path.parent.mkdir(parents=True,exist_ok=True)
            fallback=[{'id':'1','dX6cor8j':'50:1:20:100:1,20:1:3:100:1',
                       'dJ1g6p8h':'50:1:20','6Emk0agT':'50:1:2'}]
            raw=text(table.key,['original^Keep^Keep']) if table.localized else master(table.key,rows.get(table.name,fallback),mode=table.cipher)
            path.write_bytes(raw)
        for row in rows[rules.INDEX.name][:-1]:
            table=next(table for table in rules.INPUT_TABLES if table.name==row['a4hXTIm0'])
            raw=(native/table.path(10)).read_bytes()
            row['zptmZGqa']=hashlib.md5(raw).hexdigest(); row['MLOSu5E0']=str(len(raw))
        (native/rules.INDEX.path(10)).write_bytes(master(rules.INDEX.key,rows[rules.INDEX.name]))
        version_path=static/'client/shared_prefs/gamedata.xml'
        version_path.parent.mkdir(parents=True,exist_ok=True)
        version_path.write_text('<map>'+''.join('<string name="key'+table.name+'">10</string>' for table in rules.TABLES)+'</map>')
        self.native=native
        self.shared={str(p.relative_to(self.config.data)):p.read_bytes() for p in self.config.data.rglob('*') if p.is_file()}
        return native

    def source(self, table): return self.native/table.path(10)

    def pointer(self): return self.config.root/prep.POINTER

    def assert_shared(self):
        self.assertEqual({str(p.relative_to(self.config.data)):p.read_bytes() for p in self.config.data.rglob('*') if p.is_file()},self.shared)

    def test_given_each_layout_when_prepared_then_publish_consistent_tables_without_engine_or_campaign(self):
        for managed in (False,True):
            with self.subTest(managed=managed):
                self.config=Configuration(self.root/('private-'+str(managed)),self.root/('content-'+str(managed)))
                self.fixture(managed)
                with patch('subprocess.run',side_effect=AssertionError('preparation spawned')):
                    report=prep.prepare_data(self.config)
                    self.assertTrue(prep.verify_data(self.config)['ok'])
                snapshot=prep.load_prepared(self.config)
                self.assertTrue(report['prepared_now']); self.assertFalse(report['gameplay_ready'])
                self.assertEqual(report['tables'],364)
                self.assertFalse(self.config.state_file.exists())
                resource=[r for _,r,_ in master_rows(snapshot.lookup(rules.RESOURCE.path(210010)),rules.RESOURCE.key)]
                self.assertEqual({r['9ZCEWn0z'] for r in resource},{'1','2'})
                self.assertTrue(all(r['81fTkEDP']=='TUTO' for r in resource))
                quest=master_rows(snapshot.lookup(rules.QUEST.path(210010)),rules.QUEST.key)[0][1]
                self.assertEqual(quest['dX6cor8j'],'50:1:20:100:1:extra,20:1:3:100:1')
                urls=[r for _,r,_ in master_rows(snapshot.lookup(rules.URL.path(210010)),rules.URL.key)]
                self.assertEqual(urls[0]['en'],rules.RATE_URL); self.assertEqual(urls[1]['en'],'unchanged')
                self.assertEqual(urls[0]['G4L0YIB2'],'original'); self.assertEqual(urls[0]['empty'],'')
                index=[r for _,r,_ in master_rows(snapshot.lookup(rules.INDEX.path(210010)),rules.INDEX.key)]
                self.assertEqual(index[-1],{'a4hXTIm0':'F_TEXT_CRAFT','00zAYGYS':'2','zptmZGqa':'other','MLOSu5E0':'5'})
                for table in (rules.DAILY_NAME,rules.DAILY_DETAIL):
                    raw=snapshot.lookup(table.path(210010))
                    keys={r.split('^')[0] for _,rows,_ in text_lines(raw,table.key) for r in rows}
                    self.assertTrue(rules.additions()[table.name].keys()<=keys)
                saved=self.pointer().read_bytes(); listing=set(self.config.root.rglob('*'))
                self.assertFalse(prep.prepare_data(self.config)['prepared_now'])
                self.assertEqual(self.pointer().read_bytes(),saved); self.assertEqual(set(self.config.root.rglob('*')),listing)
                self.assert_shared()

    def test_given_unconfigured_runtime_when_verified_then_no_files_processes_or_engine_import(self):
        before=set(sys.modules)
        with patch('pathlib.Path.mkdir',side_effect=AssertionError('query wrote')), \
                patch('subprocess.run',side_effect=AssertionError('query spawned')):
            self.assertFalse(prep.verify_data(self.config)['ok'])
        self.assertFalse(self.config.root.exists())
        self.assertFalse({'capture_server','ffbe_state','player_state','data_paths'} & (set(sys.modules)-before))

    def test_given_complete_sources_when_collected_then_scan_each_table_directory_once_without_writes(self):
        self.fixture()
        with patch('pathlib.os.scandir', wraps=os.scandir) as scans, \
                patch.object(Path, 'mkdir', side_effect=AssertionError('query wrote')), \
                patch('subprocess.run', side_effect=AssertionError('query spawned')):
            sources, _, _, _, _ = collect(self.config)
        self.assertEqual(set(sources), {table.name for table in rules.INPUT_TABLES})
        # A disk-work budget guards against rescanning the corpus for each master.
        folders = [Path(self.config.engine_environment()[key]) / relative
                   for key in ('CDN_OVERLAY', 'CDN_ROOT') for relative in ('mst', 'localized_texts/en')]
        for folder in folders:
            self.assertEqual(sum(Path(call.args[0]) == folder for call in scans.call_args_list), int(folder.is_dir()))
        self.assertFalse(self.config.root.exists())
        self.assert_shared()

    def test_given_versions_and_overlay_when_recollected_then_keep_precedence_and_observe_added_removed_and_edited_inputs(self):
        self.fixture()
        table = rules.QUEST
        raw = self.source(table).read_bytes()
        # Numeric order matters; an overlay wins even over a newer base version.
        for version in (2, 11):
            (self.native / table.path(version)).write_bytes(raw)
        overlay = Path(self.config.engine_environment()['CDN_OVERLAY']) / table.path(3)
        overlay.parent.mkdir(parents=True)
        overlay.write_bytes(raw)
        first = collect(self.config)
        self.assertEqual(first[0][table.name], (3, raw))
        self.assertEqual(first[1]['tables'][table.name]['path'], str(overlay.relative_to(self.config.data)))
        overlay.unlink()
        second = collect(self.config)
        self.assertEqual(second[0][table.name], (11, raw))
        newer = self.native / table.path(12)
        newer.write_bytes(raw)
        third = collect(self.config)
        self.assertEqual(third[0][table.name], (12, raw))
        edited = master(table.key, [dict(row, keep='modified') for _, row, _ in master_rows(raw, table.key)])
        newer.write_bytes(edited)
        fourth = collect(self.config)
        self.assertEqual(fourth[0][table.name], (12, edited))
        self.assertEqual(len(edited), len(raw))
        self.assertEqual(len({result[2] for result in (first, second, third, fourth)}), 4)
        # Earlier query results own their bytes; no inventory survives into a query.
        self.assertEqual(first[0][table.name], (3, raw))
        self.assertFalse(self.config.root.exists())

    def test_given_separate_content_layouts_when_collected_concurrently_then_keep_each_inventory_private(self):
        configs = []
        for managed in (False, True):
            self.config = Configuration(self.root / ('private-' + str(managed)),
                                        self.root / ('content-' + str(managed)))
            self.fixture(managed)
            configs.append(self.config)
        expected = [collect(config) for config in configs]
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(collect, configs)), expected)
        self.assertNotEqual(expected[0][2], expected[1][2])
        self.assertTrue(all(not config.root.exists() for config in configs))

    def test_given_encrypted_and_plaintext_fixtures_when_inspected_then_match_serial_oracle_and_bound_retained_sources(self):
        import revival_summons
        from ios_server import native_inputs, native_text
        from ios_server.table_codec import SerialMasterRowDecoder

        class SerialOraclePayloadReader:
            def iter_master_payloads(self, raw, key, *, mode='cbc', row_decoder=None):
                for _, row, _ in master_rows(raw, key, mode=mode, row_decoder=SerialMasterRowDecoder()):
                    yield row

            def read_text_records(self, raw, key):
                for _, lines, _ in text_lines(raw, key):
                    yield from lines

        class CatalogueBannerLoader:
            def load(self):
                return revival_summons.catalogue()

        self.fixture()
        for layout in ('encrypted', 'plaintext'):
            with self.subTest(layout=layout):
                if layout == 'plaintext':
                    index_rows = [row for _, row, _ in master_rows(self.source(rules.INDEX).read_bytes(), rules.INDEX.key)]
                    by_name = {row.get('a4hXTIm0'): row for row in index_rows}
                    for table in rules.INPUT_TABLES:
                        if table.name == rules.INDEX.name:
                            continue
                        path = self.source(table)
                        if table.localized:
                            lines = [rec for _, recs, _ in text_lines(path.read_bytes(), table.key) for rec in recs]
                            raw = ('\n'.join(lines) + '\n').encode('utf-8')
                            path.write_bytes(raw)
                            by_name[table.name]['MLOSu5E0'] = str(len(raw))
                            by_name[table.name]['zptmZGqa'] = hashlib.md5(raw).hexdigest()
                        else:
                            rows = [row for _, row, _ in master_rows(path.read_bytes(), table.key, mode=table.cipher)]
                            raw = ('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n').encode('utf-8')
                            path.write_bytes(raw)
                    self.source(rules.INDEX).write_bytes(
                        ('\n'.join(json.dumps(r, ensure_ascii=False) for r in index_rows) + '\n').encode('utf-8')
                    )

                revival_summons.catalogue.cache_clear()
                self.addCleanup(revival_summons.catalogue.cache_clear)

                retain = ('F_RESOURCE_MST', 'F_RESOURCE_VERSION_MST_LOCALIZE', 'F_RESOURCE_CHECKSUM_MST')
                inspected = native_inputs.inspect(self.config, retain_tables=retain)
                self.assertEqual(revival_summons.catalogue.cache_info().currsize, 0)
                self.assertEqual(set(inspected.retained_sources), set(retain))
                for name in retain:
                    self.assertEqual(inspected.retained_sources[name][1], self.source(rules.BY_NAME[name]).read_bytes())

                empty_retain = native_inputs.inspect(self.config)
                self.assertEqual(empty_retain.retained_sources, {})
                self.assertEqual(revival_summons.catalogue.cache_info().currsize, 0)

                collected = collect(self.config)
                self.assertEqual(revival_summons.catalogue.cache_info().currsize, 0)
                self.assertEqual(set(collected[0]), {table.name for table in rules.INPUT_TABLES})

                oracle = native_inputs.inspect(
                    self.config,
                    retain_tables=retain,
                    banner_loader=CatalogueBannerLoader(),
                    payload_reader=SerialOraclePayloadReader(),
                )
                for result in (inspected, empty_retain, oracle):
                    self.assertEqual(
                        (result.provenance, result.fingerprint, result.context, result.labels),
                        (collected[1], collected[2], collected[3], collected[4]),
                    )

        metadata = self.root / 'metadata'
        for name in native_inputs.DOCUMENTS:
            target = metadata / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((native_inputs.HERE / name).read_bytes())
        with patch.object(native_inputs, 'HERE', metadata):
            patched_inspected = native_inputs.inspect(self.config)
            patched_collected = collect(self.config)
        self.assertEqual(patched_inspected.fingerprint, patched_collected[2])
        self.assertEqual(patched_inspected.labels, patched_collected[4])

        non_label = next(t for t in rules.INPUT_TABLES if t.localized and t.name not in native_text.SHIPPED_TEXT_TABLES)
        non_label_path = self.source(non_label)
        st = non_label_path.stat()
        orig_non_label = non_label_path.read_text(encoding='utf-8')
        edited_non_label = orig_non_label.replace('Keep', 'K33p', 1)
        self.assertEqual(len(edited_non_label.encode('utf-8')), st.st_size)
        non_label_path.write_text(edited_non_label, encoding='utf-8')
        os.utime(non_label_path, ns=(st.st_atime_ns, st.st_mtime_ns))
        with self.assertRaisesRegex(ValueError, 'checksum disagrees'):
            native_inputs.inspect(self.config)
        non_label_path.write_text(orig_non_label, encoding='utf-8')
        os.utime(non_label_path, ns=(st.st_atime_ns, st.st_mtime_ns))

        other_master = next(
            t for t in rules.INPUT_TABLES
            if not t.localized and t.name not in {r.name for r in (*rules.CORE_TABLES, *rules.ECONOMY_TABLES)}
        )
        master_path = self.source(other_master)
        mst_stat = master_path.stat()
        orig_master = master_path.read_text(encoding='utf-8')
        edited_master = orig_master.replace('"1"', '"2"', 1)
        self.assertEqual(len(edited_master.encode('utf-8')), mst_stat.st_size)
        master_path.write_text(edited_master, encoding='utf-8')
        os.utime(master_path, ns=(mst_stat.st_atime_ns, mst_stat.st_mtime_ns))
        edited_inspected = native_inputs.inspect(self.config)
        self.assertNotEqual(edited_inspected.fingerprint, inspected.fingerprint)
        self.assertNotEqual(
            edited_inspected.provenance['tables'][other_master.name]['sha256'],
            inspected.provenance['tables'][other_master.name]['sha256'],
        )
        master_path.write_text(orig_master, encoding='utf-8')

        outside = self.root / 'outside_table.dat'
        outside.write_bytes(non_label_path.read_bytes())
        non_label_path.unlink()
        non_label_path.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, 'escapes shared data'):
            native_inputs.inspect(self.config)

    def test_given_changed_inputs_when_prepared_then_increase_versions_and_keep_old_generation(self):
        self.fixture(); prep.prepare_data(self.config)
        old=prep.load_prepared(self.config); before=copy.deepcopy(old.files)
        with patch.object(rules,'PIPELINE_VERSION',rules.PIPELINE_VERSION+1):
            self.assertIn('inputs changed',prep.verify_data(self.config)['error'])
            report=prep.prepare_data(self.config)
            self.assertEqual(report['generation'],2)
            self.assertTrue(prep.verify_data(self.config)['ok'])
        new=prep.load_prepared(self.config)
        self.assertEqual({name:entry['version'] for name,entry in new.manifest['tables'].items()},
                         {name:entry['version'] for name,entry in old.manifest['tables'].items()})
        self.assertEqual({rel:(old.directory/rel).read_bytes() for rel in before},before)
        quest = self.source(rules.QUEST)
        quest.write_bytes(master(rules.QUEST.key, [dict(row, keep='changed') for _, row, _ in master_rows(quest.read_bytes(), rules.QUEST.key)]))
        report2 = prep.prepare_data(self.config)
        self.assertEqual(report2['generation'], 3)
        newer = prep.load_prepared(self.config)
        self.assertGreater(newer.manifest['tables'][rules.QUEST.name]['version'], new.manifest['tables'][rules.QUEST.name]['version'])
        self.assertEqual(newer.manifest['tables'][rules.QUEST.name]['version_generation'], 3)
        for name, entry in newer.manifest['tables'].items():
            if name != rules.QUEST.name:
                self.assertEqual(entry['version'], new.manifest['tables'][name]['version'])
                self.assertEqual(entry['version_generation'], 1)

    def test_given_snapshot_when_projected_then_versions_and_exact_asset_bytes_agree_without_mutation(self):
        self.fixture(); prep.prepare_data(self.config); pack=prep.load_prepared(self.config)
        spec={'c1qYg84Q':[{'a4hXTIm0':rules.INDEX.name,'wM9AfX6I':'1'},{'a4hXTIm0':'OTHER','wM9AfX6I':'7'}]}
        original=copy.deepcopy(spec); out=pack.project_versions(spec)
        self.assertEqual(spec,original)
        self.assertEqual({row['a4hXTIm0'] for row in out['c1qYg84Q']},rules.BY_NAME.keys())
        for row in out['c1qYg84Q']:
            if row['a4hXTIm0'] in rules.BY_NAME:
                table=rules.BY_NAME[row['a4hXTIm0']]
                self.assertIsNotNone(pack.lookup(table.path(int(row['wM9AfX6I']))))
        for bad in ('../manifest.json','/mst/Ver210010_i5QEJpua.dat','mst/Ver1_i5QEJpua.dat'):
            self.assertIsNone(pack.lookup(bad))

    def test_given_malformed_source_when_prepared_then_preserve_current_snapshot(self):
        self.fixture(); prep.prepare_data(self.config); before=self.pointer().read_bytes()
        self.source(rules.RESOURCE).write_bytes(b'invalid\r\n')
        with self.assertRaises(ValueError): prep.prepare_data(self.config)
        self.assertEqual(self.pointer().read_bytes(),before)
        self.assertIsNotNone(prep.load_prepared(self.config))

    def test_given_missing_localized_version_when_prepared_then_fail_without_publishing(self):
        self.fixture(); self.source(rules.DAILY_DETAIL).unlink()
        with self.assertRaisesRegex(ValueError,'Missing native'): prep.prepare_data(self.config)
        self.assertFalse(self.pointer().exists())

    def test_given_wrong_english_source_checksum_when_prepared_then_refuse_to_relabel_it_as_valid(self):
        self.fixture()
        self.source(rules.DAILY_NAME).write_bytes(text(rules.DAILY_NAME.key,['other^Unexpected source']))
        with self.assertRaisesRegex(ValueError,'source checksum'): prep.prepare_data(self.config)
        self.assertFalse(self.pointer().exists())

    def test_given_failed_table_write_when_preparing_then_keep_previous_generation_and_remove_stage(self):
        self.fixture(); prep.prepare_data(self.config); before=self.pointer().read_bytes()
        with patch.object(rules,'PIPELINE_VERSION',rules.PIPELINE_VERSION+1), \
                patch('ios_server.preparation.os.fsync',side_effect=OSError('injected write failure')):
            with self.assertRaises(OSError): prep.prepare_data(self.config)
        self.assertEqual(self.pointer().read_bytes(),before)
        self.assertFalse(list(self.pointer().parent.glob('.building-*')))
        self.assertEqual(prep.load_prepared(self.config).manifest['generation'],1)

    def test_given_failed_publish_when_retried_then_old_pointer_survives_and_orphan_can_be_reused(self):
        self.fixture(); prep.prepare_data(self.config); saved=self.pointer().read_bytes()
        original=os.replace
        def fail_pointer(source,destination):
            if Path(destination)==self.pointer(): raise OSError('injected pointer failure')
            return original(source,destination)
        with patch.object(rules,'PIPELINE_VERSION',rules.PIPELINE_VERSION+1):
            with patch('ios_server.preparation.os.replace',side_effect=fail_pointer),self.assertRaises(OSError):
                prep.prepare_data(self.config)
            self.assertEqual(self.pointer().read_bytes(),saved)
            self.assertEqual(prep.load_prepared(self.config).manifest['generation'],1)
            self.assertEqual(prep.prepare_data(self.config)['generation'],2)
            self.assertTrue(prep.verify_data(self.config)['ok'])

    def test_given_corrupt_published_bytes_when_verified_then_report_without_repair(self):
        self.fixture(); prep.prepare_data(self.config); pack=prep.load_prepared(self.config)
        path=pack.directory/rules.QUEST.path(210010); path.write_bytes(b'broken')
        listing={str(p):p.read_bytes() for p in self.config.root.rglob('*') if p.is_file()}
        self.assertIn('checksum',prep.verify_data(self.config)['error'])
        with self.assertRaisesRegex(ValueError,'checksum'): prep.prepare_data(self.config)
        self.assertEqual({str(p):p.read_bytes() for p in self.config.root.rglob('*') if p.is_file()},listing)

    def test_given_generation_table_symlink_when_loaded_then_preserve_valid_bytes_and_reject_escapes_or_corruption(self):
        self.fixture()
        prep.prepare_data(self.config)
        pack = prep.load_prepared(self.config)
        self.assertEqual(
            pack.files,
            {entry['path']: (pack.directory / entry['path']).read_bytes() for entry in pack.manifest['tables'].values()},
        )
        quest_rel = pack.manifest['tables'][rules.QUEST.name]['path']
        quest_path = pack.directory / quest_rel
        original = quest_path.read_bytes()

        # Escape the selected generation while staying inside the private runtime root.
        sibling = self.config.root / 'assets' / 'tables' / 'other-gen'
        sibling.mkdir(parents=True)
        sibling_copy = sibling / Path(quest_rel).name
        sibling_copy.write_bytes(original)
        quest_path.unlink()
        quest_path.symlink_to(sibling_copy)
        with self.assertRaisesRegex(ValueError, 'escapes its generation'):
            prep.load_prepared(self.config)

        # Escape the private runtime root completely.
        outside_copy = self.root / 'outside-quest.dat'
        outside_copy.write_bytes(original)
        quest_path.unlink()
        quest_path.symlink_to(outside_copy)
        with self.assertRaisesRegex(ValueError, 'escapes'):
            prep.load_prepared(self.config)

        # Corrupt published output bytes are rejected without repair.
        quest_path.unlink()
        quest_path.write_bytes(original[:-1] + bytes([original[-1] ^ 0xFF]))
        with self.assertRaisesRegex(ValueError, 'checksum'):
            prep.load_prepared(self.config)

    def test_given_escaping_shared_symlink_when_prepared_then_refuse_private_file_input(self):
        self.fixture(); secret=self.root/'secret.dat'; secret.write_bytes(self.source(rules.QUEST).read_bytes())
        self.source(rules.QUEST).unlink(); self.source(rules.QUEST).symlink_to(secret)
        with self.assertRaisesRegex(ValueError,'escapes shared'): prep.prepare_data(self.config)
        self.assertFalse(self.pointer().exists())

    def test_given_escaping_private_symlink_when_prepared_then_do_not_write_outside_runtime(self):
        self.fixture(); outside=self.root/'outside'; outside.mkdir()
        self.config.root.mkdir(); (self.config.root/'assets').symlink_to(outside,target_is_directory=True)
        with self.assertRaisesRegex(ValueError,'escapes'): prep.prepare_data(self.config)
        self.assertEqual(list(outside.iterdir()),[])

    def test_given_busy_runtime_when_prepared_then_preserve_current_generation(self):
        self.fixture(); prep.prepare_data(self.config); before=self.pointer().read_bytes()
        with InstanceLock(self.config.root), self.assertRaisesRegex(RuntimeError,'Another iOS instance'):
            prep.prepare_data(self.config)
        self.assertEqual(self.pointer().read_bytes(),before)

    def test_given_tampered_manifest_path_or_provenance_when_loaded_then_reject_even_with_updated_checksum(self):
        self.fixture(); prep.prepare_data(self.config); pack=prep.load_prepared(self.config)
        for changed in ('path','provenance'):
            manifest=copy.deepcopy(pack.manifest)
            if changed=='path': manifest['tables'][rules.QUEST.name]['path']='../../secret'
            else: manifest['source_root']='/wrong-source'
            raw=json.dumps(manifest).encode(); (pack.directory/'manifest.json').write_bytes(raw)
            ref=json.loads(self.pointer().read_bytes()); ref['manifest_sha256']=hashlib.sha256(raw).hexdigest()
            self.pointer().write_text(json.dumps(ref))
            self.assertFalse(prep.verify_data(self.config)['ok'])
            with self.assertRaises(ValueError): prep.prepare_data(self.config)

    def test_given_unregistered_native_table_in_mst_when_prepared_then_skip_without_error(self):
        self.fixture()
        (self.config.data / 'client/files/mst/Ver10_gJTPrUcS.dat').write_text('{"TzvJwA60":"bundle"}\n')
        result = prep.prepare_data(self.config)
        self.assertTrue(result['prepared'])
        self.assertTrue(prep.verify_data(self.config)['ok'])

    def test_given_real_entrypoint_when_preparing_and_verifying_then_stdout_is_one_json_document(self):
        self.fixture()
        for command in ('prepare-data','verify-data'):
            done=subprocess.run([sys.executable,'-B',str(SOURCE/'exvius/macos_ios_server.py'),command,
                '--root',str(self.config.root),'--data',str(self.config.data)],capture_output=True,text=True,timeout=20)
            self.assertEqual(done.returncode,0,done.stderr+done.stdout)
            self.assertTrue(json.loads(done.stdout)['ok'])
        self.assertFalse(self.config.state_file.exists()); self.assert_shared()

    def test_given_prepared_snapshot_when_verified_under_writer_lock_then_remain_read_only_and_validate_fully(self):
        self.fixture(); prep.prepare_data(self.config)
        before_modules = set(sys.modules)
        listing = {str(p): p.read_bytes() for p in self.config.root.rglob('*') if p.is_file()}
        with InstanceLock(self.config.root), \
                patch('pathlib.Path.mkdir', side_effect=AssertionError('verify created directory')), \
                patch('socket.socket', side_effect=AssertionError('verify opened socket')):
            report = prep.verify_data(self.config)
        self.assertTrue(report['ok'])
        self.assertEqual({str(p): p.read_bytes() for p in self.config.root.rglob('*') if p.is_file()}, listing)
        self.assertFalse({'capture_server', 'ffbe_state', 'player_state', 'data_paths'} & (set(sys.modules) - before_modules))
        self.assert_shared()

    def test_given_prepared_snapshot_when_verified_or_opened_then_use_lean_inspection_and_detect_tampering(self):
        import revival_economy
        import revival_summons
        from ios_server import native_inputs, native_text, sound_inputs

        self.fixture()
        data = {}
        revival_economy.initialize(data)
        self.config.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.config.state_file.write_text(json.dumps(data), encoding='utf-8')
        prep.prepare_data(self.config)
        before_modules = set(sys.modules)
        listing = {str(p): p.read_bytes() for p in self.config.root.rglob('*') if p.is_file()}
        revival_summons.catalogue.cache_clear()
        self.addCleanup(revival_summons.catalogue.cache_clear)

        with InstanceLock(self.config.root), \
                patch('pathlib.Path.mkdir', side_effect=AssertionError('query created directory')), \
                patch('socket.socket', side_effect=AssertionError('query opened socket')), \
                patch.object(native_inputs, 'collect', side_effect=AssertionError('read-only query used collect')), \
                patch.object(native_inputs, 'inspect', side_effect=AssertionError('verified fast-path called full inspect')), \
                patch.object(native_inputs.SlimBannerLabelLoader, 'load', side_effect=AssertionError('verified fast-path loaded banners')), \
                patch.object(native_inputs, 'plan', side_effect=AssertionError('verified fast-path planned labels')), \
                patch.object(native_inputs, 'inspect_against_snapshot', wraps=native_inputs.inspect_against_snapshot) as inspect_spy:
            report = prep.verify_data(self.config)
            opened = prep.open_prepared(self.config)

        self.assertTrue(report['ok'])
        self.assertEqual(len(opened.files), 364)
        self.assertEqual(revival_summons.catalogue.cache_info().currsize, 0)
        self.assertEqual(inspect_spy.call_count, 2)
        expected_no_sounds = {rules.RESOURCE.name, 'F_RESOURCE_VERSION_MST_LOCALIZE', 'F_RESOURCE_CHECKSUM_MST'}
        for call in inspect_spy.call_args_list:
            self.assertEqual(set(call.kwargs['retain_tables']), expected_no_sounds)
        self.assertEqual(
            set(prep._resource_tables(vortex_art=True, sounds=True)),
            {t.name for t in sound_inputs.TABLES},
        )
        self.assertEqual(len(prep._resource_tables(vortex_art=True, sounds=True)), 6)
        self.assertEqual({str(p): p.read_bytes() for p in self.config.root.rglob('*') if p.is_file()}, listing)
        self.assertFalse({'capture_server', 'ffbe_state', 'player_state', 'data_paths'} & (set(sys.modules) - before_modules))

        non_label = next(t for t in rules.INPUT_TABLES if t.localized and t.name not in native_text.SHIPPED_TEXT_TABLES)
        non_label_path = self.source(non_label)
        st = non_label_path.stat()
        orig = non_label_path.read_bytes()
        edited = text(non_label.key, ['original^Tamp^Tamp'])
        self.assertEqual(len(edited), len(orig))
        non_label_path.write_bytes(edited)
        os.utime(non_label_path, ns=(st.st_atime_ns, st.st_mtime_ns))
        self.assertFalse(prep.verify_data(self.config)['ok'])
        with self.assertRaises(ValueError):
            prep.open_prepared(self.config)

    def test_given_table_file_hasher_when_batch_runs_or_fails_then_preserve_order_and_abort_cleanly(self):
        import threading
        from ios_server import native_inputs

        with self.assertRaisesRegex(ValueError, 'chunk size'):
            native_inputs.StreamingTableFileHasher(chunk_size=0)

        self.fixture()
        serial_results = native_inputs._hash_batch(
            [
                native_inputs.HashTarget(self.source(table), self.config.data, 'escapes', with_md5=table.localized)
                for table in rules.INPUT_TABLES[:12]
            ],
            native_inputs.StreamingTableFileHasher(chunk_size=16),
        )
        self.assertEqual(len(serial_results), 12)
        for table, result in zip(rules.INPUT_TABLES[:12], serial_results, strict=True):
            raw = self.source(table).read_bytes()
            self.assertEqual(result.sha256, hashlib.sha256(raw).hexdigest())
            if table.localized:
                self.assertEqual(result.md5, hashlib.md5(raw).hexdigest())
                self.assertEqual(result.size, len(raw))

        started = []
        finished = []
        gate = threading.Lock()
        delegate = native_inputs.StreamingTableFileHasher()

        class FailingHasher:
            def hash_file(self, target):
                with gate:
                    started.append(target.path.name)
                    index = len(started)
                if index == 2:
                    raise OSError('simulated read failure')
                result = delegate.hash_file(target)
                with gate:
                    finished.append(target.path.name)
                return result

        targets = [
            native_inputs.HashTarget(self.source(table), self.config.data, 'escapes', with_md5=table.localized)
            for table in rules.INPUT_TABLES[:40]
        ]
        with self.assertRaisesRegex(OSError, 'simulated read failure'):
            native_inputs._hash_batch(targets, FailingHasher())
        self.assertLess(len(started), len(targets))
        self.assertEqual(len(finished), len(started) - 1)

    def test_given_pre_v11_snapshot_when_verified_then_fall_back_and_report_stale(self):
        from ios_server import native_inputs

        self.fixture()
        prep.prepare_data(self.config)
        with patch.object(rules, 'PIPELINE_VERSION', 12), \
                patch.object(native_inputs.SlimBannerLabelLoader, 'load', wraps=native_inputs.SlimBannerLabelLoader().load) as spy:
            report = prep.verify_data(self.config)
        self.assertFalse(report['ok'])
        self.assertEqual(spy.call_count, 1)

    def test_project_versions_targeted_cloning_parity_and_diagnostic_import_isolation(self):
        import copy
        import reply_projection as rp

        for schema_version in (1, 6):
            tables = prep.PreparedTables(
                self.config.root,
                {'version': schema_version, 'tables': {'F_DEFINE_MST': {'version': 227001}, 'F_UNIT_MST': {'version': 227002}}},
                {},
            )
            spec = {
                'c1qYg84Q': [
                    {'a4hXTIm0': 'F_DEFINE_MST', 'wM9AfX6I': '1', 'nested': [1, 2]},
                    {'a4hXTIm0': 'F_MST_VERSION', 'wM9AfX6I': '999'},
                    {'a4hXTIm0': 'F_RSC_VERSION', 'wM9AfX6I': '888'},
                    {'a4hXTIm0': 'F_APP_VERSION_IOS', 'wM9AfX6I': '777'},
                    {'a4hXTIm0': 'F_APP_VERSION_AND', 'wM9AfX6I': '666'},
                    {'a4hXTIm0': 'UNRELATED_UNKNOWN', 'wM9AfX6I': '123'},
                ],
                'unrelated_1000': [{'idx': str(i), 'nested': [i]} for i in range(1000)],
            }
            snap = copy.deepcopy(spec)
            out_t = tables.project_versions(spec)
            out_o = tables.project_versions(spec, cloner=rp.DeepCopyGroupCloner())
            self.assertEqual(spec, snap)
            self.assertEqual(json.dumps(out_t, sort_keys=True), json.dumps(out_o, sort_keys=True))
            self.assertIs(out_t['unrelated_1000'], spec['unrelated_1000'])

        script = '''
import sys
sys.path[:0] = sys.argv[1:3]
from pathlib import Path
from ios_server.config import Configuration
from ios_server import preparation, queries
cfg = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
preparation.verify_data(cfg)
queries.doctor(cfg)
queries.status(cfg)
forbidden = {'data_paths', 'capture_server', 'ffbe_state', 'player_state'}
leaked = sorted(forbidden & set(sys.modules))
assert not leaked, f'leaked engine modules: {leaked}'
'''
        done = subprocess.run(
            [sys.executable, '-B', '-c', script, str(SOURCE), str(SOURCE / 'server'),
             str(self.config.root), str(self.config.data)],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


if __name__=='__main__': unittest.main()
