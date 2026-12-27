"""Native master, map-page and normal-flow checks for two authored quest chains."""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys
import unittest

from decode_client_data import client_manifest
from native_master_index import build_index_plain
from repair_quest_chains import ROOT, CONTENT, build, encode_events, sid

spec = importlib.util.spec_from_file_location('quest_native_pages', ROOT / 'source/build/inspect-map-chests-20261027.py')
native = importlib.util.module_from_spec(spec)
previous = sys.argv
try:
    sys.argv = ['native-pages']
    spec.loader.exec_module(native)
finally:
    sys.argv = previous


def member(path, name):
    archive = native.cpk.load(str(path))
    return next(archive.file_bytes(i) for i, entry in enumerate(archive.file_infos())
                if entry.full_path == name)


def parse_map(data, base, *, restored=False):
    r = native.Reader(data)
    size, version = r.integer(), r.integer()
    assert size == len(data)
    r.take(12 if version >= 1009 else 0)
    r.take(4 if version >= 1022 else 0)
    if base:
        r.integer()
    for _ in range(r.integer()):
        r.short(); r.string()
    if base and version > 1014:
        r.take(4 * r.short())
    maps = {}
    for _ in range(r.short()):
        start = r.pos
        length, mapid = r.integer(), r.short()
        entry = {'events': [], 'plane': None}
        if base:
            r.integer()
            width, height = r.short(), r.short()
            r.byte()
            cells = width * height
            for _ in range(4):
                if r.byte():
                    r.take(cells * 4)
            if version >= 1033:
                r.take(cells * 4)
            entry.update(width=width, height=height, collision=r.take(cells))
            if version >= 1015:
                entry['plane'] = r.take(cells)
            if version >= 1019:
                r.take(9 * r.integer())
                if version >= 1040:
                    r.take(9 * r.integer())
            for _ in range(r.short()):
                r.take(12)
                hit, display = r.byte(), r.byte()
                if display:
                    r.take(13)
                if hit:
                    r.take(8)
        elif version >= 1015:
            entry['plane'] = r.take(r.integer() * r.integer())
        for _ in range(r.short()):
            event_start = r.pos
            ident = r.integer() if version >= 1024 else r.short()
            kind = r.byte()
            xy = [r.integer(), r.integer()]
            r.take(14 + 2 * (version >= 1046))
            pages = []
            for _ in range(r.byte()):
                page_start = r.pos
                conditions, commands = native.page(r, kind, version)
                if restored:
                    # Decode page labels independently. The old reader skipped them.
                    header = native.Reader(data[page_start:r.pos])
                    if header.byte():
                        header.take((4 if kind == 1 else 2) + 11 + (version >= 1034) + (version >= 1045))
                    header.take(4)
                    header.take(5 * header.byte())
                    labels = [header.short() for _ in range(header.byte())]
                    size = header.integer()
                    script_start = page_start + header.pos
                    offsets = [offset - script_start for _, _, offset in commands]
                    if script_start + size != r.pos or not set(labels) <= set(offsets + [size]):
                        raise AssertionError((ident, "invalid script boundary", labels))
                    ops = [op for op, _, _ in commands]
                    if any(op in (38, 4, 75) for op in ops):
                        branch, = [i for i, op in enumerate(ops) if op == 38]
                        if (ops[branch:branch+10] != [38, 1, 8, 1, 4, 1, 8, 1, 75, 1]
                                or any(ops.count(op) != 1 for op in (38,4,75))):
                            raise AssertionError((ident, "wrong completion flow", ops))
                        check = commands[branch][1]
                        expected = [offsets[branch+6], size]
                        if (labels != expected or len(check) != 10 or check[0] != 0
                                or commands[branch+4][1].hex() != '0001'
                                or commands[branch+8][1] != check[1:9]):
                            raise AssertionError((ident, "wrong quest jump destinations or step", labels, expected))
                pages.append({'conditions': [list(c) for c in conditions], 'commands': [
                    {'op': op, 'payload_hex': payload.hex()} for op, payload, _ in commands]})
            entry['events'].append({'id': ident, 'kind': kind, 'xy': xy, 'pages': pages,
                                    'raw': data[event_start:r.pos]})
        assert r.pos == start + length, (mapid, r.pos, start + length)
        maps[mapid] = entry
    assert r.pos == len(data)
    return version, maps


def active_page(event, flags):
    # MapEventData::checkPage1fc55b8 keeps the last active page.
    matches = [p for p in event['pages'] if all(flags.get(flag, 0) == value for flag, value in p['conditions'])]
    return matches[-1] if matches else None


class QuestChainRepairs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.content = json.loads(CONTENT.read_text(encoding='utf8'))
        cls.manifest = {r['table']: r for r in client_manifest(ROOT / 'repository snapshots/FFBE-Global-v9.0.0-original.apk').values()}

    def interactions(self, location, flags):
        out = []
        for pack, binding in zip(self.content['packs'], self.content['tables']['F_MAP_EXT_RESOURCE_MST']['rows']):
            if (binding['Lxj5u3WB'], binding['6uIYE15X']) != location:
                continue
            if not flags.get(int(binding['a3u6d1re']), 0) or flags.get(int(binding['ECcDwp14']), 0):
                continue
            for events in pack['maps'].values():
                for event in events:
                    p = active_page(event, flags)
                    if event['kind'] == 0 and p:
                        out.append((event, p))
        return out

    def operation(self, location, flags, op):
        return [(e['id'], struct.unpack('>ii', bytes.fromhex(c['payload_hex'])))
                for e, p in self.interactions(location, flags) for c in p['commands'] if c['op'] == op]

    def test_native_pages_only_offer_the_five_steps_in_their_real_locations_and_phases(self):
        town, shrine, factory, worker = ('2', '3101'), ('1', '1320906'), ('2', '12104'), ('2', '12103')
        flags = {}
        self.assertEqual(self.interactions(town, flags), [])
        flags.update({10077600: 1, 10063003: 1, 10063008: 1})
        self.assertEqual(self.operation(town, flags, 74), [(31000, (1014006, 101400601))])
        self.assertEqual(self.operation(shrine, flags, 75), [])
        self.assertEqual(self.operation(town, flags, 75), [])
        flags[sid('ring_accept')] = 1
        self.assertEqual(self.operation(shrine, flags, 75), [(31020, (1014006, 101400601))])
        self.assertEqual(self.operation(('1', '1320905'), flags, 75), [])
        flags[sid('ring_step1')] = flags[sid('ring_found')] = 1
        self.assertEqual(self.operation(shrine, flags, 75), [])
        self.assertEqual(self.operation(town, flags, 75), [(31010, (1014006, 101400602))])
        flags[sid('ring_done')] = 1
        self.assertEqual(self.interactions(town, flags), [])
        self.assertEqual(self.interactions(factory, flags), [])
        flags[10190400] = 1
        self.assertEqual(self.operation(factory, flags, 74), [(31030, (1029003, 102900301))])
        self.assertEqual(self.operation(worker, flags, 75), [])
        flags[sid('filter_accept')] = 1
        self.assertEqual(self.operation(worker, flags, 75), [(31040, (1029003, 102900301))])
        self.assertEqual(self.operation(factory, flags, 75), [])
        flags[sid('filter_step1')] = flags[sid('worker_met')] = 1
        self.assertEqual(self.operation(worker, flags, 75), [(31040, (1029003, 102900302))])
        flags[sid('filter_ready')] = 1
        self.assertEqual(self.operation(worker, flags, 75), [])
        self.assertEqual(self.operation(factory, flags, 75), [(31030, (1029003, 102900303))])
        flags[sid('filter_done')] = 1
        self.assertEqual(self.interactions(factory, flags), [])
        self.assertEqual(self.interactions(worker, flags), [])

    def overlay(self, table):
        token = self.manifest[table]['token']
        path, = [ROOT / 'data/overlay' / f['path'] for f in self.content['native_overlay']['files']
                 if f['path'].endswith('_' + token + '.dat')]
        return path

    def decoded_rows(self, table):
        return [json.loads(line) for line in (ROOT / 'data/mst_decoded' / (table+'.ndjson'))
                .read_bytes().splitlines() if line.strip()]

    def test_native_plaintext_and_paired_indexes(self):
        for table, added in self.content['tables'].items():
            with self.subTest(table=table):
                path = self.overlay(table)
                raw = path.read_bytes()
                rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
                for row in added['rows']:
                    self.assertEqual(rows.count(row), 1, (table, row))
                if table in ('F_QUEST_SUB_MST', 'F_RESOURCE_MAP_MST'):
                    index = path.with_name(self.manifest[table]['token'] + '.i')
                    self.assertTrue(index.read_bytes() == build_index_plain(
                        table, raw, int(path.name[3:].split('_')[0])), index)
                if added['key']:
                    key = added['key']
                    expected = self.decoded_rows(table) + added['rows']
                    by_id = {r[key]: r for r in rows}
                    self.assertEqual(len(by_id), len(rows))
                    self.assertEqual(set(by_id), {r[key] for r in expected})
                    for row in expected:
                        self.assertEqual(*({k:v for k,v in entry.items() if k not in ('provenance','source')}
                                           for entry in (by_id[row[key]], row)))

    def test_append_map_routes_preserve_originals(self):
        from collections import Counter
        table = 'F_MAP_EXT_RESOURCE_MST'
        def routes(rows):
            return Counter(tuple(sorted((k,v) for k,v in r.items() if k not in
                ('source','provenance','exvius_map_phases','exvius_map_phase_start'))) for r in rows)
        # op_mission_data.cpp loads phase groups directly from NDJSON. They
        # are not flat append routes in the client's Ver116 master.
        decoded = self.decoded_rows(table)
        phase_only = {'7331006','4030470','4020512','1940115'}
        phases = {r['6uIYE15X']:r for r in decoded if r['6uIYE15X'] in phase_only}
        revenge = [['211101','397331002'],['211102','397331001']]
        self.assertEqual({k:v['exvius_map_phases'] for k,v in phases.items()}, {
            '7331006':revenge, '4030470':revenge,
            '4020512':[['232109','394020508'],['211101','394020509']],
            '1940115':[['541401','654141108'],['541402','654140109']]})
        resources = {r['Nnb20keZ']:r['dX0SkK3j'] for r in self.decoded_rows('F_RESOURCE_MAP_MST')}
        for row in phases.values():
            self.assertEqual((row['Lxj5u3WB'],row['exvius_map_phase_start']), ('1','0'))
            for pair in row['exvius_map_phases']:
                self.assertEqual([resources[k] for k in pair], ['200','300'])
                self.assertTrue(set(pair) <= set(row['Y4PER0gB'].split(',')))
        expected = routes(r for r in decoded if r['6uIYE15X'] not in phase_only)
        expected += routes(self.content['tables'][table]['rows'])
        actual = routes(json.loads(l) for l in self.overlay(table).read_bytes().splitlines() if l.strip())
        for diff in (expected-actual, actual-expected):
            self.assertFalse(bool(diff), [dict(r)['6uIYE15X'] for r in diff])

    def test_water_shrine_ground_pickup(self):
        sd = 'common_lang/sd/event'
        example = member(ROOT / 'data/client/files' / sd / 'sub12/Ver29_112010611.cpk',
                         '112010611_event.bin')
        stock = next(e for e in parse_map(example, False)[1][55]['events'] if e['id'] == 200002)
        raw = member(ROOT / 'data/overlay' / sd / 'sub32/Ver1_132010916.cpk', '132010916_event.bin')
        self.assertEqual(struct.unpack_from('>3i', raw, 8), (0, -1, -1))
        pickup, = parse_map(raw, False, restored=True)[1][1]['events']
        self.assertEqual((pickup['kind'], pickup['xy']), (0, [1276, 1392]))
        # The v1014 header has a short event ID and the image omits the v1034 byte.
        self.assertEqual(pickup['raw'][26:40], stock['raw'][28:42])
        self.assertEqual(pickup['raw'][40:44], stock['raw'][43:47])
        self.assertIsNone(active_page(pickup, {}))
        flags = {sid('ring_accept'): 1}
        self.assertIsNotNone(active_page(pickup, flags))
        for done in ('ring_step1', 'ring_done'):
            self.assertIsNone(active_page(pickup, {**flags, sid(done): 1}))

    def test_each_native_pack_roundtrips_without_any_encounter_plane(self):
        for pack in self.content['packs']:
            relative = 'common_lang/sd/' + pack['folder'] + '/Ver1_' + pack['stem'] + '.cpk'
            path = ROOT / 'data/overlay' / relative
            raw = member(path, pack['stem'] + '_event.bin')
            self.assertEqual(raw, encode_events(pack['maps'], pack.get('start_position', (0, 0, 0))))
            version, maps = parse_map(raw, False, restored=True)
            self.assertEqual(version, 1014)
            self.assertEqual(set(maps), set(map(int, pack['maps'])))
            for mapid, row in maps.items():
                self.assertIsNone(row['plane'])
                planned = pack['maps'][str(mapid)]
                self.assertEqual([e['id'] for e in row['events']], [e['id'] for e in planned])
                for actual, expected in zip(row['events'], planned):
                    self.assertEqual(len(actual['pages']), len(expected['pages']))
                    for a, e in zip(actual['pages'], expected['pages']):
                        self.assertEqual(a['conditions'], e['conditions'])
                        self.assertEqual(a['commands'], e['commands'])
            for text in pack['dialogue'].values():
                self.assertNotIn('\u2014', text)
            for key, text in pack['dialogue'].items():
                self.assertIn((str(key) + '^' + text + '^').encode(), member(path, pack['stem'] + '_event_text_sg.txt'))

    def test_append_only_flags_and_original_floor_points_are_preserved(self):
        added = self.content['tables']['F_SWITCH_MST']['rows']
        old = self.decoded_rows('F_SWITCH_MST')
        self.assertFalse({r['8vAYn3IX'] for r in old} & {r['8vAYn3IX'] for r in added})
        active = [json.loads(l) for l in self.overlay('F_SWITCH_MST').read_bytes().splitlines() if l.strip()]
        def positions(rows):
            return {r['8vAYn3IX']: (r['5opcUT9t'], int(r['QLfe23bu'])) for r in rows}
        self.assertEqual(positions(active), positions(old + added))
        maps = {}
        for town, filename in [('3101', '131020100.cpk'), ('12103', '550220300.cpk'), ('12104', '550220400.cpk')]:
            raw = member(ROOT / 'Japan content/Shared sources/jp_andapp' / filename, 'map.bin')
            maps[town] = parse_map(raw, True)[1]
        for step in self.content['tables']['F_QUEST_SUB_MST']['rows']:
            if not step['71BDvsNw']:
                continue
            typ, town, mapid, x, y = step['71BDvsNw'].split(':')
            row = maps[town][int(mapid)]
            self.assertEqual(row['collision'][int(y) * row['width'] + int(x)], 0)
        for pack in self.content['packs']:
            if pack['resource_id'] == 331209201:
                continue
            town = {331201206: '3101', 602203203: '12104', 602202203: '12103'}[pack['resource_id']]
            for mid, events in pack['maps'].items():
                old_ids = {e['id'] for e in maps[town][int(mid)]['events']}
                self.assertFalse(old_ids & {e['id'] for e in events})
        # Native updateEvent1fac6a8 updates base then appended entries; each
        # ready appended interaction replaces activeEvent at1fac6e4. Old NPC
        # dialogue survives outside the appended page's own conditions.
        manager = self.content['packs'][2]['maps']['10'][0]
        self.assertIsNone(active_page(manager, {}))
        self.assertIsNotNone(active_page(manager, {10190400: 1}))

    def test_overlay_whitelist_and_native_quest_title_include_all_thirteen_artifacts(self):
        files = self.content['native_overlay']['files']
        self.assertEqual(len(files), 13)
        for file in files:
            path = ROOT / 'data/overlay' / file['path']
            self.assertTrue(path.resolve().is_relative_to((ROOT / 'data/overlay').resolve()))
            self.assertTrue(path.is_file(), path)
            if path.suffix == '.cpk':
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), file['sha256'])
        self.assertEqual(self.content['tables'], build()['tables'])
        titles = self.overlay('F_TEXT_QUEST').read_bytes().splitlines()
        self.assertEqual([r for r in titles if r.startswith(b'MST_QUEST_NAME_1014006^')],
                         [b'MST_QUEST_NAME_1014006^Inherited Memories^Inherited Memories'])


if __name__ == '__main__':
    unittest.main()
