"""BDD for explicit native Vortex packs and atomic table/asset publication."""
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch
import zlib

import test_ios_preparation as harness
import test_ios_native_labels as labels
import test_ios_server as engine_harness
from ios_server import cpk, vortex_art as art, preparation as prep, native_tables as rules
from ios_server.config import Configuration
from ios_server.runtime import InstanceLock
from ios_server.table_codec import master_rows, patch_master
from ios_server.table_delivery import serve


def png(value=1):
    def chunk(kind, raw):
        return struct.pack('>I', len(raw)) + kind + raw + struct.pack('>I', zlib.crc32(kind + raw))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes([0, value, value, value]))) + chunk(b'IEND', b''))


def fixture_pack(*, alignment=8, directory='', crc=0, indexed=0, fixed_sizes=False):
    """Tiny native layout with compressed payload metadata and duplicate shipped names."""
    blobs = [('Original.png', b'original-compressed', 100), ('original.PNG', b'other-original', 101)]
    blobs.append(('spd_bn_list_dummy.png', png(), len(png())))
    columns = [('DirName', 0x30, 10, directory), ('FileName', 0x50, 10, 0),
               ('FileSize', 0x50, 4, 0), ('ExtractSize', 0x50, 4, 0),
               ('FileOffset', 0x50, 6, 0), ('ID', 0x50, 4, 0), ('UserString', 0x30, 10, '<NULL>')]
    if fixed_sizes: columns[2] = ('FileSize', 0x30, 4, 0)
    content, rows = bytearray(), []
    for index, (name, blob, extract) in enumerate(blobs):
        content.extend(b'\0' * (-len(content) % 8))
        rows.append({'FileName': name, 'FileSize': len(blob), 'ExtractSize': extract,
                     'FileOffset': 2048 + len(content), 'ID': index})
        content.extend(blob)
    toc = cpk.encode_table('CpkTocInfo', columns, rows)
    values = {'FileSize': 0, 'TotalDataSize': 0, 'ContentOffset': 4096, 'ContentSize': len(content),
              'TocOffset': 2048, 'TocSize': len(toc) + 16, 'Files': len(rows), 'Align': alignment,
              'ItocOffset': indexed, 'EnableFileCrc': crc, 'EnabledPackedSize': 0, 'EnabledDataSize': 0}
    hcols = [(name, 0x10 if name in ('FileSize', 'TotalDataSize') else 0x50, 6, 0) for name in values]
    header = cpk.encode_table('CpkHeader', hcols, [values])
    out = b'CPK ' + struct.pack('<IQ', 0, len(header)) + cpk.mask(header)
    out += b'\0' * (2048 - len(out)) + b'TOC ' + struct.pack('<IQ', 0, len(toc)) + cpk.mask(toc)
    return out + b'\0' * (4096 - len(out)) + content


def payloads(raw):
    head, _, _, rows = cpk.inspect(raw)
    return [(row['FileName'], row['ExtractSize'], row['ID'],
             raw[head['TocOffset'] + row['FileOffset']:head['TocOffset'] + row['FileOffset'] + row['FileSize']]) for row in rows]


class BannerCpk(unittest.TestCase):
    def test_given_utf_tables_when_checked_then_report_decoded_schema_spans_and_row_count(self):
        columns = [('constant', 0x30, 11, b'constant'), ('data', 0x50, 11, 0),
                   ('name', 0x50, 10, 0), ('zero', 0x10, 11, 0), ('label', 0x30, 10, 'fixed')]
        raw = cpk.encode_table('Fixture', columns, [{'data': b'payload', 'name': 'first'},
                                                   {'data': b'', 'name': 'second'}])
        for source in (raw, cpk.mask(raw), bytearray(raw)):
            with self.subTest(kind=type(source).__name__, masked=source[:4] != b'@UTF'):
                name, decoded, rows = cpk.table(source)
                checked_name, checked, count = cpk.check(source)
                self.assertEqual((checked_name, count), (name, len(rows)))
                plain = source if source[:4] == b'@UTF' else cpk.mask(source)
                self.assertEqual(len(checked), len(decoded))
                for spanned, value in zip(checked, decoded):
                    self.assertEqual(spanned[:3], value[:3])
                    if spanned[1] == 0x30 and spanned[2] == 11:
                        # Constant blobs are absolute (offset, length) spans, never copies.
                        offset, length = spanned[3]
                        self.assertEqual(bytes(plain[offset:offset + length]), value[3])
                    else:
                        self.assertEqual(spanned[3], value[3])

    def test_given_invalid_utf_cells_when_checked_then_reject_exactly_like_table(self):
        cases = []
        for storage in (0x30, 0x50):
            raw = cpk.encode_table('Fixture', [('Unused', storage, 11, b'payload')], [{'Unused': b'payload'}])
            # Corrupt a blob that the sound inspector would not otherwise consume.
            at = 37 if storage == 0x30 else 8 + struct.unpack_from('>H', raw, 10)[0]
            damaged = bytearray(raw); struct.pack_into('>I', damaged, at, len(raw))
            cases.append((f'blob-{storage:#x}', bytes(damaged), 'data offset'))
        raw = cpk.encode_table('Fixture', [('name', 0x50, 10, 0), ('id', 0x50, 4, 0)], [{'name': 'a', 'id': 1}])
        rows_at = 8 + struct.unpack_from('>H', raw, 10)[0]
        strings_at = 8 + struct.unpack_from('>I', raw, 12)[0]
        bad_string = bytearray(raw); struct.pack_into('>I', bad_string, rows_at, len(raw))
        bad_utf8 = bytearray(raw); bad_utf8[strings_at + struct.unpack_from('>I', raw, 20)[0]] = 0xff
        bad_kind = bytearray(raw); bad_kind[32] = 0x5c
        bad_layout = bytearray(raw); struct.pack_into('>H', bad_layout, 26, 9)
        cases += [('header', raw[:31], 'header'), ('string', bytes(bad_string), 'string offset'),
                  ('utf8', bytes(bad_utf8), 'utf-8'), ('kind', bytes(bad_kind), 'Unsupported CPK column'),
                  ('layout', bytes(bad_layout), 'bounds|row layout'), ('masked', cpk.mask(bytes(bad_string)), 'string offset')]
        for label, data, message in cases:
            for decoder in (cpk.table, cpk.check):
                with self.subTest(case=label, decoder=decoder.__name__), self.assertRaisesRegex(ValueError, message):
                    decoder(data)

    def test_given_native_null_strings_when_encoded_then_keep_reserved_zero_offsets(self):
        # Native TOCs and the reference builder use offset zero for UserString.
        # Decoding both offsets as '<NULL>' hides a wire-format difference.
        columns = [('UserString', 0x30, 10, '<NULL>'), ('FileName', 0x50, 10, 0)]
        raw = cpk.encode_table('CpkTocInfo', columns,
                               [{'FileName': '<NULL>'}, {'FileName': 'event_1115.png'}])
        rows_at = 8 + struct.unpack_from('>H', raw, 10)[0]
        strings_at = 8 + struct.unpack_from('>I', raw, 12)[0]
        self.assertEqual(raw[strings_at:strings_at + 7], b'<NULL>\0')
        self.assertEqual(struct.unpack_from('>I', raw, 37)[0], 0)
        self.assertEqual(struct.unpack_from('>I', raw, rows_at)[0], 0)
        self.assertGreater(struct.unpack_from('>I', raw, rows_at + 4)[0], 0)

    def test_given_native_utf_columns_when_round_tripped_then_keep_zero_constant_and_row_values(self):
        columns = [('zero', 0x10, 6, 0), ('name', 0x30, 10, 'constant'),
                   ('id', 0x50, 4, 0), ('data', 0x50, 11, 0)]
        raw = cpk.encode_table('Fixture', columns, [{'id': 7, 'data': b'bytes'}, {'id': 9, 'data': b''}])
        self.assertEqual(cpk.mask(cpk.mask(raw)), raw)
        name, result, rows = cpk.table(cpk.mask(raw))
        self.assertEqual((name, result), ('Fixture', columns))
        self.assertEqual(rows, [{'zero': 0, 'name': 'constant', 'id': 7, 'data': b'bytes'},
                                {'zero': 0, 'name': 'constant', 'id': 9, 'data': b''}])

    def test_given_flat_pack_when_extended_then_preserve_original_duplicates_compression_and_payloads(self):
        source = fixture_pack()
        out, added = cpk.rebuild(source, {'new.png': png(2), 'ORIGINAL.PNG': png(3)})
        header, _, _, rows = cpk.inspect(out)
        self.assertEqual(added, ['new.png'])
        self.assertEqual(header['FileSize'], len(out))
        self.assertEqual(header['TotalDataSize'], header['ContentSize'])
        self.assertEqual([row['FileName'].upper() for row in rows], sorted(row['FileName'].upper() for row in rows))
        self.assertEqual([row for row in payloads(out) if row[0] != 'new.png'], payloads(source))
        self.assertEqual(next(row[3] for row in payloads(out) if row[0] == 'new.png'), png(2))
        self.assertEqual(out[16:20], cpk.mask(b'@UTF'))

    def test_given_truncated_or_unsupported_pack_when_inspected_then_fail_visibly(self):
        raw = fixture_pack()
        cases = [b'', raw[:15], raw[:-1], raw.replace(b'TOC ', b'BAD ', 1),
                 fixture_pack(alignment=16), fixture_pack(directory='nested'),
                 fixture_pack(crc=1), fixture_pack(indexed=64), fixture_pack(fixed_sizes=True)]
        for data in cases:
            with self.subTest(size=len(data)), self.assertRaises(ValueError): cpk.inspect(data)
        with self.assertRaises(ValueError): cpk.rebuild(raw, {'bad/name.png': png()})
        with self.assertRaises(ValueError): cpk.rebuild(raw, {'same.png': png(), 'SAME.PNG': png()})

    def test_given_valid_or_malformed_stream_when_inspect_stream_called_then_match_inspect_without_reading_payloads(self):
        class TrackingStream:
            def __init__(self, data, max_read=None):
                self._buf = io.BytesIO(data)
                self._max_read = max_read
                self.reads = []

            def seek(self, offset, whence=0):
                return self._buf.seek(offset, whence)

            def read(self, n=-1):
                pos = self._buf.tell()
                want = n if self._max_read is None or n < 0 else min(n, self._max_read)
                chunk = self._buf.read(want)
                if chunk:
                    self.reads.append((pos, pos + len(chunk)))
                return chunk

        rebuilt, _ = cpk.rebuild(fixture_pack(), {'new.png': png(2)})
        for label, raw in (('fixture', fixture_pack()), ('rebuilt', rebuilt)):
            expected = cpk.inspect(raw)
            header = expected[0]
            header_end = 16 + struct.unpack_from('<Q', raw, 8)[0]
            toc_start = header['TocOffset']
            toc_end = toc_start + header['TocSize']
            for max_read in (None, 7):
                with self.subTest(label=label, max_read=max_read):
                    stream = TrackingStream(raw, max_read=max_read)
                    self.assertEqual(cpk.inspect_stream(stream, len(raw)), expected)
                    self.assertTrue(stream.reads)
                    for start, end in stream.reads:
                        self.assertTrue((0 <= start and end <= header_end) or (toc_start <= start and end <= toc_end),
                                        f'Unexpected read span {(start, end)} beyond CPK/TOC chunks')
                        self.assertLessEqual(end, header['ContentOffset'])

        raw = fixture_pack()
        invalid_cases = [
            ('empty', b'', 0), ('short-header', raw[:15], 15), ('truncated-payload-size', raw[:-1], len(raw) - 1),
            ('short-read-toc', raw[:2048 + 20], len(raw)), ('bad-toc-tag', raw.replace(b'TOC ', b'BAD ', 1), len(raw)),
            ('bad-align', fixture_pack(alignment=16), len(fixture_pack(alignment=16))),
            ('nested-dir', fixture_pack(directory='nested'), len(fixture_pack(directory='nested'))),
            ('crc-enabled', fixture_pack(crc=1), len(fixture_pack(crc=1))),
            ('indexed', fixture_pack(indexed=64), len(fixture_pack(indexed=64))),
            ('fixed-sizes', fixture_pack(fixed_sizes=True), len(fixture_pack(fixed_sizes=True))),
            ('negative-size', raw, -1), ('bool-size', raw, True), ('none-size', raw, None),
        ]
        for label, data, size in invalid_cases:
            with self.subTest(case=label), self.assertRaisesRegex(ValueError, 'Invalid banner CPK'):
                cpk.inspect_stream(io.BytesIO(data), size)

    def test_given_sector_padded_toc_size_and_indexed_companion_when_inspected_then_accept(self):
        raw = bytearray(fixture_pack())
        head_sz = struct.unpack_from('<Q', raw, 8)[0]
        _, hcols, hrows = cpk.table(bytes(raw[16:16 + head_sz]))
        h = dict(hrows[0])
        h['TocSize'] = h['ContentOffset'] - h['TocOffset']  # sector-aligned padded TOC size
        new_hdr = cpk.encode_table('CpkHeader', hcols, [h])
        padded = b'CPK ' + struct.pack('<IQ', 0, len(new_hdr)) + cpk.mask(new_hdr) + bytes(raw[16 + head_sz:])
        header, _, _, entries = cpk.inspect(padded)
        self.assertEqual(header['TocSize'], header['ContentOffset'] - header['TocOffset'])
        self.assertTrue(entries)
        # Indexed CPK stays rejected for rebuild/inspect(), accepted only with allow_indexed=True.
        indexed = fixture_pack(indexed=64) + b'\0' * 16
        with self.assertRaisesRegex(ValueError, 'Invalid banner CPK'):
            cpk.inspect(indexed)
        header_idx, _, _, _ = cpk.inspect(indexed, allow_indexed=True)
        self.assertEqual(header_idx['ItocOffset'], 64)

    def _unmasked_source_pack(self, *, total_files_storage=0x50, sorted_storage=0x50):
        blobs = [('z.png', png(1), len(png(1))), ('a.png', png(2), len(png(2)))]
        columns = [('DirName', 0x30, 10, ''), ('FileName', 0x50, 10, 0),
                   ('FileSize', 0x50, 4, 0), ('ExtractSize', 0x50, 4, 0),
                   ('FileOffset', 0x50, 6, 0), ('ID', 0x50, 4, 0), ('UserString', 0x30, 10, '<NULL>')]
        content, rows = bytearray(), []
        for index, (name, blob, extract) in enumerate(blobs):
            content.extend(b'\0' * (-len(content) % 8))
            rows.append({'FileName': name, 'FileSize': len(blob), 'ExtractSize': extract,
                         'FileOffset': 2048 + len(content), 'ID': index})
            content.extend(blob)
        toc = cpk.encode_table('CpkTocInfo', columns, rows)
        values = {'FileSize': 4096 + len(content), 'TotalDataSize': len(content),
                  'ContentOffset': 4096, 'ContentSize': len(content),
                  'TocOffset': 2048, 'TocSize': len(toc) + 16, 'Files': len(rows),
                  'TotalFiles': len(rows), 'Sorted': 0, 'Align': 8,
                  'EnabledPackedSize': 0, 'EnabledDataSize': 0}
        hcols = [
            (name,
             total_files_storage if name == 'TotalFiles' else sorted_storage if name == 'Sorted' else 0x50,
             6 if name not in ('Files', 'TotalFiles', 'Sorted', 'Align') else (4 if name in ('Files', 'TotalFiles') else 2),
             values[name] if ((name == 'TotalFiles' and total_files_storage == 0x30)
                              or (name == 'Sorted' and sorted_storage == 0x30)) else 0)
            for name in values
        ]
        header = cpk.encode_table('CpkHeader', hcols, [values])
        out = b'CPK ' + struct.pack('<IQ', 0xff, len(header)) + header
        out += b'\0' * (2048 - len(out)) + b'TOC ' + struct.pack('<IQ', 0xff, len(toc)) + toc
        return out + b'\0' * (4096 - len(out)) + content

    def test_given_unmasked_source_with_total_files_and_unsorted_toc_when_rebuilt_then_emit_masked_consistent_header(self):
        for label, tf_storage, sorted_storage in (
            ('per-row', 0x50, 0x50),
            ('constant', 0x30, 0x30),
        ):
            with self.subTest(storage=label):
                source = self._unmasked_source_pack(total_files_storage=tf_storage, sorted_storage=sorted_storage)
                cpk.inspect(source)
                rebuilt, added = cpk.rebuild(source, {'m.png': png(3)})
                self.assertEqual(added, ['m.png'])
                hdr, _, _, entries = cpk.inspect(rebuilt)
                self.assertEqual(cpk.inspect_stream(io.BytesIO(rebuilt), len(rebuilt))[0], hdr)
                self.assertEqual(struct.unpack_from('<I', rebuilt, 4)[0], 0)
                self.assertEqual(rebuilt[16:20], cpk.mask(b'@UTF'))
                toc_at = hdr['TocOffset']
                self.assertEqual(struct.unpack_from('<I', rebuilt, toc_at + 4)[0], 0)
                self.assertEqual(rebuilt[toc_at + 16:toc_at + 20], cpk.mask(b'@UTF'))
                self.assertEqual(hdr['Files'], 3)
                self.assertEqual(hdr['TotalFiles'], 3)
                self.assertEqual(hdr['Sorted'], 1)
                self.assertEqual([row['FileName'].upper() for row in entries], ['A.PNG', 'M.PNG', 'Z.PNG'])

    def test_given_flag_mask_contradiction_or_stale_total_files_when_inspected_then_reject(self):
        masked = fixture_pack()
        unmasked = self._unmasked_source_pack()
        toc_at = cpk.inspect(masked)[0]['TocOffset']

        def patch_flag(data, offset, flag):
            buf = bytearray(data)
            struct.pack_into('<I', buf, offset + 4, flag)
            return bytes(buf)

        # Build a CPK with stale TotalFiles != Files (using otherwise valid masked chunk flags).
        head_sz = struct.unpack_from('<Q', unmasked, 8)[0]
        _, hcols, hrows = cpk.table(unmasked[16:16 + head_sz])
        stale = dict(hrows[0], TotalFiles=hrows[0]['Files'] + 1)
        stale_hdr = cpk.encode_table('CpkHeader', hcols, [stale])
        stale_total_files = (
            b'CPK ' + struct.pack('<IQ', 0xff, len(stale_hdr)) + stale_hdr
            + unmasked[16 + head_sz:]
        )

        cases = [
            ('cpk-flag-0xff-on-masked', patch_flag(masked, 0, 0xff)),
            ('toc-flag-0xff-on-masked', patch_flag(masked, toc_at, 0xff)),
            ('cpk-flag-0-on-unmasked', patch_flag(unmasked, 0, 0)),
            ('toc-flag-0-on-unmasked', patch_flag(unmasked, toc_at, 0)),
            ('cpk-unsupported-flag', patch_flag(masked, 0, 1)),
            ('toc-unsupported-flag', patch_flag(unmasked, toc_at, 2)),
            ('stale-total-files', stale_total_files),
        ]
        for label, data in cases:
            with self.subTest(case=label):
                with self.assertRaisesRegex(ValueError, 'Invalid banner CPK'):
                    cpk.inspect(data)
                with self.assertRaisesRegex(ValueError, 'Invalid banner CPK'):
                    cpk.inspect_stream(io.BytesIO(data), len(data))



class VortexPreparation(unittest.TestCase):
    setUp = harness.NativePreparation.setUp
    fixture = harness.NativePreparation.fixture
    source = harness.NativePreparation.source
    pointer = harness.NativePreparation.pointer
    saved = labels.NativeLabelPreparation.saved
    child = engine_harness.IosServerBehavior.child

    def artwork(self, managed=False):
        self.fixture(managed)
        self.docs = self.root/'documents'; self.docs.mkdir(exist_ok=True)
        documents = {'event_art.json': {'events': {'1': {'filename': 'event_one.png'}},
                                      'dungeons': {'1': {'filename': 'Original.png'}}},
                     'event_archive.json': {'events': [{'filename': 'event_one.png'}]},
                     'event_history.json': {'added': [{'filename': 'event_missing.png'}]},
                     'raid_archive.json': {'events': [{'menu_background': 'raid.png'}]}}
        for name, doc in documents.items(): (self.docs/name).write_text(json.dumps(doc))
        self.enterContext(patch.object(art, 'HERE', self.docs))
        self.area = self.native/'en/sd/area'; self.area.mkdir(parents=True)
        (self.area/'event_one.png').write_bytes(png())
        (self.area/'raid.png').write_bytes(png(2))
        (self.area/'Original.png').write_bytes(png(3))
        raw = fixture_pack(); (self.native/art.pack_path(461)).write_bytes(raw)
        entries = {art.RESOURCE.name: {'9ZCEWn0z': art.RESOURCE_ID, '81fTkEDP': '',
                                     'pJ56sAEo': art.PACK, '3LHdc6Qa': 'area', 'unrelated': 'keep'},
                   art.VERSIONS.name: {'9ZCEWn0z': art.RESOURCE_ID, 'OzT5lSz3': '0', '86SWOBTb': '461', 'japanese': '100'},
                   art.CHECKSUM.name: {'9ZCEWn0z': art.RESOURCE_ID, 'MLOSu5E0': str(len(raw)), 'other_size': '100'}}
        for table in art.TABLES:
            rows = [row for _, row, _ in master_rows(self.source(table).read_bytes(), table.key)]
            self.source(table).write_bytes(harness.master(table.key, rows + [entries[table.name]]))

    def edit_manifest(self, pack, modify):
        doc = copy.deepcopy(pack.manifest); modify(doc)
        raw = prep._json(doc); (pack.directory/'manifest.json').write_bytes(raw)
        ref = json.loads(self.pointer().read_bytes()); ref['manifest_sha256'] = prep._sha(raw)
        self.pointer().write_bytes(prep._json(ref))

    def inner_icons(self, managed=False):
        self.artwork(managed)
        # Exercise the quarantined collector explicitly; normal hosting uses the
        # previously accepted pack until native recovery is confirmed.
        self.enterContext(patch.object(art, 'INNER_ICONS_ENABLED', True))
        document = json.loads((self.docs/'event_art.json').read_bytes())
        document['dungeons'].update({did: {'filename': 'event_one.png'}
                                     for did in ('87801', '87802', '87901')})
        (self.docs/'event_art.json').write_text(json.dumps(document))
        rows = {'F_DUNGEON_MST': [{'U9iHsau3': did, '0HUPxDf1': icon}
                                 for did, icon in (('87801', '10'), ('87802', '20'), ('87901', '10'), ('99901', '30'))],
                'F_ICON_MST': [{'0HUPxDf1': icon, 'qtkvrS60': name}
                               for icon, name in (('10', 'map_icon_3120101.png'), ('20', 'missing.png'), ('30', 'unrelated.png'))],
                art.RESOURCE.name: [{'9ZCEWn0z': '108010', '3LHdc6Qa': 'area', 'pJ56sAEo': 'area10.cpk'}],
                art.VERSIONS.name: [{'9ZCEWn0z': '108010', 'OzT5lSz3': '6', '86SWOBTb': '1'}]}
        for name, additions in rows.items():
            table = rules.BY_NAME[name]
            original = [row for _, row, _ in master_rows(self.source(table).read_bytes(), table.key, mode=table.cipher)]
            self.source(table).write_bytes(harness.master(table.key, original + additions, mode=table.cipher))
        self.icon = 'map_icon_3120101.png'
        icon_pack_raw = cpk.rebuild(fixture_pack(), {self.icon: png(4), 'unrelated.png': png(5)})[0]
        checksum_rows = [row for _, row, _ in master_rows(self.source(art.CHECKSUM).read_bytes(), art.CHECKSUM.key)]
        checksum_rows.append({'9ZCEWn0z': '108010', 'JwbkKrjA': str(len(icon_pack_raw)), 'MLOSu5E0': str(len(icon_pack_raw))})
        self.source(art.CHECKSUM).write_bytes(harness.master(art.CHECKSUM.key, checksum_rows))
        self.icon_pack = self.native/'common_lang/sd/area/Ver6_area10.cpk'
        self.icon_pack.parent.mkdir(parents=True)
        self.icon_pack.write_bytes(icon_pack_raw)

    def test_given_native_crash_quarantine_when_prepared_then_retain_previous_menu_inventory(self):
        self.inner_icons()
        with patch.object(art, 'INNER_ICONS_ENABLED', False):
            report = prep.prepare_data(self.config, vortex_art=True)
            pack = prep.load_prepared(self.config)
            files = {r[0]: r[3] for r in payloads(pack.lookup(pack.manifest['packs'][art.PACK]['path']))}
            self.assertNotIn(self.icon, files)
            self.assertEqual(set(files), {'Original.png', 'original.PNG', 'spd_bn_list_dummy.png',
                                         'event_one.png', 'raid.png'})
            self.assertNotIn('inner_icons', report['preparation']['art'])

    def test_given_inner_icons_in_area_pack_when_prepared_then_all_events_share_originals_without_master_edits(self):
        for managed in (False, True):
            with self.subTest(managed=managed):
                self.config = Configuration(self.root/('private-'+str(managed)), self.root/('content-'+str(managed)))
                self.inner_icons(managed)
                report = prep.prepare_data(self.config, vortex_art=True)
                pack = prep.load_prepared(self.config)
                files = {row[0]: row[3] for row in payloads(pack.lookup(pack.manifest['packs'][art.PACK]['path']))}
                self.assertEqual(files[self.icon], png(4))
                self.assertNotIn('unrelated.png', files)
                self.assertEqual(report['preparation']['art']['inner_icons'],
                                 {'required': 2, 'available': 1, 'missing': ['missing.png']})
                for name in ('F_DUNGEON_MST', 'F_ICON_MST'):
                    self.assertEqual(pack.manifest['tables'][name]['changed_rows'], 0)
                self.assertTrue(prep.verify_data(self.config)['ok'])
                self.assertFalse(self.config.state_file.exists())

    def test_given_localized_and_overlay_icons_when_prepared_then_use_registered_english_overlay(self):
        self.inner_icons()
        (self.icon_pack.parent/self.icon).write_bytes(png(6))
        english = self.area/'Ver1_area10.cpk'
        english.write_bytes(cpk.rebuild(fixture_pack(), {self.icon: png(7)})[0])
        (self.area/'Ver99_area10.cpk').write_bytes(cpk.rebuild(fixture_pack(), {self.icon: png(8)})[0])
        overlay = Path(self.config.engine_environment()['CDN_OVERLAY'])/'en/sd/area'/english.name
        overlay.parent.mkdir(parents=True)
        overlay.write_bytes(cpk.rebuild(fixture_pack(), {self.icon: png(9)})[0])
        prep.prepare_data(self.config, vortex_art=True)
        pack = prep.load_prepared(self.config)
        files = {r[0]: r[3] for r in payloads(pack.lookup(pack.manifest['packs'][art.PACK]['path']))}
        self.assertEqual(files[self.icon], png(9))
        record = pack.manifest['sources']['art']['images'][self.icon]
        self.assertEqual(record['path'], overlay.relative_to(self.config.data).as_posix())
        self.assertEqual(record['member_sha256'], hashlib.sha256(png(9)).hexdigest())

    def test_given_map_resource_common_icons_when_prepared_then_include_them_without_loading_scene_archives(self):
        self.inner_icons()
        name = 'area_parade_common.cpk'
        self.icon_pack.rename(self.icon_pack.parent/('Ver6_'+name))
        rows = {'F_RESOURCE_MAP_MST': [{'Nnb20keZ': '555', '3LHdc6Qa': 'area', 'pJ56sAEo': name}],
                'F_RESOURCE_MAP_VERSION_MST_LOCALIZE': [{'Nnb20keZ': '555', 'OzT5lSz3': '6', '86SWOBTb': '0'}]}
        for table_name, values in rows.items():
            table = rules.BY_NAME[table_name]
            self.source(table).write_bytes(harness.master(table.key, values, mode=table.cipher))
        prep.prepare_data(self.config, vortex_art=True)
        pack = prep.load_prepared(self.config)
        self.assertIn(self.icon, pack.manifest['packs'][art.PACK]['added'])

    def test_given_raid_menu_background_in_common_lang_pack_when_prepared_then_include_it(self):
        raid_bg = 'liveraid2019.png'
        self.inner_icons()
        (self.docs / 'raid_archive.json').write_text(json.dumps({'events': [{'menu_background': raid_bg}]}))
        raid_cpk = self.icon_pack.parent / 'Ver49_raid1_common.cpk'
        self.icon_pack.rename(raid_cpk)
        columns = [('DirName', 0x30, 10, ''), ('FileName', 0x50, 10, 0),
                   ('FileSize', 0x50, 4, 0), ('ExtractSize', 0x50, 4, 0),
                   ('FileOffset', 0x50, 6, 0), ('ID', 0x50, 4, 0), ('UserString', 0x30, 10, '<NULL>')]
        blob = png(42)
        toc = cpk.encode_table('CpkTocInfo', columns, [{
            'FileName': raid_bg, 'FileSize': len(blob), 'ExtractSize': len(blob),
            'FileOffset': 2048, 'ID': 0,
        }])
        vals = {'FileSize': 0, 'TotalDataSize': 0, 'ContentOffset': 4096, 'ContentSize': len(blob),
                'TocOffset': 2048, 'TocSize': len(toc) + 16, 'Files': 1, 'Align': 8,
                'ItocOffset': 0, 'EnableFileCrc': 0, 'EnabledPackedSize': 0, 'EnabledDataSize': 0}
        header = cpk.encode_table('CpkHeader', [(n, 0x10 if n in ('FileSize', 'TotalDataSize') else 0x50, 6, 0) for n in vals], [vals])
        out = b'CPK ' + struct.pack('<IQ', 0, len(header)) + cpk.mask(header)
        out += b'\0' * (2048 - len(out)) + b'TOC ' + struct.pack('<IQ', 0, len(toc)) + cpk.mask(toc)
        raid_cpk.write_bytes(out + b'\0' * (4096 - len(out)) + blob)
        res = rules.BY_NAME['F_RESOURCE_MST']
        ver = rules.BY_NAME['F_RESOURCE_VERSION_MST_LOCALIZE']
        chk = art.CHECKSUM
        res_rows = [r for _, r, _ in master_rows(self.source(res).read_bytes(), res.key, mode=res.cipher)]
        ver_rows = [r for _, r, _ in master_rows(self.source(ver).read_bytes(), ver.key, mode=ver.cipher)]
        chk_rows = [r for _, r, _ in master_rows(self.source(chk).read_bytes(), chk.key, mode=chk.cipher)]
        res_rows.append({'9ZCEWn0z': '99002', '3LHdc6Qa': 'area', 'pJ56sAEo': 'raid1_common.cpk'})
        ver_rows.append({'9ZCEWn0z': '99002', 'OzT5lSz3': '49', '86SWOBTb': '0'})
        chk_rows.append({'9ZCEWn0z': '99002', 'JwbkKrjA': str(raid_cpk.stat().st_size), 'MLOSu5E0': '0'})
        self.source(res).write_bytes(harness.master(res.key, res_rows, mode=res.cipher))
        self.source(ver).write_bytes(harness.master(ver.key, ver_rows, mode=ver.cipher))
        self.source(chk).write_bytes(harness.master(chk.key, chk_rows, mode=chk.cipher))
        prep.prepare_data(self.config, vortex_art=True)
        pack = prep.load_prepared(self.config)
        self.assertIn(raid_bg, pack.manifest['packs'][art.PACK]['added'])

    def test_given_changed_icon_source_when_verified_then_report_stale_and_refresh_immutably(self):
        self.inner_icons()
        prep.prepare_data(self.config, vortex_art=True)
        old = prep.load_prepared(self.config)
        self.assertFalse(prep.prepare_data(self.config)['prepared_now'])
        before = self.pointer().read_bytes()
        raw = cpk.rebuild(fixture_pack(), {self.icon: png(7), 'unrelated.png': png(5)})[0]
        self.assertEqual(len(raw), self.icon_pack.stat().st_size)
        self.icon_pack.write_bytes(raw)
        with patch.object(cpk, 'rebuild', side_effect=AssertionError('query rebuilt')):
            self.assertFalse(prep.verify_data(self.config)['ok'])
        self.assertEqual(before, self.pointer().read_bytes())
        self.assertTrue(prep.prepare_data(self.config)['prepared_now'])
        self.assertTrue(prep.verify_data(self.config)['ok'])
        for relative, raw in old.files.items():
            self.assertEqual((old.directory/relative).read_bytes(), raw)

    def test_given_corrupt_icon_or_escaping_source_when_prepared_then_keep_current_generation(self):
        self.inner_icons()
        prep.prepare_data(self.config, vortex_art=True)
        before = self.pointer().read_bytes()
        bad = bytearray(png(4)); bad[-1] ^= 1
        self.icon_pack.write_bytes(cpk.rebuild(fixture_pack(), {self.icon: bytes(bad)})[0])
        with self.assertRaisesRegex(ValueError, 'Invalid Vortex PNG'):
            prep.prepare_data(self.config)
        self.assertEqual(before, self.pointer().read_bytes())
        self.icon_pack.unlink()
        outside = self.root/'outside.cpk'; outside.write_bytes(fixture_pack())
        self.icon_pack.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, 'escapes shared data'):
            prep.prepare_data(self.config)
        self.assertEqual(before, self.pointer().read_bytes())

    def test_given_missing_source_when_supplied_then_clear_only_its_icon_gap(self):
        self.inner_icons()
        raw = self.icon_pack.read_bytes(); self.icon_pack.unlink()
        report = prep.prepare_data(self.config, vortex_art=True)
        self.assertEqual(report['preparation']['art']['inner_icons']['available'], 0)
        self.icon_pack.write_bytes(raw)
        self.assertFalse(prep.verify_data(self.config)['ok'])
        report = prep.prepare_data(self.config)
        self.assertEqual(report['preparation']['art']['inner_icons']['missing'], ['missing.png'])

    def test_given_icon_already_in_vortex_pack_when_prepared_then_preserve_original_payload(self):
        self.inner_icons()
        base = self.native/art.pack_path(461)
        raw = cpk.rebuild(base.read_bytes(), {self.icon: png(8)})[0]; base.write_bytes(raw)
        table = art.CHECKSUM
        changed, _ = patch_master(self.source(table).read_bytes(), table.key,
            lambda row: {**row, 'MLOSu5E0': str(len(raw))} if row.get('9ZCEWn0z') == art.RESOURCE_ID else row)
        self.source(table).write_bytes(changed)
        prep.prepare_data(self.config, vortex_art=True)
        pack = prep.load_prepared(self.config)
        files = {r[0]: r[3] for r in payloads(pack.lookup(pack.manifest['packs'][art.PACK]['path']))}
        self.assertEqual(files[self.icon], png(8))
        self.assertNotIn(self.icon, pack.manifest['packs'][art.PACK]['added'])

    def test_given_both_layouts_when_art_prepared_then_pack_and_three_tables_publish_together_without_query_writes(self):
        for managed in (False, True):
            with self.subTest(managed=managed):
                self.config = Configuration(self.root/('private-'+str(managed)), self.root/('content-'+str(managed)))
                self.artwork(managed)
                before = {p:p.read_bytes() for p in self.config.data.rglob('*') if p.is_file()}
                modules = set(sys.modules)
                report = prep.prepare_data(self.config, vortex_art=True); pack = prep.load_prepared(self.config)
                self.assertEqual((report['tables'], report['packs'], pack.manifest['version']), (364, 1, 6))
                self.assertEqual(report['preparation']['art'], {'named': 4, 'available': 3, 'missing_added': ['event_missing.png']})
                entry = pack.manifest['packs'][art.PACK]
                self.assertEqual(entry['added'], ['event_one.png', 'raid.png'])
                self.assertEqual(art.resource(pack.lookup(pack.manifest['tables'][art.RESOURCE.name]['path']), art.RESOURCE)['unrelated'], 'keep')
                self.assertEqual(art.resource(pack.lookup(pack.manifest['tables'][art.VERSIONS.name]['path']), art.VERSIONS)['japanese'], '100')
                with patch.object(cpk, 'rebuild', side_effect=AssertionError('query built pack')), \
                     patch.object(Path, 'mkdir', side_effect=AssertionError('query wrote')):
                    self.assertTrue(prep.verify_data(self.config)['ok'])
                self.assertEqual(before, {p:p.read_bytes() for p in self.config.data.rglob('*') if p.is_file()})
                self.assertFalse({'capture_server','ffbe_state','player_state','data_paths'} & (set(sys.modules)-modules))
                self.assertFalse(self.config.state_file.exists())

    def test_given_schema_three_when_upgraded_and_refreshed_then_retain_old_bytes_and_keep_art_enabled(self):
        self.artwork(); prep.prepare_data(self.config); old = prep.load_prepared(self.config)
        prep.prepare_data(self.config, vortex_art=True); pack = prep.load_prepared(self.config)
        entry = pack.manifest['packs'][art.PACK]
        self.assertEqual((pack.manifest['generation'], len(pack.files)), (2, 364))
        self.assertIsNotNone(pack.packs)
        self.assertNotIn(entry['path'], pack.files)
        self.assertEqual(pack.lookup(entry['path']), (pack.directory / entry['path']).read_bytes())
        for relative, raw in old.files.items(): self.assertEqual((old.directory/relative).read_bytes(), raw)
        before = self.pointer().read_bytes()
        self.assertFalse(prep.prepare_data(self.config)['prepared_now'])
        self.assertEqual(self.pointer().read_bytes(), before)
        source = self.area/'event_one.png'; self.assertEqual(len(source.read_bytes()), len(png(2)))
        source.write_bytes(png(2)); self.assertFalse(prep.verify_data(self.config)['ok'])
        self.assertTrue(prep.prepare_data(self.config)['prepared_now']); new = prep.load_prepared(self.config)
        self.assertEqual(new.manifest['version'], 6)
        self.assertGreater(new.manifest['packs'][art.PACK]['version'], pack.manifest['packs'][art.PACK]['version'])
        self.assertTrue(prep.verify_data(self.config)['ok'])

    def test_given_new_encoder_revision_when_prepared_then_refresh_pack_version_with_unchanged_images(self):
        self.artwork()
        with patch.object(art, 'PIPELINE', art.PIPELINE - 1):
            prep.prepare_data(self.config, vortex_art=True)
            old = prep.load_prepared(self.config)
        self.assertFalse(prep.verify_data(self.config)['ok'])
        self.assertTrue(prep.prepare_data(self.config)['prepared_now'])
        new = prep.load_prepared(self.config)
        self.assertEqual(new.manifest['packs'][art.PACK]['version'], old.manifest['packs'][art.PACK]['version'])
        self.assertEqual(new.manifest['packs'][art.PACK]['version_generation'], 1)
        self.assertEqual(new.manifest['sources']['art']['images'], old.manifest['sources']['art']['images'])
        self.assertEqual(new.manifest['sources']['art']['pipeline'], art.PIPELINE)
        self.assertTrue(prep.verify_data(self.config)['ok'])

    def test_given_missing_required_image_or_pack_when_preparing_then_preserve_active_generation(self):
        self.artwork(); prep.prepare_data(self.config, vortex_art=True); before = self.pointer().read_bytes()
        for path in (self.area/'event_one.png', self.native/art.pack_path(461)):
            raw = path.read_bytes(); path.unlink()
            with self.assertRaisesRegex(ValueError, 'Missing'): prep.prepare_data(self.config)
            self.assertEqual(self.pointer().read_bytes(), before); self.assertIsNotNone(prep.load_prepared(self.config))
            path.write_bytes(raw)

    def test_given_source_size_mismatch_when_preparing_then_refuse_before_publication(self):
        self.artwork(); prep.prepare_data(self.config); before = self.pointer().read_bytes()
        path = self.native/art.pack_path(461); path.write_bytes(path.read_bytes()+b'extra')
        with self.assertRaisesRegex(ValueError, 'Invalid banner CPK|size'): prep.prepare_data(self.config, vortex_art=True)
        self.assertEqual(self.pointer().read_bytes(), before)

    def test_given_source_symlink_escape_or_invalid_image_when_preparing_then_refuse_without_fallback(self):
        self.artwork(); prep.prepare_data(self.config); before = self.pointer().read_bytes()
        path = self.area/'event_one.png'; path.unlink()
        private = self.config.root/'private.png'; private.write_bytes(png())
        path.symlink_to(private)
        with self.assertRaisesRegex(ValueError, 'escapes'): prep.prepare_data(self.config, vortex_art=True)
        path.unlink(); path.write_bytes(b'invalid PNG')
        with self.assertRaisesRegex(ValueError, 'Invalid Vortex PNG'): prep.prepare_data(self.config, vortex_art=True)
        self.assertEqual(self.pointer().read_bytes(), before)

    def test_given_unsafe_metadata_name_when_preparing_then_do_not_open_it(self):
        self.artwork(); path = self.docs/'event_art.json'
        path.write_text(json.dumps({'events': {'1': {'filename': '../private.png'}}, 'dungeons': {}}))
        with self.assertRaisesRegex(ValueError, 'filename'): prep.prepare_data(self.config, vortex_art=True)
        self.assertFalse(self.pointer().exists())

    def test_given_png_with_corrupt_chunk_when_prepared_then_refuse_despite_valid_signature_and_ending(self):
        self.artwork(); path = self.area/'event_one.png'; raw = bytearray(path.read_bytes())
        raw[45] ^= 1; path.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, 'PNG chunk'): prep.prepare_data(self.config, vortex_art=True)
        self.assertFalse(self.pointer().exists())

    def test_given_missing_added_image_when_it_arrives_then_publish_it_and_clear_the_gap(self):
        self.artwork(); prep.prepare_data(self.config, vortex_art=True)
        (self.area/'event_missing.png').write_bytes(png(5))
        self.assertFalse(prep.verify_data(self.config)['ok'])
        report = prep.prepare_data(self.config); pack = prep.load_prepared(self.config)
        self.assertEqual(report['preparation']['art']['missing_added'], [])
        self.assertIn('event_missing.png', pack.manifest['packs'][art.PACK]['added'])

    def test_given_pack_version_decrease_or_overflow_when_preparing_then_advance_or_refuse_atomically(self):
        self.artwork(); version_file = self.source(art.VERSIONS)
        source = version_file.read_bytes()
        def use(version):
            raw, _ = patch_master(source, art.VERSIONS.key, lambda row:
                dict(row, **{'86SWOBTb': str(version)}) if str(row.get('9ZCEWn0z')) == art.RESOURCE_ID else row)
            version_file.write_bytes(raw)
            (self.native/art.pack_path(version)).write_bytes(fixture_pack())
        use(230461); prep.prepare_data(self.config, vortex_art=True); old = prep.load_prepared(self.config)
        use(461); prep.prepare_data(self.config); same = prep.load_prepared(self.config)
        self.assertEqual(same.manifest['packs'][art.PACK]['version'], old.manifest['packs'][art.PACK]['version'])
        self.assertEqual(same.manifest['packs'][art.PACK]['version_generation'], 1)
        self.assertTrue(prep.verify_data(self.config)['ok'])
        (self.area/'event_one.png').write_bytes(png(4))
        use(460); prep.prepare_data(self.config); new = prep.load_prepared(self.config)
        self.assertGreater(new.manifest['packs'][art.PACK]['version'], old.manifest['packs'][art.PACK]['version'])
        self.assertTrue(prep.verify_data(self.config)['ok'])
        before = self.pointer().read_bytes(); use(2147483647)
        with patch.object(cpk, 'rebuild', side_effect=AssertionError('overflow built pack')), self.assertRaisesRegex(ValueError, 'out of range'):
            prep.prepare_data(self.config)
        self.assertEqual(self.pointer().read_bytes(), before)

    def test_given_pack_write_or_pointer_failure_when_preparing_then_keep_old_generation_and_allow_retry(self):
        self.artwork(); prep.prepare_data(self.config); before = self.pointer().read_bytes()
        original_open = Path.open
        def write(path, *args, **kwargs):
            if path.suffix == '.cpk' and args and args[0] == 'wb': raise OSError('pack disk full')
            return original_open(path, *args, **kwargs)
        with patch.object(Path, 'open', write), self.assertRaisesRegex(OSError, 'disk full'):
            prep.prepare_data(self.config, vortex_art=True)
        self.assertEqual(self.pointer().read_bytes(), before)
        replace = os.replace
        def publish(source, target):
            if Path(target) == self.pointer(): raise OSError('pointer failure')
            return replace(source, target)
        with patch.object(prep.os, 'replace', publish), self.assertRaisesRegex(OSError, 'pointer failure'):
            prep.prepare_data(self.config, vortex_art=True)
        self.assertEqual(self.pointer().read_bytes(), before)
        self.assertTrue(prep.prepare_data(self.config, vortex_art=True)['prepared_now'])
        self.assertTrue(prep.verify_data(self.config)['ok'])

    def test_given_busy_runtime_when_art_preparation_runs_then_refuse(self):
        self.artwork()
        with InstanceLock(self.config.root), self.assertRaisesRegex(RuntimeError, 'Another iOS'):
            prep.prepare_data(self.config, vortex_art=True)
        self.assertFalse(self.pointer().exists())

    def test_given_corrupt_or_escaping_published_pack_when_verified_then_fail_without_repair(self):
        self.artwork(); prep.prepare_data(self.config, vortex_art=True); pack = prep.load_prepared(self.config)
        path = pack.directory/pack.manifest['packs'][art.PACK]['path']; raw = path.read_bytes()
        path.write_bytes(raw[:-1]+b'X')
        self.assertFalse(prep.verify_data(self.config)['ok']); self.assertEqual(path.read_bytes(), raw[:-1]+b'X')
        path.unlink(); outside = self.config.root/'outside.cpk'; outside.write_bytes(raw); path.symlink_to(outside)
        self.assertFalse(prep.verify_data(self.config)['ok'])

    def test_given_rehashed_wrong_checksum_table_when_loaded_then_refuse_pack_disagreement(self):
        self.artwork(); prep.prepare_data(self.config, vortex_art=True); pack = prep.load_prepared(self.config)
        entry = pack.manifest['tables'][art.CHECKSUM.name]
        raw, _ = patch_master(pack.lookup(entry['path']), art.CHECKSUM.key,
            lambda row: dict(row, MLOSu5E0='1') if str(row.get('9ZCEWn0z')) == art.RESOURCE_ID else row)
        (pack.directory/entry['path']).write_bytes(raw)
        def modify(doc): doc['tables'][art.CHECKSUM.name].update(size=len(raw), sha256=prep._sha(raw), md5=hashlib.md5(raw).hexdigest())
        self.edit_manifest(pack, modify)
        with self.assertRaisesRegex(ValueError, 'disagrees'): prep.load_prepared(self.config)

    def test_given_prepared_pack_get_and_head_when_served_then_return_exact_bytes_and_refuse_stock_versions(self):
        self.artwork(); prep.prepare_data(self.config, vortex_art=True); pack = prep.load_prepared(self.config)
        entry = pack.manifest['packs'][art.PACK]
        for method in ('GET', 'HEAD'):
            handler = type('Handler', (), {'command':method, 'wfile':io.BytesIO(), 'headers':{}})()
            handler.send_response = lambda value: setattr(handler, 'status', value)
            handler.send_header = lambda key, value: handler.headers.update({key:value})
            handler.end_headers = lambda: None
            self.assertTrue(serve(handler, pack, entry['path'])); self.assertEqual(handler.status, 200)
            self.assertEqual(handler.wfile.getvalue(), pack.lookup(entry['path']) if method == 'GET' else b'')
            self.assertEqual(handler.headers['Content-Length'], str(entry['size']))
            self.assertTrue(serve(handler, pack, art.pack_path(461))); self.assertEqual(handler.status, 404)
            self.assertFalse(serve(handler, pack, 'common_lang/sd/other.cpk'))

    def test_given_cli_art_option_when_prepared_and_verified_then_emit_one_json_document_and_retain_choice(self):
        self.artwork()
        script = '''
import json,sys,io
from contextlib import redirect_stdout
from pathlib import Path
sys.path[:0]=sys.argv[1:3]
from ios_server import vortex_art
from ios_server.cli import main
vortex_art.HERE=Path(sys.argv[5])
for command,extra in [('prepare-data',['--vortex-art']),('verify-data',[]),('prepare-data',[])]:
    out=io.StringIO()
    with redirect_stdout(out):code=main([command,'--root',sys.argv[3],'--data',sys.argv[4],*extra])
    result=json.loads(out.getvalue());assert code==0 and result['packs']==1,result
assert not {'capture_server','data_paths','player_state'} & set(sys.modules)
'''
        done = self.child(script, str(self.config.root), str(self.config.data), str(self.docs))
        self.assertEqual(done.returncode, 0, done.stdout+done.stderr)
        self.assertFalse(self.config.state_file.exists())

    def test_given_art_engine_when_initialized_then_encrypted_versions_and_native_pack_get_head_agree_without_writes(self):
        import test_ios_sound_delivery as sound_fixture
        from ios_server import banner_inputs, banner_snapshots, home_banners, sound_snapshots
        self.artwork()
        sound_fixture.SoundTableDelivery.install(self)
        for relative in ('mst_decoded','text_decoded','client/files/common_lang'):
            (self.config.data/relative).mkdir(parents=True, exist_ok=True)
        engine_harness.IosServerBehavior.write_masters(self, self.config.data/'mst_decoded')
        prefix = '''
import json,os,sys
from pathlib import Path
sys.path[:0]=sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
from ios_server import vortex_art
import os
os.environ['EXVIUS_FREE_EVENT_UNITS']='0'
vortex_art.HERE=Path(sys.argv[5])
config=Configuration(Path(sys.argv[3]),Path(sys.argv[4]))
'''
        done = self.child(prefix+'''
engine=Engine(config)
try:engine.initialize_campaign()
finally:engine.close()
''', str(self.config.root), str(self.config.data), str(self.docs))
        self.assertEqual(done.returncode, 0, done.stdout+done.stderr)
        documents = json.loads((home_banners.HERE / 'event_art.json').read_bytes())
        _, row = next(iter(documents['events'].items()))
        (self.area / row['filename']).write_bytes(png())
        banner_dir = self.config.data / 'cpk_extract/en/banner'
        banner_dir.mkdir(parents=True, exist_ok=True)
        (banner_dir / banner_inputs.DEFAULT).write_bytes(png())
        sound_snapshots.prepare(self.config)
        banner_snapshots.prepare(self.config)
        home_banners.prepare(self.config)
        prep.prepare_data(self.config, vortex_art=True, sounds=True)
        done = self.child(prefix+'''
from local_game import LocalGame
import ffbe_crypto as crypto
engine=Engine(config,prepared=True)
try:
    server=engine.initialize();pack=engine.tables
    ep=json.loads((Path(sys.argv[2])/'endpoints.json').read_text())['by_class']['InitializeRequest']
    key=crypto.key16(ep['encode_key'])
    body={'TEAYk6R1':{'z5hB3P01':ep['request_id'],'ytHoz4E2':'1','9K0Pzcpd':'1167'},
          't7n6cVWf':{'qrVcDe48':crypto.cbc_encrypt(key,b'{}',double_pad=True)}}
    response=LocalGame.request(engine,'POST',ep['url'],json.dumps(body));assert response.status==200
    out=json.JSONDecoder().raw_decode(crypto.cbc_decrypt(key,json.loads(response.body)['t7n6cVWf']['qrVcDe48']).decode())[0]
    versions={row['a4hXTIm0']:int(row['wM9AfX6I']) for row in out['c1qYg84Q']}
    assert len(versions)==len(out['c1qYg84Q'])==len(engine.tables.manifest['tables'])+2
    assert {name:value for name,value in versions.items() if name not in engine.tables.manifest['tables']}=={'F_MST_VERSION':1,'F_RSC_VERSION':1}
    saved=config.state_file.read_bytes()
    def guard(event,args):
        if event.startswith('socket.'):raise AssertionError('query network')
        if event=='open' and len(args)>2 and isinstance(args[2],int) and args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):raise AssertionError('query write')
        if event in ('os.mkdir','os.rename','os.remove'):raise AssertionError('query mutation')
    sys.addaudithook(guard)
    for name,entry in pack.manifest['tables'].items():
        assert versions[name]==entry['version']
        response=LocalGame.request(engine,'GET','/'+entry['path'])
        assert response.status==200 and response.body==pack.lookup(entry['path'])
    entry=pack.manifest['packs'][vortex_art.PACK]
    for method in ('GET','HEAD'):
        response=LocalGame.request(engine,method,'/'+entry['path'])
        assert response.status==200 and response.headers['Content-Length']==str(entry['size'])
        assert response.body==(pack.lookup(entry['path']) if method=='GET' else b'')
    assert LocalGame.request(engine,'GET','/'+vortex_art.pack_path(461)).status==404
    assert LocalGame.request(engine,'GET','/en/sd/area/%2e%2e/private.cpk').status==400
    assert config.state_file.read_bytes()==saved
finally:engine.close()
''', str(self.config.root), str(self.config.data), str(self.docs))
        self.assertEqual(done.returncode, 0, done.stdout[-4000:]+done.stderr)

    def _setup_raid_and_candidates(self):
        raid_bg = 'liveraid2019.png'
        self.artwork()
        (self.docs / 'raid_archive.json').write_text(json.dumps({'events': [{'menu_background': raid_bg}]}))
        common_area = self.native / 'common_lang/sd/area'
        common_area.mkdir(parents=True, exist_ok=True)
        raid_cpk = common_area / 'Ver49_raid1_common.cpk'
        raid_bytes = cpk.rebuild(fixture_pack(), {raid_bg: png(42), 'unrelated_raid.png': png(9)})[0]
        raid_cpk.write_bytes(raid_bytes)
        alpha_cpk = common_area / 'Ver1_alpha.cpk'
        alpha_cpk.write_bytes(cpk.rebuild(fixture_pack(), {'other_alpha.png': png(11)})[0])
        res = rules.BY_NAME['F_RESOURCE_MST']
        ver = rules.BY_NAME['F_RESOURCE_VERSION_MST_LOCALIZE']
        chk = art.CHECKSUM
        res_rows = [r for _, r, _ in master_rows(self.source(res).read_bytes(), res.key, mode=res.cipher)]
        ver_rows = [r for _, r, _ in master_rows(self.source(ver).read_bytes(), ver.key, mode=ver.cipher)]
        chk_rows = [r for _, r, _ in master_rows(self.source(chk).read_bytes(), chk.key, mode=chk.cipher)]
        res_rows += [
            {'9ZCEWn0z': '99001', '3LHdc6Qa': 'area', 'pJ56sAEo': 'alpha.cpk'},
            {'9ZCEWn0z': '99002', '3LHdc6Qa': 'area', 'pJ56sAEo': 'raid1_common.cpk'},
        ]
        ver_rows += [
            {'9ZCEWn0z': '99001', 'OzT5lSz3': '1', '86SWOBTb': '0'},
            {'9ZCEWn0z': '99002', 'OzT5lSz3': '49', '86SWOBTb': '0'},
        ]
        chk_rows += [
            {'9ZCEWn0z': '99001', 'JwbkKrjA': str(alpha_cpk.stat().st_size), 'MLOSu5E0': '0'},
            {'9ZCEWn0z': '99002', 'JwbkKrjA': str(raid_cpk.stat().st_size), 'MLOSu5E0': '0'},
        ]
        self.source(res).write_bytes(harness.master(res.key, res_rows, mode=res.cipher))
        self.source(ver).write_bytes(harness.master(ver.key, ver_rows, mode=ver.cipher))
        self.source(chk).write_bytes(harness.master(chk.key, chk_rows, mode=chk.cipher))
        return raid_bg, alpha_cpk, raid_cpk

    def test_given_loose_art_and_raid_cpks_when_inspected_then_match_collect_without_retaining_bytes_or_writes(self):
        from ios_server import native_inputs
        self._setup_raid_and_candidates()
        encrypted = native_inputs.inspect(self.config, retain_tables=prep._resource_tables(vortex_art=True)).retained_sources
        plaintext = {}
        for name, (ver_num, raw) in encrypted.items():
            table = rules.BY_NAME[name]
            rows = [row for _, row, _ in master_rows(raw, table.key, mode=table.cipher)]
            plaintext[name] = (ver_num, '\n'.join(json.dumps(r, separators=(',', ':')) for r in rows).encode('utf-8'))
        for label, sources in (('encrypted', encrypted), ('plaintext', plaintext)):
            with self.subTest(table_format=label):
                before_root = {p: p.read_bytes() for p in self.config.root.rglob('*') if p.is_file()}
                before_data = {p: p.read_bytes() for p in self.config.data.rglob('*') if p.is_file()}
                modules = set(sys.modules)
                with patch.object(cpk, 'inspect', side_effect=AssertionError('inspect used whole-pack cpk.inspect')), \
                     patch.object(Path, 'mkdir', side_effect=AssertionError('inspect created dir')):
                    inv = art.inspect(self.config, sources)
                col = art.collect(self.config, sources)
                self.assertIsInstance(inv, art.SourceInventory)
                self.assertFalse(hasattr(inv, 'raw'))
                self.assertFalse(hasattr(inv, 'images'))
                self.assertEqual((inv.version, inv.provenance, inv.coverage),
                                 (col.version, col.provenance, col.coverage))
                self.assertEqual(before_root, {p: p.read_bytes() for p in self.config.root.rglob('*') if p.is_file()})
                self.assertEqual(before_data, {p: p.read_bytes() for p in self.config.data.rglob('*') if p.is_file()})
                self.assertFalse({'capture_server', 'ffbe_state', 'player_state', 'data_paths'} & (set(sys.modules) - modules))

    def test_given_candidate_resource_cpks_when_inspected_then_skip_hashing_non_matching_cpks_and_detect_edits(self):
        from ios_server import native_inputs, vortex_icons
        raid_bg, alpha_cpk, raid_cpk = self._setup_raid_and_candidates()
        sources = native_inputs.inspect(self.config, retain_tables=prep._resource_tables(vortex_art=True)).retained_sources
        hashed_sizes, inspected_sizes = [], []
        orig_hash = vortex_icons._hash_stream
        orig_inspect_stream = cpk.inspect_stream
        with patch.object(vortex_icons, '_hash_stream', side_effect=lambda s, sz: hashed_sizes.append(sz) or orig_hash(s, sz)), \
             patch.object(cpk, 'inspect_stream', side_effect=lambda s, sz, **kw: inspected_sizes.append(sz) or orig_inspect_stream(s, sz, **kw)):
            inv = art.inspect(self.config, sources)
        self.assertIn(raid_bg, inv.provenance['images'])
        self.assertIn(alpha_cpk.stat().st_size, inspected_sizes)
        self.assertIn(raid_cpk.stat().st_size, inspected_sizes)
        self.assertEqual(hashed_sizes, [raid_cpk.stat().st_size])

        alpha_raw = alpha_cpk.read_bytes()
        alpha_cpk.write_bytes(alpha_raw.replace(b'TOC ', b'BAD ', 1))
        with self.assertRaisesRegex(ValueError, 'Invalid banner CPK'):
            art.inspect(self.config, sources)
        alpha_cpk.write_bytes(alpha_raw)

        prep.prepare_data(self.config, vortex_art=True)
        self.assertTrue(prep.verify_data(self.config)['ok'])

        # Same-size edit to an unrelated member in the matched raid CPK must invalidate verify_data.
        unrelated_edit = cpk.rebuild(fixture_pack(), {raid_bg: png(42), 'unrelated_raid.png': png(12)})[0]
        self.assertEqual(len(unrelated_edit), raid_cpk.stat().st_size)
        raid_cpk.write_bytes(unrelated_edit)
        self.assertFalse(prep.verify_data(self.config)['ok'])

        # Same-size edit to the matched member itself must also invalidate verify_data.
        matched_edit = cpk.rebuild(fixture_pack(), {raid_bg: png(43), 'unrelated_raid.png': png(9)})[0]
        self.assertEqual(len(matched_edit), len(unrelated_edit))
        raid_cpk.write_bytes(matched_edit)
        self.assertFalse(prep.verify_data(self.config)['ok'])

    def test_given_symlinks_and_overlay_when_inspected_or_collected_then_preserve_containment_and_precedence(self):
        from ios_server import native_inputs
        raid_bg, alpha_cpk, raid_cpk = self._setup_raid_and_candidates()
        overlay_root = Path(self.config.engine_environment()['CDN_OVERLAY'])
        overlay_area = overlay_root / 'en/sd/area'
        overlay_area.mkdir(parents=True, exist_ok=True)
        (overlay_area / 'event_one.png').write_bytes(png(77))
        overlay_common = overlay_root / 'common_lang/sd/area'
        overlay_common.mkdir(parents=True, exist_ok=True)
        (overlay_common / raid_cpk.name).write_bytes(cpk.rebuild(fixture_pack(), {raid_bg: png(88)})[0])
        sources = native_inputs.inspect(self.config, retain_tables=prep._resource_tables(vortex_art=True)).retained_sources
        inv = art.inspect(self.config, sources)
        col = art.collect(self.config, sources)
        self.assertEqual((inv.version, inv.provenance, inv.coverage), (col.version, col.provenance, col.coverage))
        self.assertEqual(inv.provenance['images']['event_one.png']['path'],
                         (overlay_area / 'event_one.png').relative_to(self.config.data).as_posix())
        self.assertEqual(inv.provenance['images'][raid_bg]['path'],
                         (overlay_common / raid_cpk.name).relative_to(self.config.data).as_posix())

        outside_png = self.root / 'outside.png'
        outside_png.write_bytes(png(5))
        loose = overlay_area / 'event_one.png'
        loose.unlink()
        loose.symlink_to(outside_png)
        for fn in (art.inspect, art.collect):
            with self.assertRaisesRegex(ValueError, 'escapes shared data'):
                fn(self.config, sources)
        loose.unlink()
        loose.symlink_to(self.config.data / 'missing_target.png')
        for fn in (art.inspect, art.collect):
            with self.assertRaisesRegex(ValueError, 'Invalid Vortex source link'):
                fn(self.config, sources)
        loose.unlink()

        outside_cpk = self.root / 'outside_cand.cpk'
        outside_cpk.write_bytes(fixture_pack())
        cand_link = overlay_common / alpha_cpk.name
        cand_link.symlink_to(outside_cpk)
        for fn in (art.inspect, art.collect):
            with self.assertRaisesRegex(ValueError, 'escapes shared data'):
                fn(self.config, sources)
        cand_link.unlink()
        cand_link.symlink_to(self.config.data / 'missing_cand.cpk')
        for fn in (art.inspect, art.collect):
            with self.assertRaisesRegex(ValueError, 'Invalid Vortex source link'):
                fn(self.config, sources)

    def _mock_handler(self, method):
        handler = type('Handler', (), {'command': method, 'wfile': io.BytesIO(), 'headers': {}, 'ended': False})()
        handler.send_response = lambda value: setattr(handler, 'status', value)
        handler.send_header = lambda key, value: handler.headers.update({key: value})
        handler.end_headers = lambda: setattr(handler, 'ended', True)
        return handler

    def test_given_descriptor_backed_pack_when_served_then_stream_get_omit_head_body_and_refuse_stock_without_caching(self):
        self.artwork()
        prep.prepare_data(self.config, vortex_art=True)
        pack = prep.load_prepared(self.config)
        entry = pack.manifest['packs'][art.PACK]
        expected_bytes = (pack.directory / entry['path']).read_bytes()
        self.assertIsInstance(pack.packs, art.Delivery)
        self.assertNotIn(entry['path'], pack.files)
        for method in ('GET', 'HEAD'):
            handler = self._mock_handler(method)
            self.assertTrue(serve(handler, pack, entry['path']))
            self.assertEqual(handler.status, 200)
            self.assertEqual(handler.headers['Content-Length'], str(entry['size']))
            self.assertEqual(handler.headers['Cache-Control'], 'no-store')
            self.assertEqual(handler.wfile.getvalue(), expected_bytes if method == 'GET' else b'')
            stock_handler = self._mock_handler(method)
            self.assertTrue(serve(stock_handler, pack, art.pack_path(461)))
            self.assertEqual(stock_handler.status, 404)
            self.assertEqual(stock_handler.wfile.getvalue(), b'')
        self.assertNotIn(entry['path'], pack.files)
        self.assertEqual(list(vars(pack.packs).keys()), ['root', 'directory', 'artifacts'])

    def test_given_bound_vortex_pack_when_tampered_deleted_fifo_or_symlinked_after_startup_then_return_empty_500(self):
        from ios_server import verified_blob
        self.artwork()
        prep.prepare_data(self.config, vortex_art=True)
        pack = prep.load_prepared(self.config)
        entry = pack.manifest['packs'][art.PACK]
        pack_file = pack.directory / entry['path']
        raw = pack_file.read_bytes()

        # 1. Same-size in-place edit after startup; verify descriptor closes cleanly.
        opened_streams = []
        orig_open_regular = verified_blob.open_regular
        def tracking_open_regular(path):
            stream = orig_open_regular(path)
            opened_streams.append(stream)
            return stream
        pack_file.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
        with patch.object(verified_blob, 'open_regular', tracking_open_regular):
            for method in ('GET', 'HEAD'):
                handler = self._mock_handler(method)
                self.assertTrue(serve(handler, pack, entry['path']))
                self.assertEqual(handler.status, 500)
                self.assertEqual(handler.headers['Content-Length'], '0')
                self.assertEqual(handler.wfile.getvalue(), b'')
        self.assertEqual(len(opened_streams), 2)
        self.assertTrue(all(s.closed for s in opened_streams))

        # 2. Deleted after startup.
        pack_file.unlink()
        for method in ('GET', 'HEAD'):
            handler = self._mock_handler(method)
            self.assertTrue(serve(handler, pack, entry['path']))
            self.assertEqual(handler.status, 500)
            self.assertEqual(handler.wfile.getvalue(), b'')

        # 3. Replaced by a FIFO after startup (must not block).
        os.mkfifo(pack_file)
        for method in ('GET', 'HEAD'):
            handler = self._mock_handler(method)
            self.assertTrue(serve(handler, pack, entry['path']))
            self.assertEqual(handler.status, 500)
            self.assertEqual(handler.wfile.getvalue(), b'')
        pack_file.unlink()

        # 4. Replaced by escaping symlink and private symlink after startup.
        outside = self.root / 'outside_published.cpk'
        outside.write_bytes(raw)
        inside = pack.directory / 'inside_copy.cpk'
        inside.write_bytes(raw)
        for target in (outside, inside):
            pack_file.symlink_to(target)
            for method in ('GET', 'HEAD'):
                handler = self._mock_handler(method)
                self.assertTrue(serve(handler, pack, entry['path']))
                self.assertEqual(handler.status, 500)
                self.assertEqual(handler.wfile.getvalue(), b'')
            pack_file.unlink()

    def test_given_prepared_vortex_when_verify_or_open_prepared_called_then_use_inspect_without_collect(self):
        import revival_economy
        self.artwork()
        state = {}
        revival_economy.initialize(state)
        self.config.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.config.state_file.write_text(json.dumps(state), encoding='utf-8')
        prep.prepare_data(self.config, vortex_art=True)
        with InstanceLock(self.config.root), \
                patch.object(art, 'collect', side_effect=AssertionError('read-only query used vortex_art.collect')), \
                patch.object(art, 'inspect', wraps=art.inspect) as inspect_spy:
            report = prep.verify_data(self.config)
            opened = prep.open_prepared(self.config)
        self.assertTrue(report['ok'])
        self.assertEqual(inspect_spy.call_count, 2)
        self.assertEqual(len(opened.files), 364)
        self.assertIsNotNone(opened.packs)
        self.assertNotIn(opened.manifest['packs'][art.PACK]['path'], opened.files)

    def test_given_drifted_spdungeon1_size_and_companion_area_cpk_when_prepared_then_embed_all_banners(self):
        self.artwork()
        # Simulate upstream content-r44 / content-r49: stale MLOSu5E0 on spdungeon1.cpk
        chk_rows = [row for _, row, _ in master_rows(self.source(art.CHECKSUM).read_bytes(), art.CHECKSUM.key)]
        for row in chk_rows:
            if row.get('9ZCEWn0z') == art.RESOURCE_ID:
                row['MLOSu5E0'] = '123'
        self.source(art.CHECKSUM).write_bytes(harness.master(art.CHECKSUM.key, chk_rows))

        # Add a required event banner stored uncompressed inside companion Ver1_spdungeon9.cpk.
        companion_img = png(9)
        companion_cpk, _ = cpk.rebuild(fixture_pack(), {'companion_event.png': companion_img})
        (self.area / 'Ver1_spdungeon9.cpk').write_bytes(companion_cpk)
        ev_doc = json.loads((self.docs / 'event_archive.json').read_text())
        ev_doc['events'].append({'filename': 'companion_event.png'})
        (self.docs / 'event_archive.json').write_text(json.dumps(ev_doc))
        ea_doc = json.loads((self.docs / 'event_art.json').read_text())
        ea_doc['dungeons']['2'] = {'filename': 'companion_event.png'}
        (self.docs / 'event_art.json').write_text(json.dumps(ea_doc))
        entries = {
            art.RESOURCE.name: {'9ZCEWn0z': '108109', '81fTkEDP': '', 'pJ56sAEo': 'spdungeon9.cpk', '3LHdc6Qa': 'area'},
            art.VERSIONS.name: {'9ZCEWn0z': '108109', 'OzT5lSz3': '0', '86SWOBTb': '1'},
        }
        for table in (art.RESOURCE, art.VERSIONS):
            rows = [row for _, row, _ in master_rows(self.source(table).read_bytes(), table.key)]
            self.source(table).write_bytes(harness.master(table.key, rows + [entries[table.name]]))

        # Checksum row is missing for spdungeon9.cpk too; prepare_data with upfront should synthesize it.
        report = prep.prepare_data(self.config, vortex_art=True)
        self.assertTrue(report['ok'])
        snap = prep.load_prepared(self.config)
        pack_entry = snap.manifest['packs'][art.PACK]
        self.assertIn('companion_event.png', pack_entry['added'])
        packed = dict((n, b) for n, _, _, b in payloads(snap.lookup(pack_entry['path'])))
        self.assertEqual(packed['companion_event.png'], companion_img)
        chk_after = {
            r.get('9ZCEWn0z'): r for _, r, _ in master_rows(
                snap.lookup(snap.manifest['tables'][art.CHECKSUM.name]['path']), art.CHECKSUM.key
            )
            if r.get('9ZCEWn0z')
        }
        self.assertEqual(chk_after[art.RESOURCE_ID]['MLOSu5E0'], str(pack_entry['size']))
        self.assertEqual(chk_after['108109']['MLOSu5E0'], str(len(companion_cpk)))
        self.assertTrue(prep.verify_data(self.config)['ok'])

    def test_given_pipeline_4_snapshot_with_legacy_cpk_header_when_upgraded_then_preserve_unchanged_versions(self):
        import revival_economy
        self.artwork()
        state = {}
        revival_economy.initialize(state)
        self.config.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.config.state_file.write_text(json.dumps(state), encoding='utf-8')

        # Build a pipeline-4 snapshot first, then rewrite its published spdungeon1.cpk
        # with the legacy 0xff flag on a masked header to simulate an existing gen-23 install.
        with patch.object(art, 'PIPELINE', 4):
            prep.prepare_data(self.config, vortex_art=True)
        legacy = prep.load_prepared(self.config)
        pack_entry = legacy.manifest['packs'][art.PACK]
        pack_file = legacy.directory / pack_entry['path']
        raw = bytearray(pack_file.read_bytes())
        struct.pack_into('<I', raw, 4, 0xff)  # Legacy mismatched flag on masked @UTF header.
        legacy_raw = bytes(raw)
        pack_file.write_bytes(legacy_raw)
        sha = hashlib.sha256(legacy_raw).hexdigest()
        md5 = hashlib.md5(legacy_raw).hexdigest()

        def downgrade(doc):
            doc['packs'][art.PACK]['sha256'] = sha
            doc['packs'][art.PACK]['md5'] = md5

        self.edit_manifest(legacy, downgrade)

        # Strict inspection rejects the legacy pack directly.
        with self.assertRaisesRegex(ValueError, 'Invalid banner CPK'):
            cpk.inspect(legacy_raw)

        # verify_data and open_prepared reject the pipeline-4 snapshot as stale.
        with InstanceLock(self.config.root):
            report = prep.verify_data(self.config)
            self.assertFalse(report['ok'])
            with self.assertRaisesRegex(ValueError, 'stale'):
                prep.open_prepared(self.config)

        # prepare_data reads the pipeline-4 snapshot via legacy tolerance and upgrades cleanly.
        upgraded_report = prep.prepare_data(self.config, vortex_art=True)
        self.assertTrue(upgraded_report['ok'])
        self.assertTrue(upgraded_report['prepared_now'])
        upgraded = prep.load_prepared(self.config)
        self.assertEqual(upgraded.manifest['sources']['art']['pipeline'], 5)
        self.assertGreater(upgraded.manifest['packs'][art.PACK]['version'], pack_entry['version'])
        repaired_raw = upgraded.lookup(upgraded.manifest['packs'][art.PACK]['path'])
        cpk.inspect(repaired_raw)
        self.assertEqual(struct.unpack_from('<I', repaired_raw, 4)[0], 0)
        # Unchanged tables retain their carried-forward versions.
        for name, entry in legacy.manifest['tables'].items():
            if name not in (art.VERSIONS.name, art.CHECKSUM.name):
                self.assertEqual(upgraded.manifest['tables'][name]['version'], entry['version'])
        self.assertTrue(prep.verify_data(self.config)['ok'])


if __name__ == '__main__': unittest.main()
