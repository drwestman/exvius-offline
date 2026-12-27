"""BDD for prepared replay home images, campaign policy and native carousel views."""
from concurrent.futures import ThreadPoolExecutor
import contextlib
import copy
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tracemalloc
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image

import test_ios_banner_fitting as banner_harness
import test_ios_preparation as native
import test_ios_server as engine_harness
import test_ios_sound_delivery as sound_harness
import test_ios_summons as calendar
import test_ios_events as events
import test_ios_vortex_art as art_harness
from test_ios_vortex_art import png
from ios_server import banner_delivery, banner_snapshots, home_banners as homes, preparation, sound_snapshots
from ios_server.config import Configuration
from ios_server.runtime import InstanceLock
from ios_server.verified_blob import CHUNK, open_contained_blob
import revival_marquee as policy

NOW = calendar.NOW


class Images:
    manifest = {'generation': 8}
    def __init__(self, areas=None):
        self.areas = areas if areas is not None else {str(i): f'event{i}.png' for i in range(100, 110)}
    def image(self, area):
        name = self.areas.get(area)
        return {'source': name, 'url': homes.image_url(area, 'a' * 64)} if name else None


class HomePolicy(unittest.TestCase):
    def data(self):
        data = calendar.campaign(); policy.initialize(data); return data

    def selected(self, data, rows, now=NOW):
        summons = calendar.summons.plan(data, now, banners=(), families=set())
        return events.events.plan(data, now, rows=rows, summons=summons, art={}), summons

    def test_given_defaults_when_initialized_then_persist_once_and_ignore_later_environment_changes(self):
        data = self.data(); before = copy.deepcopy(data)
        self.assertEqual(policy.settings(data), {'enabled': True, 'limit': 6, 'tap': True})
        with patch.dict(os.environ, {'EXVIUS_REPLAY_MARQUEE': '0', 'EXVIUS_REPLAY_MARQUEE_MAX': '1'}):
            self.assertFalse(policy.initialize(data))
        self.assertEqual(data, before)

    def test_given_invalid_defaults_or_saved_policy_when_read_then_fail_without_repair(self):
        for value in ('0', '53', 'bad'):
            data = calendar.campaign(); before = copy.deepcopy(data)
            with patch.dict(os.environ, {'EXVIUS_REPLAY_MARQUEE_MAX': value}), self.assertRaises(ValueError): policy.initialize(data)
            self.assertEqual(data, before)
        for value in (None, {}, {'version': 2, 'settings': {'enabled': True, 'limit': 6, 'tap': True}}):
            data = self.data(); data[policy.STATE_KEY] = value; before = copy.deepcopy(data)
            with self.assertRaises(ValueError): policy.initialize(data)
            self.assertEqual(data, before)

    def test_given_active_events_when_selected_then_newest_first_deduplicate_filenames_and_apply_limit(self):
        data = self.data(); data[policy.STATE_KEY]['settings']['limit'] = 2
        art = Images({'100': 'shared.png', '101': 'shared.png', '102': 'new.png'})
        rows = [events.event(100, '2016-12-16'), events.event(101, '2016-12-17'),
                events.event(102, '2016-12-18'), events.event(103, '2016-12-19'),
                events.event(104, '2016-12-20', group='permanent')]
        selected = policy.entries(data, art, now=NOW, events=rows, summons=SimpleNamespace(anchored=True, finished=False))
        self.assertEqual([r['event']['area'] for r in selected], ['102', '101'])

    def test_given_replay_rollover_when_selected_then_follow_active_event_policy_without_mutation(self):
        data = self.data(); rows = [events.event(100, '2016-10-26'), events.event(101, '2017-11-15')]
        before = copy.deepcopy(data); rng = random.getstate()
        for moment, expected in ((NOW, ['100']), (NOW + timedelta(weeks=1), ['101'])):
            selected, summons = self.selected(data, rows, moment)
            found = policy.entries(data, Images(), now=moment, events=selected.events, summons=summons)
            self.assertEqual([r['event']['area'] for r in found], expected)
        self.assertEqual(data, before); self.assertEqual(random.getstate(), rng)

    def test_given_disabled_unanchored_finished_or_unprepared_when_selected_then_use_era_fallback(self):
        data = self.data(); art = Images()
        for selected in (SimpleNamespace(anchored=False, finished=False), SimpleNamespace(anchored=True, finished=True)):
            self.assertIsNone(policy.entries(data, art, now=NOW, summons=selected))
        self.assertIsNone(policy.entries({}, art, now=NOW))
        self.assertIsNone(policy.entries(data, None, now=NOW))
        data[policy.STATE_KEY]['settings']['enabled'] = False
        self.assertIsNone(policy.entries(data, art, now=NOW))

    def test_given_active_week_without_art_when_selected_then_return_empty_instead_of_era(self):
        self.assertEqual(policy.entries(self.data(), Images({}), now=NOW, events=[events.event(100)],
                                       summons=SimpleNamespace(anchored=True, finished=False)), [])

    def test_given_many_available_events_when_selected_then_default_to_six(self):
        rows = [events.event(i, '2016-12-16') for i in range(100, 110)]
        result = policy.entries(self.data(), Images(), now=NOW, events=rows, summons=SimpleNamespace(anchored=True, finished=False))
        self.assertEqual(len(result), 6)

    def test_given_eligible_and_native_modes_when_tapped_then_link_only_valid_stage_coordinates(self):
        row = events.event(100, '2016-12-16')
        self.assertEqual(policy.event_link(row), '6:2,0,100,10001,1000101')
        for change in ({'native_mode': 'clash'}, {'first_mission': '0'}, {'first_dungeon': 'invalid'}, {'area': '-1'}):
            self.assertIsNone(policy.event_link({**row, **change}))
        data = self.data(); data[policy.STATE_KEY]['settings']['tap'] = False
        found = policy.rows(data, Images(), now=NOW, events=[row], summons=SimpleNamespace(anchored=True, finished=False))
        self.assertEqual(found[0]['uP4695k3'], '10:601')

    def test_given_native_rows_when_built_then_keep_cache_ids_versions_utc_window_and_exact_url(self):
        row = events.event(100, '2016-12-16'); data = self.data()
        for now in (datetime(2027, 3, 8, 3, tzinfo=timezone.utc), datetime(2027, 11, 1, 2, tzinfo=timezone.utc)):
            found = policy.rows(data, Images(), now=now, events=[row], summons=SimpleNamespace(anchored=True, finished=False))[0]
            self.assertEqual(found['nZfbucEw'], '7000100'); self.assertEqual(found['JZryxaYY'], '8')
            self.assertTrue(found['TsZhcqbT'].endswith('/HomeBanner_7000100.png'))
            self.assertEqual(found['twb8TQPx'], (now - timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S'))
            self.assertEqual(found['ZkGp8XbQ'], (now + timedelta(days=21)).strftime('%Y-%m-%d %H:%M:%S'))
            self.assertEqual(found['uP4695k3'], '6:2,0,100,10001,1000101')


class HomeSnapshots(unittest.TestCase):
    setUp = native.NativePreparation.setUp
    child = engine_harness.IosServerBehavior.child

    def artwork(self, managed=False, *, docs_dir=None):
        self.docs = docs_dir if docs_dir is not None else self.root / 'documents'
        self.docs.mkdir(exist_ok=True)
        self.documents = {'event_art.json': {'events': {'100': {'filename': 'one.png'}, '101': {'filename': 'one.png'},
                                                       '102': {'filename': 'two.png'}}},
                          'event_history.json': {'version': 1, 'added': [{'area': '103', 'filename': 'missing.png'}]}}
        for name, document in self.documents.items(): (self.docs / name).write_text(json.dumps(document))
        self.enterContext(patch.object(homes, 'HERE', self.docs))
        static = self.config.data / 'static' if managed else self.config.data
        static.mkdir(parents=True, exist_ok=True)
        self.native = self.config.data / 'native' if managed else static / 'client/files'
        self.area = self.native / 'en/sd/area'; self.area.mkdir(parents=True, exist_ok=True)
        (self.area / 'one.png').write_bytes(png(1)); (self.area / 'two.png').write_bytes(png(2))

    def tree(self):
        return {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    def test_given_both_layouts_when_prepared_then_keep_source_pixels_and_report_missing_art_without_saves(self):
        for managed in (False, True):
            self.config = Configuration(self.root / ('private-' + str(managed)), self.root / ('data-' + str(managed)))
            self.artwork(managed); before = {p: p.read_bytes() for p in self.config.data.rglob('*') if p.is_file()}
            result = homes.prepare(self.config); pack = homes.load(self.config)
            self.assertEqual((result['areas'], result['images'], result['missing']), (4, 2, ['missing.png']))
            for area in ('100', '101', '102'):
                image = pack.image(area)
                self.assertEqual(pack.lookup(image['url']), (self.area / image['source']).read_bytes())
            self.assertEqual(before, {p: p.read_bytes() for p in self.config.data.rglob('*') if p.is_file()})
            self.assertFalse(self.config.state_file.exists())

    def test_given_repeated_inputs_when_prepared_then_reuse_generation_and_files(self):
        self.artwork(); homes.prepare(self.config); before = self.tree()
        self.assertFalse(homes.prepare(self.config)['prepared_now']); self.assertEqual(self.tree(), before)

    def test_given_missing_snapshot_when_verified_then_report_without_creating_directories(self):
        before = self.tree(); self.assertFalse(homes.verify(self.config)['ok'])
        self.assertEqual(self.tree(), before); self.assertFalse(self.config.root.exists())

    def test_given_current_snapshot_when_verified_then_no_writes_processes_or_engine_imports(self):
        self.artwork(); homes.prepare(self.config); before = self.tree(); modules = set(sys.modules)
        with patch.object(Path, 'mkdir', side_effect=AssertionError('query wrote')), patch('subprocess.run', side_effect=AssertionError('query spawned')):
            self.assertTrue(homes.verify(self.config)['ok'])
        self.assertEqual(self.tree(), before)
        self.assertFalse({'capture_server', 'player_state', 'ffbe_state', 'data_paths'} & (set(sys.modules) - modules))

    def test_given_changed_image_or_metadata_when_verified_then_report_stale_and_publish_new_identity(self):
        self.artwork(); homes.prepare(self.config); old = homes.load(self.config)
        (self.area / 'one.png').write_bytes(png(3)); before = self.tree()
        self.assertFalse(homes.verify(self.config)['ok']); self.assertEqual(self.tree(), before)
        self.assertEqual(homes.prepare(self.config)['generation'], 2); new = homes.load(self.config)
        self.assertNotEqual(old.image('100')['url'], new.image('100')['url']); self.assertTrue(old.directory.is_dir())
        self.documents['event_art.json']['events']['105'] = {'filename': 'one.png'}
        (self.docs / 'event_art.json').write_text(json.dumps(self.documents['event_art.json']))
        self.assertFalse(homes.verify(self.config)['ok'])

    def test_given_newly_available_gap_when_refreshed_then_include_it_and_clear_report(self):
        self.artwork(); homes.prepare(self.config); (self.area / 'missing.png').write_bytes(png(4))
        result = homes.prepare(self.config)
        self.assertEqual((result['generation'], result['images'], result['missing']), (2, 3, []))

    def test_given_all_source_images_missing_when_prepared_then_report_gaps_without_inventing_art(self):
        self.artwork(); (self.area / 'one.png').unlink(); (self.area / 'two.png').unlink()
        result = homes.prepare(self.config)
        self.assertEqual((result['images'], result['files']), (0, 0))
        self.assertEqual(result['missing'], ['missing.png', 'one.png', 'two.png'])
        self.assertTrue(homes.verify(self.config)['ok'])

    def test_given_overlay_when_prepared_then_prefer_its_exact_bytes(self):
        self.artwork(); overlay = self.config.data / 'overlay/en/sd/area'; overlay.mkdir(parents=True)
        (overlay / 'one.png').write_bytes(png(9)); homes.prepare(self.config); pack = homes.load(self.config)
        self.assertEqual(pack.lookup(pack.image('100')['url']), png(9))

    def test_given_bad_png_or_escaping_source_when_prepared_then_preserve_active_pointer(self):
        self.artwork(); homes.prepare(self.config); pointer = self.config.root / homes.POINTER; original = pointer.read_bytes()
        path = self.area / 'one.png'; path.write_bytes(b'corrupt')
        with self.assertRaises(ValueError): homes.prepare(self.config)
        path.unlink(); outside = self.root / 'outside.png'; outside.write_bytes(png()); path.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, 'escapes'): homes.prepare(self.config)
        self.assertEqual(pointer.read_bytes(), original)

    def test_given_bad_metadata_when_prepared_then_fail_visibly_without_publication(self):
        self.artwork()
        for document in ({}, {'events': {'0': {'filename': 'one.png'}}}, {'events': {'1': {'filename': '../one.png'}}}):
            (self.docs / 'event_art.json').write_text(json.dumps(document))
            with self.assertRaises(ValueError): homes.prepare(self.config)
            self.assertFalse((self.config.root / homes.POINTER).exists())

    def test_given_busy_runtime_when_prepared_then_refuse(self):
        self.artwork()
        with InstanceLock(self.config.root), self.assertRaises(RuntimeError): homes.prepare(self.config)

    def test_given_failed_publication_when_retried_then_keep_old_pointer_and_reuse_complete_generation(self):
        self.artwork(); homes.prepare(self.config); pointer = self.config.root / homes.POINTER; before = pointer.read_bytes()
        (self.area / 'one.png').write_bytes(png(6)); replace = os.replace
        def fail(source, target):
            if Path(target) == pointer: raise OSError('publication failed')
            return replace(source, target)
        with patch('ios_server.preparation.os.replace', side_effect=fail), self.assertRaises(OSError): homes.prepare(self.config)
        self.assertEqual(pointer.read_bytes(), before); self.assertEqual(homes.load(self.config).manifest['generation'], 1)
        self.assertEqual(homes.prepare(self.config)['generation'], 2)
        self.assertFalse(list(pointer.parent.glob('.building-*')))

    def test_given_corrupt_or_escaping_published_file_when_verified_then_fail_without_repair(self):
        self.artwork(); homes.prepare(self.config); pack = homes.load(self.config); image = pack.image('100')
        path = pack.directory / image['path']; path.write_bytes(b'corrupt')
        self.assertFalse(homes.verify(self.config)['ok']); self.assertEqual(path.read_bytes(), b'corrupt')
        path.unlink(); outside = self.config.root / 'outside.png'; outside.write_bytes(png()); path.symlink_to(outside)
        with self.assertRaises(ValueError): homes.load(self.config)

    def test_given_bound_home_and_summon_images_when_requested_then_keep_png_get_head_and_projection_contracts(self):
        self.artwork(); homes.prepare(self.config); pack = homes.load(self.config)
        summons = SimpleNamespace(project=lambda spec: {**spec, 'summons': True}, lookup=lambda path: b'summon')
        bound = homes.bind(summons, pack)
        self.assertEqual(bound.project({}), {'summons': True}); self.assertIs(homes.bind(summons, None), summons)
        image = pack.image('100')
        for method in ('GET', 'HEAD'):
            for prefix in ('banner/en', 'en', 'banner/common_lang', 'common_lang'):
                path = image['url'].replace('banner/en', prefix, 1)
                response = SimpleNamespace(command=method, wfile=io.BytesIO(), headers={})
                response.send_response = lambda status: setattr(response, 'status', status)
                response.send_header = lambda key, value: response.headers.update({key: value})
                response.end_headers = lambda: None
                self.assertTrue(banner_delivery.serve(response, bound, path)); self.assertEqual(response.status, 200)
                self.assertEqual(response.wfile.getvalue(), png(1) if method == 'GET' else b'')
                self.assertEqual(response.headers['Content-Length'], str(len(png(1))))
                self.assertEqual(response.headers['Content-Type'], 'image/png')
                self.assertIn('immutable', response.headers['Cache-Control'])
        self.assertEqual(homes.bind(None, pack).project({'keep': 1}), {'keep': 1})
        for path in (image['url'].replace('a', 'z'), homes.image_url('999', '0' * 64),
                     image['url'].replace('7000100', '9' * 5000), image['url'].replace('7000100', '7000103')):
            self.assertIsNone(pack.lookup(path))

    def test_given_cli_from_base_python_when_run_then_dispatch_isolated_runtime_and_emit_one_json_result(self):
        self.artwork()
        # Inject only the fixture metadata location; launcher still must re-exec the dedicated interpreter.
        script = '''
import io,json,sys
from pathlib import Path
from contextlib import redirect_stdout
sys.path[:0]=sys.argv[1:3]
from ios_server import home_banners
from ios_server.cli import main
home_banners.HERE=Path(sys.argv[5])
for command in ('prepare-home-banners','verify-home-banners'):
    out=io.StringIO()
    with redirect_stdout(out):code=main([command,'--root',sys.argv[3],'--data',sys.argv[4]])
    assert code==0 and json.loads(out.getvalue())['images']==2,out.getvalue()
assert not {'capture_server','player_state','data_paths'}&set(sys.modules)
'''
        done = self.child(script, str(self.config.root), str(self.config.data), str(self.docs))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        command = [str(Path(sys.base_prefix) / 'bin/python3.12'), '-B', str(native.SOURCE / 'exvius/macos_ios_server.py'),
                   'verify-home-banners', '--root', str(self.root / 'empty'), '--data', str(self.config.data)]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn('No home artwork', json.loads(result.stdout)['error'])

    @staticmethod
    def _handler(method='GET', wfile=None):
        response = SimpleNamespace(command=method, wfile=io.BytesIO() if wfile is None else wfile, headers={})
        response.send_response = lambda status: setattr(response, 'status', status)
        response.send_header = lambda key, value: response.headers.update({key: value})
        response.end_headers = lambda: None
        return response

    @staticmethod
    def _rgba_png(size, seed):
        image = Image.new('RGBA', size)
        image.putdata([((i * 31 + seed) % 256, (i * 73 + seed * 3) % 256, (i * 113 + seed * 7) % 256, 255)
                       for i in range(size[0] * size[1])])
        buf = io.BytesIO()
        image.save(buf, 'PNG', compress_level=0)
        return buf.getvalue()

    def test_given_prepared_or_loaded_snapshot_when_bound_then_retain_only_image_artifact_metadata(self):
        self.artwork()
        # Add a third filename with identical PNG bytes to test deduplication across distinct source names.
        (self.area / 'z_alias.png').write_bytes(png(1))
        self.documents['event_art.json']['events']['104'] = {'filename': 'z_alias.png'}
        (self.docs / 'event_art.json').write_text(json.dumps(self.documents['event_art.json']))

        report = homes.prepare(self.config)
        pack = homes.load(self.config)
        checked = homes.current(self.config)
        self.assertEqual((report['areas'], report['images'], report['files']), (5, 3, 2))
        for snapshot in (pack, checked):
            self.assertEqual(len(snapshot.files), 2)
            self.assertTrue(all(isinstance(item, homes.ImageArtifact) for item in snapshot.files.values()))
            self.assertFalse(any(isinstance(item, bytes) for item in snapshot.files.values()))

        collected = homes.collect(self.config)
        inspected = homes.inspect(self.config)
        self.assertIsInstance(inspected, homes.SourceInventory)
        self.assertEqual((inspected.sources, inspected.fingerprint), (collected.sources, collected.fingerprint))
        self.assertFalse(hasattr(inspected, 'images'))

        # Conflicting metadata for a deduplicated content path must fail snapshot validation.
        pointer = self.config.root / homes.POINTER
        manifest_path = pack.directory / 'manifest.json'
        doc = json.loads(manifest_path.read_bytes())
        doc['sources']['images']['z_alias.png']['width'] += 1
        doc['images']['z_alias.png']['width'] += 1
        doc['fingerprint'] = homes.digest(homes.encoded(doc['sources']))
        new_dir = pack.directory.with_name(f"{doc['generation']:08d}-{doc['fingerprint']}")
        pack.directory.rename(new_dir)
        raw_manifest = homes.encoded(doc)
        (new_dir / 'manifest.json').write_bytes(raw_manifest)
        pointer.write_bytes(homes.encoded({'version': 1, 'directory': new_dir.name,
                                           'manifest_sha256': homes.digest(raw_manifest)}))
        with self.assertRaisesRegex(ValueError, 'identity mismatch'):
            homes.load(self.config)

        # Malformed metadata documents raise identical error types across collect() and inspect().
        for payload in ('{bad json', json.dumps({}), json.dumps({'events': {'0': {'filename': 'one.png'}}}),
                        json.dumps({'events': {'1': {'filename': '../bad.png'}}})):
            (self.docs / 'event_art.json').write_text(payload)
            with self.subTest(payload=payload):
                with self.assertRaises(Exception) as collect_exc:
                    homes.collect(self.config)
                with self.assertRaises(type(collect_exc.exception)):
                    homes.inspect(self.config)

    def test_given_many_large_home_images_when_verified_and_streamed_then_allocations_stay_bounded(self):
        self.artwork()
        events = {}
        total_bytes = 0
        for index in range(4):
            name = f'large_{index}.png'
            raw = self._rgba_png((420, 320), index + 1)
            self.assertGreater(len(raw), CHUNK)
            (self.area / name).write_bytes(raw)
            events[str(200 + index)] = {'filename': name}
            total_bytes += len(raw)
        (self.docs / 'event_art.json').write_text(json.dumps({'events': events}))
        (self.docs / 'event_history.json').write_text(json.dumps({'version': 1, 'added': []}))

        homes.prepare(self.config)
        self.assertGreater(total_bytes, 1024 * 1024)

        inspect_calls = 0
        dim_calls = 0
        real_inspect = homes.banner_fit.inspect
        real_inspect_dims = homes.banner_fit.inspect_dimensions
        def counted_inspect(raw):
            nonlocal inspect_calls
            inspect_calls += 1
            return real_inspect(raw)
        def counted_inspect_dims(raw):
            nonlocal dim_calls
            dim_calls += 1
            return real_inspect_dims(raw)

        with patch.object(homes.banner_fit, 'inspect', new=counted_inspect), \
                patch.object(homes.banner_fit, 'inspect_dimensions', new=counted_inspect_dims):
            tracemalloc.start()
            try:
                tracemalloc.reset_peak()
                snapshot = homes.current(self.config)
                retained, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
        # current() validates unchanged source PNGs via non-decoding inspect_dimensions()
        # and skips the redundant output Pillow decode.
        self.assertEqual(inspect_calls, 0)
        self.assertEqual(dim_calls, 4)
        self.assertLess(retained, total_bytes // 4)
        self.assertLess(peak, total_bytes)
        self.assertTrue(all(isinstance(item, homes.ImageArtifact) for item in snapshot.files.values()))

        inspect_calls = 0
        dim_calls = 0
        with patch.object(homes.banner_fit, 'inspect', new=counted_inspect), \
                patch.object(homes.banner_fit, 'inspect_dimensions', new=counted_inspect_dims):
            standalone = homes.load(self.config)
        self.assertEqual(inspect_calls, 4)
        self.assertEqual(dim_calls, 0)
        self.assertEqual(standalone.files, snapshot.files)

        writes = []
        class ChunkSpySink:
            def __init__(self):
                self.digest = hashlib.sha256()
                self.size = 0
            def write(self, block):
                writes.append(len(block))
                self.size += len(block)
                self.digest.update(block)
                return len(block)

        image = snapshot.image('200')
        sink = ChunkSpySink()
        handler = self._handler('GET', wfile=sink)
        bound = homes.bind(None, snapshot)
        tracemalloc.start()
        try:
            tracemalloc.reset_peak()
            self.assertTrue(banner_delivery.serve(handler, bound, image['url']))
            _, serve_peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual((handler.status, sink.size, sink.digest.hexdigest()),
                         (200, image['size'], image['sha256']))
        self.assertGreater(len(writes), 1)
        self.assertTrue(all(size <= CHUNK for size in writes))
        self.assertLess(serve_peak, total_bytes)

    def test_given_same_size_source_edit_when_verified_then_inspect_detects_staleness_without_writes(self):
        self.artwork()
        png_a = self._rgba_png((32, 32), 1)
        png_b = self._rgba_png((32, 32), 2)
        self.assertEqual(len(png_a), len(png_b))
        (self.area / 'one.png').write_bytes(png_a)
        homes.prepare(self.config)
        old = homes.load(self.config)
        before_snapshot = {str(p.relative_to(self.config.root)): p.read_bytes()
                           for p in self.config.root.rglob('*') if p.is_file()}

        (self.area / 'one.png').write_bytes(png_b)
        inspected = homes.inspect(self.config)
        self.assertEqual(inspected.sources['images']['one.png']['sha256'], homes.digest(png_b))
        report = homes.verify(self.config)
        self.assertFalse(report['ok'])
        self.assertIn('stale', report['error'])
        self.assertEqual({str(p.relative_to(self.config.root)): p.read_bytes()
                          for p in self.config.root.rglob('*') if p.is_file()}, before_snapshot)

        refreshed = homes.prepare(self.config)
        self.assertEqual(refreshed['generation'], 2)
        with old.open_verified(old.image('100')['url']) as opened:
            self.assertEqual(opened.stream.read(opened.size), png_a)

    def test_given_freshness_edge_cases_when_current_runs_then_route_only_exact_matches_without_decode(self):
        class RecordingInspector:
            def __init__(self):
                self.full = []
                self.dims = []
            def reset(self):
                self.full.clear()
                self.dims.clear()
            def inspect(self, raw):
                self.full.append(homes.digest(raw))
                return homes.banner_fit.inspect(raw)
            def inspect_dimensions(self, raw):
                self.dims.append(homes.digest(raw))
                return homes.banner_fit.inspect_dimensions(raw)

        self.artwork()
        png_a = self._rgba_png((32, 32), 1)
        png_b = self._rgba_png((32, 32), 2)
        self.assertEqual(len(png_a), len(png_b))
        (self.area / 'one.png').write_bytes(png_a)
        homes.prepare(self.config)
        spy = RecordingInspector()
        before = self.tree()

        # Unchanged snapshot: every source is hashed, dimensions checked, zero pixel decodes.
        snap = homes.current(self.config, inspector=spy)
        full_inv = homes.inspect(self.config)
        self.assertEqual(snap.manifest['sources'], full_inv.sources)
        self.assertEqual(snap.manifest['fingerprint'], full_inv.fingerprint)
        self.assertEqual(spy.full, [])
        self.assertEqual(sorted(spy.dims), sorted(r['sha256'] for r in full_inv.sources['images'].values()))
        self.assertEqual(self.tree(), before)

        # Standalone inspect() always uses full validation, never inspect_dimensions().
        spy.reset()
        homes.inspect(self.config, inspector=spy)
        self.assertEqual(spy.dims, [])
        self.assertEqual(len(spy.full), 2)

        # Same-size edit with restored mtime routes changed file to full inspect and fails stale.
        one_path = self.area / 'one.png'
        one_stat = one_path.stat()
        one_path.write_bytes(png_b)
        os.utime(one_path, ns=(one_stat.st_atime_ns, one_stat.st_mtime_ns))
        spy.reset()
        with self.assertRaisesRegex(ValueError, 'stale'):
            homes.current(self.config, inspector=spy)
        self.assertEqual(spy.full, [homes.digest(png_b)])
        self.assertEqual(spy.dims, [homes.digest(png(2))])
        self.assertEqual(homes.verify(self.config)['ok'], False)

        # Malformed changed PNG fails via full inspect without writes.
        one_path.write_bytes(b'not-a-png')
        spy.reset()
        with self.assertRaisesRegex(ValueError, 'Invalid summon PNG'):
            homes.current(self.config, inspector=spy)
        self.assertEqual(spy.full, [homes.digest(b'not-a-png')])
        one_path.write_bytes(png_a)

        # Changed overlay selection (even with identical bytes) changes selected path -> full inspect + stale.
        overlay = self.config.data / 'overlay/en/sd/area'
        overlay.mkdir(parents=True)
        (overlay / 'one.png').write_bytes(png_a)
        spy.reset()
        with self.assertRaisesRegex(ValueError, 'stale'):
            homes.current(self.config, inspector=spy)
        self.assertEqual(spy.full, [homes.digest(png_a)])
        self.assertEqual(spy.dims, [homes.digest(png(2))])
        (overlay / 'one.png').unlink()

        # Newly available previously missing image uses full inspect and fails stale.
        (self.area / 'missing.png').write_bytes(png(4))
        spy.reset()
        with self.assertRaisesRegex(ValueError, 'stale'):
            homes.current(self.config, inspector=spy)
        self.assertEqual(spy.full, [homes.digest(png(4))])
        (self.area / 'missing.png').unlink()

        # Missing previously present image fails stale.
        two_path = self.area / 'two.png'
        two_raw = two_path.read_bytes()
        two_path.unlink()
        spy.reset()
        with self.assertRaisesRegex(ValueError, 'stale'):
            homes.current(self.config, inspector=spy)
        self.assertEqual(spy.full, [])
        self.assertEqual(spy.dims, [homes.digest(png_a)])

        # Escaping source symlink fails visibly before binding.
        outside = self.root / 'escaped_source.png'
        outside.write_bytes(two_raw)
        two_path.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, 'escapes'):
            homes.current(self.config, inspector=spy)
        two_path.unlink()
        two_path.write_bytes(two_raw)

        # Tampered snapshot dimensions are still caught by inspect_dimensions() -> stale.
        pointer = self.config.root / homes.POINTER
        orig_pointer = pointer.read_bytes()
        orig_doc = json.loads((snap.directory / 'manifest.json').read_bytes())
        bad_doc = copy.deepcopy(orig_doc)
        bad_doc['sources']['images']['one.png']['width'] += 1
        bad_doc['images']['one.png']['width'] += 1
        bad_doc['fingerprint'] = homes.digest(homes.encoded(bad_doc['sources']))
        bad_dir = snap.directory.with_name(f"{bad_doc['generation']:08d}-{bad_doc['fingerprint']}")
        bad_dir.mkdir()
        raw_bad = homes.encoded(bad_doc)
        (bad_dir / 'manifest.json').write_bytes(raw_bad)
        pointer.write_bytes(homes.encoded({'version': 1, 'directory': bad_dir.name,
                                           'manifest_sha256': homes.digest(raw_bad)}))
        spy.reset()
        with self.assertRaisesRegex(ValueError, 'stale'):
            homes.current(self.config, inspector=spy)
        self.assertEqual(spy.full, [])
        self.assertEqual(len(spy.dims), 2)

        # Malformed manifest sources.images (list instead of dict) fails as invalid snapshot.
        list_doc = copy.deepcopy(orig_doc)
        list_doc['sources']['images'] = []
        list_doc['images'] = {}
        list_doc['fingerprint'] = homes.digest(homes.encoded(list_doc['sources']))
        list_dir = snap.directory.with_name(f"{list_doc['generation']:08d}-{list_doc['fingerprint']}")
        list_dir.mkdir()
        raw_list = homes.encoded(list_doc)
        (list_dir / 'manifest.json').write_bytes(raw_list)
        pointer.write_bytes(homes.encoded({'version': 1, 'directory': list_dir.name,
                                           'manifest_sha256': homes.digest(raw_list)}))
        with self.assertRaisesRegex(ValueError, 'Invalid home artwork snapshot'):
            homes.current(self.config, inspector=spy)

        # Mismatched source_root falls back to full inspect before reporting stale.
        root_doc = copy.deepcopy(orig_doc)
        root_doc['generation'] += 1
        root_doc['source_root'] = str(self.root / 'other-data-root')
        root_doc['fingerprint'] = homes.digest(homes.encoded(root_doc['sources']))
        root_dir = snap.directory.with_name(f"{root_doc['generation']:08d}-{root_doc['fingerprint']}")
        root_dir.mkdir()
        raw_root = homes.encoded(root_doc)
        (root_dir / 'manifest.json').write_bytes(raw_root)
        pointer.write_bytes(homes.encoded({'version': 1, 'directory': root_dir.name,
                                           'manifest_sha256': homes.digest(raw_root)}))
        spy.reset()
        with self.assertRaisesRegex(ValueError, 'stale'):
            homes.current(self.config, inspector=spy)
        self.assertEqual(len(spy.full), 2)
        self.assertEqual(spy.dims, [])
        pointer.write_bytes(orig_pointer)

        # Output blob corruption during current() fails without repair.
        image = snap.image('100')
        out_path = snap.directory / image['path']
        out_raw = out_path.read_bytes()
        out_path.write_bytes(b'X' + out_raw[1:])
        with self.assertRaisesRegex(ValueError, 'checksum'):
            homes.current(self.config, inspector=spy)
        self.assertEqual(out_path.read_bytes(), b'X' + out_raw[1:])
        out_path.write_bytes(out_raw)

    def test_given_home_delivery_errors_concurrency_and_write_failures_then_fail_closed_and_close_descriptors(self):
        self.artwork()
        large = self._rgba_png((420, 320), 7)
        (self.area / 'one.png').write_bytes(large)
        homes.prepare(self.config)
        pack = homes.load(self.config)
        bound = homes.bind(None, pack)
        image = pack.image('100')
        url = image['url']

        # Unknown home URLs, bare summon snapshots, and unverified .home doubles fail safely.
        for bad_url in (url.replace('ios-home-' + image['sha256'], 'ios-home-' + 'z' * 64),
                        homes.image_url('999', '0' * 64),
                        url.replace('7000100', '9' * 5000), url.replace('7000100', '7000103')):
            for method in ('GET', 'HEAD'):
                h = self._handler(method)
                self.assertTrue(banner_delivery.serve(h, bound, bad_url))
                self.assertEqual((h.status, h.headers['Content-Type'], h.headers['Content-Length'],
                                  h.headers['Cache-Control'], h.headers['Connection'], h.wfile.getvalue()),
                                 (404, 'image/png', '0', 'no-store', 'close', b''))
                self.assertTrue(h.close_connection)

        bare_summon_like = SimpleNamespace(verified_size=lambda rel: None,
                                           open_verified=lambda rel: contextlib.nullcontext(None))
        self.assertFalse(banner_delivery.serve(self._handler('GET'), bare_summon_like, url))

        unverified_home = homes.Artwork(summons=None,
                                        home=SimpleNamespace(lookup=lambda rel: (_ for _ in ()).throw(AssertionError('unverified'))))
        for method in ('GET', 'HEAD'):
            h = self._handler(method)
            self.assertTrue(banner_delivery.serve(h, unverified_home, url))
            self.assertEqual((h.status, h.headers['Content-Length'], h.wfile.getvalue()), (404, '0', b''))

        for bad_relative in ('', '/etc/passwd', '..', 'images/../secret.png'):
            with self.assertRaisesRegex(ValueError, 'escapes'):
                open_contained_blob(self.config.root, pack.directory, bad_relative).close()
        with open_contained_blob(self.config.root, pack.directory, image['path']) as stream:
            self.assertEqual(stream.read(), large)
        with pack.open_verified(image['url']) as opened:
            self.assertIsNotNone(opened)
            self.assertEqual((opened.size, opened.stream.read()), (len(large), large))
        with pack.open_verified('banner/en/sd/static_banner/marquee/ios-home-' + ('0' * 64) + '/HomeBanner_99999.png') as missing_opened:
            self.assertIsNone(missing_opened)

        # Concurrent GET/HEAD requests succeed independently.
        def check_concurrent(index):
            method = 'GET' if index % 2 == 0 else 'HEAD'
            h = self._handler(method)
            self.assertTrue(banner_delivery.serve(h, bound, url))
            return h.status, h.headers['Content-Length'], h.wfile.getvalue()
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(check_concurrent, range(8)))
        self.assertEqual(results, [(200, str(len(large)), large if i % 2 == 0 else b'') for i in range(8)])

        # Descriptor cleanup holds even if the client disconnects mid-stream.
        opened_streams = []
        real_open_contained = homes.open_contained_blob
        def tracked_open(root, directory, rel):
            stream = real_open_contained(root, directory, rel)
            opened_streams.append(stream)
            return stream
        class BrokenSink:
            def write(self, _block):
                raise BrokenPipeError('client disconnected')
        failing = self._handler('GET', wfile=BrokenSink())
        with patch.object(homes, 'open_contained_blob', side_effect=tracked_open), self.assertRaises(BrokenPipeError):
            banner_delivery.serve(failing, bound, url)
        self.assertEqual(len(opened_streams), 1)
        self.assertTrue(opened_streams[0].closed)

        # Post-startup damage (same-size tamper + restored mtime, missing, FIFO, file symlink, dir symlink) -> 500.
        target = pack.directory / image['path']
        stat_before = target.stat()
        def assert_500():
            for method in ('GET', 'HEAD'):
                h = self._handler(method)
                self.assertTrue(banner_delivery.serve(h, bound, url))
                self.assertEqual((h.status, h.headers['Content-Type'], h.headers['Content-Length'],
                                  h.headers['Cache-Control'], h.headers['Connection'], h.wfile.getvalue()),
                                 (500, 'image/png', '0', 'no-store', 'close', b''))
                self.assertTrue(h.close_connection)

        target.write_bytes(b'X' + large[1:])
        os.utime(target, ns=(stat_before.st_atime_ns, stat_before.st_mtime_ns))
        assert_500()
        target.unlink()
        assert_500()
        os.mkfifo(target)
        assert_500()
        target.unlink()
        outside = self.config.root / 'escaped.png'
        outside.write_bytes(large)
        target.symlink_to(outside)
        assert_500()
        target.unlink()
        target.write_bytes(large)

        moved_dir = self.config.root / 'moved-gen'
        pack.directory.rename(moved_dir)
        pack.directory.symlink_to(moved_dir)
        assert_500()
        with self.assertRaises(ValueError):
            homes.load(self.config)
        pack.directory.unlink()
        moved_dir.rename(pack.directory)

    def test_given_audited_cli_verify_home_banners_when_run_then_no_writes_sockets_locks_or_engine_imports(self):
        self.artwork()
        homes.prepare(self.config)
        script = '''
import io,json,os,sys
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=sys.argv[1:3]
from ios_server import home_banners
from ios_server.cli import main
home_banners.HERE=Path(sys.argv[5])
def guard(event,args):
    if event=='open' and len(args)>2 and isinstance(args[2],int):
        if args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
            raise AssertionError('query write: '+str(args[0]))
    if event.startswith('socket.') or event in ('os.mkdir','os.remove','os.rename','os.rmdir','os.symlink'):
        raise AssertionError('query mutation: '+event)
sys.addaudithook(guard)
out=io.StringIO()
with patch.object(home_banners,'collect',side_effect=AssertionError('called collect')), \\
        patch('ios_server.home_banners.InstanceLock',side_effect=AssertionError('locked')), \\
        redirect_stdout(out):
    code=main(['verify-home-banners','--root',sys.argv[3],'--data',sys.argv[4]])
report=json.loads(out.getvalue())
assert code==0 and report['ok'] and report['images']==2 and report['files']==2,report
assert not {'capture_server','player_state','data_paths'}&set(sys.modules)
'''
        done = self.child(script, str(self.config.root), str(self.config.data), str(self.docs))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class HomeEngine(unittest.TestCase):
    setUp = native.NativePreparation.setUp
    fixture = native.NativePreparation.fixture
    source = native.NativePreparation.source
    vortex_artwork = art_harness.VortexPreparation.artwork
    install_sounds = sound_harness.SoundTableDelivery.install
    banner_artwork = banner_harness.BannerSnapshotBehavior.artwork
    artwork = HomeSnapshots.artwork
    child = engine_harness.IosServerBehavior.child

    def test_given_anchored_campaign_missing_carousel_policy_when_initialized_then_backfill_atomically(self):
        self.fixture()
        for relative in ('mst_decoded', 'text_decoded', 'cpk_extract', 'client/files/common_lang'):
            (self.config.data / relative).mkdir(parents=True, exist_ok=True)
        engine_harness.IosServerBehavior.write_masters(self, self.config.data / 'mst_decoded')
        script = '''
import copy,json,os,sys
from pathlib import Path
from unittest.mock import patch
os.environ['EXVIUS_FREE_EVENT_UNITS']='0'
sys.path[:0]=sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
from revival_marquee import STATE_KEY
config=Configuration(Path(sys.argv[3]),Path(sys.argv[4]))
engine=Engine(config)
try:
    engine.initialize_campaign();state=engine.server.State;player=state.player
    del player.data[STATE_KEY];assert player.save(str(config.state_file),force=True)
    before=copy.deepcopy(player.data);saved=config.state_file.read_bytes()
    with patch.object(type(player),'save',return_value=False):
        try:engine.initialize_campaign()
        except OSError:pass
        else:raise AssertionError('failed save accepted')
    assert state.player is player and player.data==before and config.state_file.read_bytes()==saved
    assert engine.initialize_campaign()
    assert state.player.data['ios_revival']==before['ios_revival']
    assert {key:value for key,value in state.player.data.items() if key!=STATE_KEY}==before
    assert state.player.data[STATE_KEY]['settings']=={'enabled':True,'limit':6,'tap':True}
finally:engine.close()
'''
        done = self.child(script, str(self.config.root), str(self.config.data))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_given_prepared_engine_when_home_views_run_then_select_replay_rows_and_exact_urls_without_query_writes(self):
        self.vortex_artwork()
        self.install_sounds()
        self.banner_artwork()
        vortex_and_summon_docs = self.documents
        self.artwork(docs_dir=self.root / 'home-documents')
        for relative in ('mst_decoded', 'text_decoded', 'cpk_extract', 'client/files/common_lang'):
            (self.config.data / relative).mkdir(parents=True, exist_ok=True)
        engine_harness.IosServerBehavior.write_masters(self, self.config.data / 'mst_decoded')
        prefix = '''
import copy,json,os,sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
os.environ['EXVIUS_FREE_EVENT_UNITS']='0'
sys.path[:0]=sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
from ios_server import banner_inputs, home_banners, vortex_art
home_banners.HERE=Path(sys.argv[5])
banner_inputs.HERE=Path(sys.argv[6])
vortex_art.HERE=Path(sys.argv[6])
config=Configuration(Path(sys.argv[3]),Path(sys.argv[4]))
'''
        done = self.child(prefix + '''
engine=Engine(config)
try:
    assert engine.initialize_campaign()
    before=config.state_file.read_bytes()
    assert not engine.initialize_campaign() and config.state_file.read_bytes()==before
finally:engine.close()
''', str(self.config.root), str(self.config.data), str(self.docs), str(vortex_and_summon_docs))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        sound_snapshots.prepare(self.config)
        banner_snapshots.prepare(self.config)
        homes.prepare(self.config)
        preparation.prepare_data(self.config, vortex_art=True, sounds=True)
        done = self.child(prefix + '''
from local_game import LocalGame
from urllib.parse import urlsplit
engine=Engine(config,prepared=True)
try:
    server=engine.initialize()
    import ffbe_banner as banner
    import revival_marquee as marquee
    import revival_summons as summons
    import revival_events as events
    import ffbe_crypto as crypto
    saved=config.state_file.read_bytes(); state=copy.deepcopy(server.State.player.data)
    def guard(event,args):
        if event.startswith('socket.'):raise AssertionError('query network')
        paths=[]
        if event=='open' and len(args)>2 and isinstance(args[2],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):paths=[args[0]]
        elif event in ('os.mkdir','os.rename','os.remove'):paths=args[:1]
        for path in paths:
            if not Path(path).resolve().is_relative_to(config.root/'requests'):raise AssertionError('query write '+str(path))
    sys.addaudithook(guard)
    assert all(isinstance(v, home_banners.ImageArtifact) for v in engine.banners.home.files.values())
    active=SimpleNamespace(anchored=True,finished=False)
    event={'area':'100','name':'Home event','release':'2016-12-16','group':'historical','first_dungeon':'10001','first_mission':'1000101'}
    with patch.object(summons,'plan',return_value=active),patch.object(events,'plan',return_value=SimpleNamespace(events=[event])):
        spec={'DxCN9SNZ':[], 'PJm9d197':[{'P_GS_FEATURE_HOME_MARQUEE':'0'}]};before=copy.deepcopy(spec)
        out=banner.serve_home_marquee(spec)
        assert spec==before and out['PJm9d197'][0]['P_GS_FEATURE_HOME_MARQUEE']=='1'
        row=out['DxCN9SNZ'][0];assert row['uP4695k3']=='6:2,0,100,10001,1000101'
        for method in ('GET','HEAD'):
            response=LocalGame.request(engine,method,urlsplit(row['TsZhcqbT']).path);assert response.status==200
            assert response.body==(engine.banners.home.lookup(row['TsZhcqbT'].split('gumi.sg/',1)[1]) if method=='GET' else b'')
        bad=row['TsZhcqbT'].replace('7000100','7000999')
        assert LocalGame.request(engine,'GET',urlsplit(bad).path).status==404
        assert LocalGame.request(engine,'GET','/banner/en/sd/static_banner/marquee/ios-home-a/%2e%2e/private.png').status==400
        original_flag=banner.MARQUEE_FLAG
        with patch.object(banner,'MARQUEE_FLAG','0'):assert banner.serve_home_marquee(spec)['DxCN9SNZ']==[]
        with patch.object(banner,'MARQUEE_FLAG','flag'):
            flag=banner.serve_home_marquee(spec);assert flag['DxCN9SNZ'] and flag['PJm9d197'][0]['P_GS_FEATURE_HOME_MARQUEE']=='1'
    assert config.state_file.read_bytes()==saved and server.State.player.data==state
finally:engine.close()
assert server.State.native_banners is None
''', str(self.config.root), str(self.config.data), str(self.docs), str(vortex_and_summon_docs))
        self.assertEqual(done.returncode, 0, done.stdout[-5000:] + done.stderr)
        done = self.child(prefix + '''
engine=Engine(config,prepared=True)
try:
    engine.initialize()
    import ffbe_banner
    assert ffbe_banner.MARQUEE_FLAG=='0'
finally:engine.close()
''', str(self.config.root), str(self.config.data), str(self.docs), str(vortex_and_summon_docs), env={'MARQUEE_FLAG': '0'})
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


if __name__ == '__main__':
    unittest.main()
