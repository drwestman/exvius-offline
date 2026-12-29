"""BDD for explicit summon fitting, immutable filenames and native projection."""
from concurrent.futures import ThreadPoolExecutor
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tracemalloc
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import warnings

import test_ios_preparation as native_harness
import test_ios_server as engine_harness
import test_ios_sound_delivery as sound_harness
import test_ios_vortex_art as art_harness
from PIL import Image, ImageEnhance, ImageFilter
from ios_server import banner_fit as fit, banner_inputs as inputs, banner_snapshots as snapshots, home_banners, sound_snapshots
from ios_server.banner_delivery import serve
from ios_server.config import Configuration
from ios_server.runtime import InstanceLock
from ios_server.verified_blob import CHUNK, VerifiedBlob


def png(size=(640, 160), color=(80, 160, 240, 255), mode='RGBA'):
    out = io.BytesIO()
    if mode == 'P':
        image = Image.new('RGBA', size, color)
        image.putpixel((0, 0), (10, 20, 30, 0))
        paletted = image.convert('P', palette=Image.Palette.ADAPTIVE)
        paletted.info['transparency'] = b'\xff'
        paletted.save(out, 'PNG')
    else:
        Image.new(mode, size, color[:3] if mode == 'RGB' else color).save(out, 'PNG')
    return out.getvalue()


def reference_render_optimized(raw, mode):
    size = fit.inspect(raw)
    canvas = fit.dimensions(size, mode)
    if canvas == size:
        return raw
    with Image.open(io.BytesIO(raw)) as image:
        width, height = size
        scale = max(canvas[0] / width, canvas[1] / height)
        cover = image.convert('RGB').resize((max(1, round(width * scale)), max(1, round(height * scale))),
                                            Image.Resampling.BILINEAR)
        left, top = (cover.width - canvas[0]) // 2, (cover.height - canvas[1]) // 2
        cover = cover.crop((left, top, left + canvas[0], top + canvas[1]))
        cover = cover.filter(ImageFilter.GaussianBlur(max(4, canvas[1] // 14)))
        out = ImageEnhance.Brightness(cover).enhance(.45).convert('RGBA')
        original = image.convert('RGBA')
        out.paste(original, ((canvas[0] - width) // 2, (canvas[1] - height) // 2), original)
        result = io.BytesIO()
        out.save(result, 'PNG', optimize=True)
        return result.getvalue()


class NativeBannerFit(unittest.TestCase):
    def test_given_paid_short_or_tall_art_when_fitted_then_keep_source_pixels_centered_without_scaling(self):
        for size, expected in (((640, 160), (640, 183)), ((640, 392), (1371, 392))):
            raw = png(size); result = fit.render(raw, 'paid')
            self.assertEqual(fit.inspect(result), expected)
            with Image.open(io.BytesIO(result)) as image:
                left, top = ((expected[0] - size[0]) // 2, (expected[1] - size[1]) // 2)
                self.assertEqual(image.crop((left, top, left + size[0], top + size[1])).tobytes(),
                                 Image.open(io.BytesIO(raw)).tobytes())

    def test_given_base_or_near_matching_art_when_fitted_then_preserve_exact_source_bytes(self):
        for size, mode in (((640, 392), 'base'), ((640, 183), 'paid'), ((640, 180), 'paid')):
            raw = png(size)
            self.assertEqual(fit.render(raw, mode), raw)
        self.assertEqual(fit.inspect(fit.render(png(), 'base')), (640, 392))

    def test_given_corrupt_or_non_png_when_fitted_then_fail_visibly(self):
        for raw in (b'', b'not PNG', png()[:-8]):
            with self.assertRaises(ValueError): fit.render(raw, 'paid')
            with self.assertRaises(ValueError): fit.DEFAULT_RENDERER.render_frames(raw, tuple(fit.FRAMES))
        out = io.BytesIO(); Image.new('RGB', (10, 10)).save(out, 'JPEG')
        with self.assertRaises(ValueError): fit.render(out.getvalue(), 'paid')
        with self.assertRaises(ValueError): fit.DEFAULT_RENDERER.render_frames(out.getvalue(), tuple(fit.FRAMES))

    def test_given_png_inputs_when_inspect_dimensions_runs_then_validate_without_pixel_decode(self):
        from PIL import ImageFile
        for color_mode in ('RGB', 'RGBA', 'P'):
            raw = png((320, 160), mode=color_mode)
            with patch.object(ImageFile.ImageFile, 'load', side_effect=AssertionError('decoded pixels')):
                self.assertEqual(fit.inspect_dimensions(raw), (320, 160))
            self.assertEqual(fit.inspect(raw), (320, 160))
        bad_crc = bytearray(png((16, 16)))
        idat = bad_crc.index(b'IDAT')
        bad_crc[idat + 8] ^= 0xFF
        jpeg = io.BytesIO()
        Image.new('RGB', (10, 10)).save(jpeg, 'JPEG')
        for bad in (b'', b'not PNG', png()[:-8], bytes(bad_crc), jpeg.getvalue()):
            with self.assertRaises(ValueError):
                fit.inspect_dimensions(bad)
            with self.assertRaises(ValueError):
                fit.inspect(bad)

    def test_given_rgb_rgba_or_paletted_png_when_pair_rendered_then_match_optimized_pixels_losslessly(self):
        renderer = fit.PillowBannerFrameRenderer()
        self.assertEqual((renderer.optimize, renderer.compress_level, renderer.pipeline), (False, 6, fit.PIPELINE))
        with self.assertRaises(TypeError):
            fit.PillowBannerFrameRenderer(compress_level=1)
        with self.assertRaises(TypeError):
            fit.PillowBannerFrameRenderer(optimize=True)
        for color_mode in ('RGB', 'RGBA', 'P'):
            for size in ((640, 160), (640, 392), (100, 100)):
                raw = png(size, mode=color_mode)
                with self.subTest(color_mode=color_mode, size=size):
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter('always')
                        frames = list(renderer.render_frames(raw, tuple(fit.FRAMES)))
                    self.assertFalse([w for w in caught if issubclass(w.category, UserWarning)])
                    self.assertEqual([frame.mode for frame in frames], list(fit.FRAMES))
                    for frame in frames:
                        with warnings.catch_warnings():
                            warnings.simplefilter('ignore', UserWarning)
                            expected_raw = reference_render_optimized(raw, frame.mode)
                        expected_size = fit.dimensions(size, frame.mode)
                        self.assertEqual(fit.inspect(frame.raw), expected_size)
                        if expected_size == size:
                            self.assertEqual(frame.raw, raw)
                        else:
                            with Image.open(io.BytesIO(frame.raw)) as actual, \
                                    Image.open(io.BytesIO(expected_raw)) as expected:
                                self.assertEqual((actual.mode, actual.size, actual.tobytes()),
                                                 (expected.mode, expected.size, expected.tobytes()))

    def test_given_catalogue_overrides_and_english_variants_when_collected_then_keep_original_identity_precedence(self):
        docs = {name:{'banners':[]} for name in inputs.DOCUMENTS}
        docs[inputs.DOCUMENTS[0]]['banners'] = [{'id':'1', 'art':{'detail_banner':'obsolete.png'}}]
        docs[inputs.DOCUMENTS[4]]['banners'] = [{'id':'1', 'art':{'banner':'main.png', 'detail_banner':'jp.png',
            'detail_banner_en':'english.PNG', 'detail_extra':['step.png']}}]
        docs[inputs.DOCUMENTS[5]]['banners'] = [{'id':'1', 'art':{'detail_banner':'ignored.png'}},
            {'id':'2', 'serve':False, 'art':{'detail_banner':'disabled.png'}}]
        wanted, count = inputs.names(docs, inputs.DEFAULT)
        self.assertEqual((wanted, count), (['english.PNG','jp.png','step.png'], 1))


class BannerSnapshotBehavior(unittest.TestCase):
    setUp = native_harness.NativePreparation.setUp
    child = engine_harness.IosServerBehavior.child

    def artwork(self, managed=False):
        self.documents = self.root/'documents'; self.documents.mkdir(exist_ok=True)
        docs = {name:{'banners':[]} for name in inputs.DOCUMENTS}
        docs[inputs.DOCUMENTS[0]]['banners'] = [
            {'id':'1', 'art':{'banner':'list.png', 'detail_banner':'short.png', 'detail_extra':['tall.png','missing.png']}},
            {'id':'2', 'art':{'banner':'list.png', 'detail_banner':'tall.png'}}]
        for name, doc in docs.items(): (self.documents/name).write_text(json.dumps(doc))
        self.enterContext(patch.object(inputs, 'HERE', self.documents))
        env = self.config.engine_environment()
        self.art = Path(env['ART_ROOT'])/'en/banner/pack'; self.art.mkdir(parents=True)
        (self.art/'short.png').write_bytes(png())
        (self.art/'tall.png').write_bytes(png((640,392)))
        (self.art/'list.png').write_bytes(png((600,120)))

    def pointer(self): return self.config.root/snapshots.POINTER

    def test_given_each_layout_when_prepared_then_publish_both_frames_without_source_or_query_writes(self):
        for managed in (False, True):
            with self.subTest(managed=managed):
                data = self.root/('data-'+str(managed))
                if managed: (data/'static').mkdir(parents=True)
                self.config = Configuration(self.root/('private-'+str(managed)), data)
                self.artwork(managed)
                before = {p:p.read_bytes() for p in data.rglob('*') if p.is_file()}; modules = set(sys.modules)
                report = snapshots.prepare(self.config); pack = snapshots.load(self.config)
                self.assertEqual((report['sources'],report['images'],report['missing']), (2,4,['missing.png']))
                self.assertFalse(report['gameplay_ready']); self.assertFalse(self.config.state_file.exists())
                self.assertEqual(len(pack.files),4)
                with patch.object(fit, 'render', side_effect=AssertionError('query fitted')), \
                        patch.object(fit.PillowBannerFrameRenderer, 'render_frames', side_effect=AssertionError('query fitted')), \
                        patch.object(Path, 'mkdir', side_effect=AssertionError('query wrote')):
                    self.assertTrue(snapshots.verify(self.config)['ok'])
                self.assertEqual(before, {p:p.read_bytes() for p in data.rglob('*') if p.is_file()})
                self.assertFalse({'capture_server','player_state','data_paths'} & (set(sys.modules)-modules))
                for row in pack.manifest['images'].values():
                    artifact = pack.files[row['path']]
                    self.assertIsInstance(artifact, snapshots.ImageArtifact)
                    self.assertIn(artifact.sha256, row['path'])
                    raw = (pack.directory / row['path']).read_bytes()
                    self.assertEqual((artifact.size, hashlib.sha256(raw).hexdigest()), (len(raw), artifact.sha256))
                    self.assertEqual(pack.lookup(row['path']), raw)
                self.assertTrue(all(isinstance(value, snapshots.ImageArtifact) for value in pack.files.values()))

    def test_given_same_inputs_or_same_size_edits_when_prepared_then_reuse_or_publish_new_content_names(self):
        self.artwork(); (self.art/'short.png').write_bytes(png((10,10),(1,1,1,255)))
        snapshots.prepare(self.config); old = snapshots.load(self.config); pointer = self.pointer().read_bytes()
        self.assertFalse(snapshots.prepare(self.config)['prepared_now']); self.assertEqual(self.pointer().read_bytes(),pointer)
        edited = png((10,10),(2,2,2,255))
        self.assertEqual(len(edited), len((self.art/'short.png').read_bytes()))
        (self.art/'short.png').write_bytes(edited)
        self.assertFalse(snapshots.verify(self.config)['ok']); snapshots.prepare(self.config)
        new = snapshots.load(self.config)
        self.assertNotEqual(new.manifest['images']['paid:short.png']['path'],old.manifest['images']['paid:short.png']['path'])
        for relative, artifact in old.files.items():
            raw = (old.directory / relative).read_bytes()
            self.assertEqual((artifact.size, hashlib.sha256(raw).hexdigest()), (len(raw), artifact.sha256))
            self.assertEqual(old.lookup(relative), raw)

    def test_given_missing_source_when_added_then_clear_gap_without_changing_unrelated_files(self):
        self.artwork(); snapshots.prepare(self.config); old = snapshots.load(self.config)
        (self.art/'missing.png').write_bytes(png((600,100)))
        report = snapshots.prepare(self.config); new = snapshots.load(self.config)
        self.assertEqual(report['missing'],[])
        self.assertEqual(new.manifest['images']['paid:short.png'],old.manifest['images']['paid:short.png'])

    def test_given_unsafe_metadata_or_source_symlink_when_prepared_then_refuse_without_publishing(self):
        self.artwork(); snapshots.prepare(self.config); before = self.pointer().read_bytes()
        path = self.art/'short.png'; raw = path.read_bytes(); path.unlink()
        outside = self.config.root/'private.png'; outside.write_bytes(raw); path.symlink_to(outside)
        with self.assertRaisesRegex(ValueError,'escapes'): snapshots.prepare(self.config)
        path.unlink(); path.write_bytes(raw)
        doc = self.documents/inputs.DOCUMENTS[0]
        value = json.loads(doc.read_bytes()); value['banners'][0]['art']['detail_banner'] = '../private.png'; doc.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,'filename'): snapshots.prepare(self.config)
        self.assertEqual(self.pointer().read_bytes(),before)

    def test_given_corrupt_source_or_invalid_render_when_preparing_then_keep_active_generation(self):
        self.artwork(); snapshots.prepare(self.config); before = self.pointer().read_bytes()
        source = self.art/'short.png'; source.write_bytes(b'broken')
        with self.assertRaises(ValueError): snapshots.prepare(self.config)
        source.write_bytes(png(color=(1,2,3,255)))
        class InvalidDimensionRenderer:
            pipeline = fit.PIPELINE
            def render_frames(self, raw, modes):
                for mode in modes:
                    yield fit.RenderedFrame(mode, png((1,1)))
        class IncompleteModeRenderer:
            pipeline = fit.PIPELINE
            def render_frames(self, raw, modes):
                yield fit.RenderedFrame(modes[0], fit.render(raw, modes[0]))
        class DuplicateModeRenderer:
            pipeline = fit.PIPELINE
            def render_frames(self, raw, modes):
                fitted = fit.render(raw, modes[0])
                yield fit.RenderedFrame(modes[0], fitted)
                yield fit.RenderedFrame(modes[0], fitted)
        class BadPipelineRenderer:
            pipeline = 0
            def render_frames(self, raw, modes):
                return fit.DEFAULT_RENDERER.render_frames(raw, modes)
        with self.assertRaisesRegex(ValueError,'dimensions'):
            snapshots.prepare(self.config, renderer=InvalidDimensionRenderer())
        with self.assertRaisesRegex(ValueError,'missed required frame modes'):
            snapshots.prepare(self.config, renderer=IncompleteModeRenderer())
        with self.assertRaisesRegex(ValueError,'unexpected frame mode'):
            snapshots.prepare(self.config, renderer=DuplicateModeRenderer())
        with self.assertRaisesRegex(ValueError,'pipeline'):
            snapshots.prepare(self.config, renderer=BadPipelineRenderer())
        self.assertEqual(self.pointer().read_bytes(),before)

    def test_given_valid_sources_when_preparing_then_render_once_per_source_and_invalidate_on_pipeline_change(self):
        self.artwork()
        calls = []
        delegate = fit.PillowBannerFrameRenderer()
        class SpyRenderer:
            def __init__(self, pipeline=fit.PIPELINE):
                self.pipeline = pipeline
            def render_frames(self, raw, modes):
                calls.append((hashlib.sha256(raw).hexdigest(), modes))
                return delegate.render_frames(raw, modes)
        first = snapshots.prepare(self.config, renderer=SpyRenderer())
        self.assertTrue(first['prepared_now'])
        self.assertEqual(len(calls), 2)
        self.assertTrue(all(modes == tuple(fit.FRAMES) for _, modes in calls))
        pack_one = snapshots.load(self.config)
        self.assertEqual(pack_one.manifest['sources']['pipeline'], fit.PIPELINE)
        self.assertEqual(pack_one.manifest['images']['base:tall.png']['sha256'],
                         pack_one.manifest['sources']['images']['tall.png']['sha256'])
        alt = SpyRenderer(fit.PIPELINE + 10)
        second = snapshots.prepare(self.config, renderer=alt)
        self.assertTrue(second['prepared_now'])
        self.assertEqual(second['generation'], 2)
        self.assertEqual(len(calls), 4)
        self.assertFalse(snapshots.prepare(self.config, renderer=alt)['prepared_now'])
        self.assertFalse(snapshots.verify(self.config)['ok'])
        with patch.object(fit, 'PIPELINE', fit.PIPELINE + 1):
            self.assertFalse(snapshots.verify(self.config)['ok'])
            third = snapshots.prepare(self.config)
            self.assertTrue(third['prepared_now'])
            self.assertEqual(third['generation'], 3)
            pack_three = snapshots.load(self.config)
            self.assertEqual(pack_three.manifest['sources']['pipeline'], fit.PIPELINE)
        for relative, artifact in pack_one.files.items():
            self.assertIsInstance(artifact, snapshots.ImageArtifact)
            self.assertEqual((pack_one.directory / relative).read_bytes(), pack_one.lookup(relative))

    def test_given_exact_overlay_and_duplicate_basename_when_prepared_then_follow_native_url_precedence(self):
        self.artwork();env=self.config.engine_environment()
        original=inputs.collect(self.config)
        path=Path(env['CDN_OVERLAY'])/inputs.DETAIL_URL/'short.png';path.parent.mkdir(parents=True)
        path.write_bytes(png(color=(10,20,30,255)))
        selected=inputs.collect(self.config)
        self.assertNotEqual(selected.images['short.png'],original.images['short.png'])
        self.assertEqual(selected.sources['images']['short.png']['path'],str(path.relative_to(self.config.data)))

    def test_given_damaged_pointer_or_inventory_when_read_then_fail_without_repair(self):
        self.artwork();snapshots.prepare(self.config);before=self.pointer().read_bytes()
        ref=json.loads(before);ref['directory']='../private';self.pointer().write_text(json.dumps(ref))
        with self.assertRaises(ValueError):snapshots.load(self.config)
        self.pointer().write_bytes(before);pack=snapshots.load(self.config)
        doc=copy.deepcopy(pack.manifest);doc['images'].pop(next(iter(doc['images'])))
        raw=json.dumps(doc).encode();(pack.directory/'manifest.json').write_bytes(raw)
        ref=json.loads(before);ref['manifest_sha256']=hashlib.sha256(raw).hexdigest();self.pointer().write_text(json.dumps(ref))
        self.assertFalse(snapshots.verify(self.config)['ok'])

    def test_given_busy_runtime_when_preparing_then_refuse_before_publication(self):
        self.artwork()
        with InstanceLock(self.config.root),self.assertRaisesRegex(RuntimeError,'Another iOS'):
            snapshots.prepare(self.config)
        self.assertFalse(self.pointer().exists())

    def test_given_failed_image_write_or_pointer_when_preparing_then_preserve_and_retry(self):
        self.artwork(); snapshots.prepare(self.config); before = self.pointer().read_bytes()
        (self.art/'short.png').write_bytes(png(color=(1,2,3,255)))
        original = Path.open
        def opening(path,*args,**kwargs):
            if path.name.startswith('ios-fit-') and args and args[0]=='wb':raise OSError('image disk full')
            return original(path,*args,**kwargs)
        with patch.object(Path,'open',opening),self.assertRaisesRegex(OSError,'disk full'):snapshots.prepare(self.config)
        replace = os.replace
        def replacing(source,target):
            if Path(target)==self.pointer():raise OSError('pointer failure')
            return replace(source,target)
        with patch('ios_server.preparation.os.replace',replacing),self.assertRaisesRegex(OSError,'pointer failure'):
            snapshots.prepare(self.config)
        self.assertEqual(self.pointer().read_bytes(),before)
        self.assertTrue(snapshots.prepare(self.config)['prepared_now']);self.assertTrue(snapshots.verify(self.config)['ok'])

    def test_given_corrupt_or_escaping_published_image_when_verified_then_fail_without_repair(self):
        self.artwork(); snapshots.prepare(self.config); pack=snapshots.load(self.config)
        relative, artifact = next(iter(pack.files.items()))
        path = pack.directory / relative
        raw = path.read_bytes()
        self.assertEqual(artifact.size, len(raw))
        for bad_relative in ('', str(path.resolve()), '../' + relative):
            with self.assertRaisesRegex(ValueError, 'escapes'):
                snapshots._open_contained_blob(self.config.root, pack.directory, bad_relative).close()
        for tampered in (b'broken', b'X' + raw[1:]):
            path.write_bytes(tampered)
            with patch.object(fit, 'inspect', side_effect=AssertionError('decoded tampered png')):
                with self.assertRaisesRegex(ValueError, 'checksum'):
                    snapshots.load(self.config)
            self.assertFalse(snapshots.verify(self.config)['ok'])
            self.assertEqual(path.read_bytes(), tampered)
        path.unlink();outside=self.config.root/'outside.png';outside.write_bytes(raw);path.symlink_to(outside)
        self.assertFalse(snapshots.verify(self.config)['ok'])

    def test_given_native_layout_and_carousel_when_projected_then_fit_only_prepared_detail_fields(self):
        self.artwork();snapshots.prepare(self.config);pack=snapshots.load(self.config)
        spec={'PcUrGH13':[{'X1IuZnj2':'1','7xBNR2MH':'1'},{'X1IuZnj2':'2'}],
              'IC0ueV5s':[{'X1IuZnj2':'1','4yT7FUqj':'0:short.png','cost':'unchanged'},
                         {'X1IuZnj2':'2','4yT7FUqj':'0:tall.png'}],
              '4D5k8dpI':[{'X1IuZnj2':'1','4yT7FUqj':'list.png,0:short.png,1:tall.png,2:missing.png'}]}
        before=copy.deepcopy(spec);out=pack.project(spec)
        self.assertEqual(spec,before);self.assertEqual(pack.project(out),out)
        self.assertEqual(out['IC0ueV5s'][1]['4yT7FUqj'],'0:'+Path(pack.manifest['images']['base:tall.png']['path']).name)
        self.assertTrue(out['4D5k8dpI'][0]['4yT7FUqj'].startswith('list.png,0:ios-fit-'))
        self.assertTrue(out['4D5k8dpI'][0]['4yT7FUqj'].endswith(',2:missing.png'))
        self.assertEqual(out['IC0ueV5s'][0]['cost'],'unchanged')
        self.assertEqual(out['PcUrGH13'],spec['PcUrGH13'])

    def test_given_content_addressed_requests_when_served_then_exact_get_head_aliases_and_unknown_404(self):
        self.artwork();snapshots.prepare(self.config);pack=snapshots.load(self.config)
        entry=pack.manifest['images']['paid:short.png'];name=Path(entry['path']).name
        expected_raw = (pack.directory / entry['path']).read_bytes()
        for method in ('GET','HEAD'):
            handler=type('Handler',(),{'command':method,'wfile':io.BytesIO(),'headers':{}})()
            handler.send_response=lambda value, h=handler: setattr(h,'status',value)
            handler.send_header=lambda key,value, h=handler: h.headers.update({key:value})
            handler.end_headers=lambda:None
            for prefix in ('banner/en/','en/','banner/common_lang/','common_lang/'):
                handler.wfile=io.BytesIO()
                self.assertTrue(serve(handler,pack,prefix+'sd/static_banner/gacha/sub/'+name))
                self.assertEqual(handler.status,200)
                self.assertEqual(handler.wfile.getvalue(), expected_raw if method=='GET' else b'')
                self.assertEqual(handler.headers['Content-Type'],'image/png')
                self.assertEqual(handler.headers['Content-Length'], str(entry['size']))
                self.assertEqual(handler.headers['Cache-Control'], 'public, max-age=31536000, immutable')
                self.assertEqual(handler.headers['Connection'], 'close')
                self.assertTrue(handler.close_connection)
            self.assertTrue(serve(handler,pack,snapshots.PREFIX+'ios-fit-'+'0'*64+'.png'))
            self.assertEqual((handler.status, handler.headers['Content-Length'], handler.headers['Cache-Control']),
                             (404, '0', 'no-store'))
            self.assertFalse(serve(handler,pack,'banner/en/sd/static_banner/gacha/main/'+name))
        handler.command='POST';self.assertFalse(serve(handler,pack,entry['path']))

    def test_given_extra_and_malformed_gacha_documents_when_inspected_then_match_collect_and_full_tree_parity(self):
        self.artwork()
        extra_doc = {
            '_meta': {'banners': 999, 'note': 'ignored'},
            'banners': [
                {
                    'id': '1',
                    'name': 'Expanded Banner',
                    'pools': [{'unit_id': '100001', 'rate': 0.5, 'nested': {'id': '99', 'extra': [1, 2, 3]}}],
                    'steps': [{'step': 1, 'bonus': {'ticket': 10}}],
                    'art': {
                        'banner': 'list.png',
                        'detail_banner': 'short.png',
                        'detail_extra': ['tall.png', 'missing.png'],
                        'unused_art': {'bad': 'ignored.png'},
                    },
                },
                {
                    'id': '2',
                    'art': {'banner': 'list.png', 'detail_banner': 'tall.png'},
                },
            ],
        }
        (self.documents / inputs.DOCUMENTS[0]).write_text(json.dumps(extra_doc))
        collected = inputs.collect(self.config)
        inspected = inputs.inspect(self.config)
        self.assertIsInstance(inspected, inputs.SourceInventory)
        self.assertFalse(hasattr(inspected, 'images'))
        self.assertEqual(inspected.sources, collected.sources)
        self.assertEqual(inspected.fingerprint, collected.fingerprint)
        full_docs = {name: json.loads((self.documents / name).read_bytes()) for name in inputs.DOCUMENTS}
        self.assertEqual(inputs.names(full_docs, inputs.DEFAULT), (inspected.sources['requested'], inspected.sources['banners']))

        bad_docs = (
            '{invalid json',
            json.dumps({'not_banners': []}),
            json.dumps({'banners': {'bad': 1}}),
            json.dumps({'banners': [{'art': {'detail_banner': 'short.png'}}]}),
            json.dumps({'banners': [{'id': '1', 'art': 'not-a-dict'}]}),
            json.dumps({'banners': [{'id': '1', 'art': {'detail_extra': {'bad': 1}}}]}),
        )
        for payload in bad_docs:
            (self.documents / inputs.DOCUMENTS[0]).write_text(payload)
            with self.subTest(payload=payload):
                with self.assertRaises(Exception) as collect_exc:
                    inputs.collect(self.config)
                with self.assertRaises(type(collect_exc.exception)):
                    inputs.inspect(self.config)
                with self.assertRaises(ValueError):
                    snapshots.inspect(self.config)

    def test_given_bound_snapshot_when_serving_then_verify_chunked_stream_fail_closed_500_and_artwork_404(self):
        self.artwork()
        # Write a PNG larger than CHUNK (256 KiB) so GET exercises multi-chunk streaming.
        wide = Image.new('RGBA', (640, 392))
        wide.putdata([(i * 37 % 256, i * 73 % 256, i * 19 % 256, 255) for i in range(640 * 392)])
        buf = io.BytesIO()
        wide.save(buf, 'PNG', compress_level=0)
        large_png = buf.getvalue()
        self.assertGreater(len(large_png), CHUNK)
        (self.art / 'tall.png').write_bytes(large_png)

        report = snapshots.prepare(self.config)
        pack = snapshots.load(self.config)
        self.assertEqual(report['files'], len(pack.files))
        self.assertTrue(all(isinstance(v, snapshots.ImageArtifact) for v in pack.files.values()))
        self.assertFalse(any(isinstance(v, bytes) for v in pack.files.values()))

        # Home-only or unverified snapshots must return 404 for summon paths without AttributeError or fallback.
        unverified_lookup = SimpleNamespace(lookup=lambda rel: (_ for _ in ()).throw(AssertionError('unverified lookup')))
        home_only_snapshots = (
            home_banners.Artwork(summons=None, home=SimpleNamespace(lookup=lambda rel: b'home')),
            SimpleNamespace(home=SimpleNamespace(lookup=lambda rel: b'home')),
            unverified_lookup,
            home_banners.Artwork(summons=unverified_lookup, home=SimpleNamespace(lookup=lambda rel: b'home')),
        )
        entry = pack.manifest['images']['base:tall.png']
        summon_path = entry['path']
        for non_summon_snapshot in home_only_snapshots:
            for method in ('GET', 'HEAD'):
                handler = SimpleNamespace(command=method, wfile=io.BytesIO(), headers={})
                handler.send_response = lambda status, h=handler: setattr(h, 'status', status)
                handler.send_header = lambda k, v, h=handler: h.headers.update({k: v})
                handler.end_headers = lambda: None
                self.assertTrue(serve(handler, non_summon_snapshot, summon_path))
                self.assertEqual((handler.status, handler.headers['Content-Type'], handler.headers['Content-Length'],
                                  handler.headers['Cache-Control'], handler.headers['Connection'], handler.wfile.getvalue()),
                                 (404, 'image/png', '0', 'no-store', 'close', b''))
                self.assertTrue(handler.close_connection)

        # Multi-chunk GET + HEAD through a deterministic VerifiedBlobSource fake and real Banners.
        writes = []
        class ChunkSpySink:
            def __init__(self):
                self.buf = io.BytesIO()
            def write(self, block):
                writes.append(len(block))
                return self.buf.write(block)
        get_handler = SimpleNamespace(command='GET', wfile=ChunkSpySink(), headers={})
        get_handler.send_response = lambda status: setattr(get_handler, 'status', status)
        get_handler.send_header = lambda k, v: get_handler.headers.update({k: v})
        get_handler.end_headers = lambda: None
        self.assertTrue(serve(get_handler, pack, summon_path))
        self.assertEqual((get_handler.status, get_handler.wfile.buf.getvalue()), (200, large_png))
        self.assertGreater(len(writes), 1)
        self.assertTrue(all(size <= CHUNK for size in writes))

        fake_bytes = b'\x89PNG-fake-stream-payload'
        class FakeVerifiedSource:
            def verified_size(self, relative):
                return len(fake_bytes) if relative == summon_path else None
            @contextlib.contextmanager
            def open_verified(self, relative):
                yield VerifiedBlob(io.BytesIO(fake_bytes), len(fake_bytes)) if relative == summon_path else None
        fake_handler = SimpleNamespace(command='GET', wfile=io.BytesIO(), headers={})
        fake_handler.send_response = lambda status: setattr(fake_handler, 'status', status)
        fake_handler.send_header = lambda k, v: fake_handler.headers.update({k: v})
        fake_handler.end_headers = lambda: None
        self.assertTrue(serve(fake_handler, FakeVerifiedSource(), summon_path))
        self.assertEqual((fake_handler.status, fake_handler.wfile.getvalue()), (200, fake_bytes))

        # Concurrent GET/HEAD requests succeed independently.
        def check_concurrent(index):
            method = 'GET' if index % 2 == 0 else 'HEAD'
            h = SimpleNamespace(command=method, wfile=io.BytesIO(), headers={})
            h.send_response = lambda status, cur=h: setattr(cur, 'status', status)
            h.send_header = lambda k, v, cur=h: cur.headers.update({k: v})
            h.end_headers = lambda: None
            self.assertTrue(serve(h, pack, summon_path))
            return h.status, h.headers['Content-Length'], h.wfile.getvalue()
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(check_concurrent, range(8)))
        self.assertEqual(results, [(200, str(len(large_png)), large_png if i % 2 == 0 else b'') for i in range(8)])

        # Same-size edit with restored mtime, FIFO, file symlink, internal directory symlink, and missing file -> empty 500.
        target = pack.directory / summon_path
        stat_before = target.stat()
        def assert_500():
            for method in ('GET', 'HEAD'):
                h = SimpleNamespace(command=method, wfile=io.BytesIO(), headers={})
                h.send_response = lambda status, cur=h: setattr(cur, 'status', status)
                h.send_header = lambda k, v, cur=h: cur.headers.update({k: v})
                h.end_headers = lambda: None
                self.assertTrue(serve(h, pack, summon_path))
                self.assertEqual((h.status, h.headers['Content-Type'], h.headers['Content-Length'],
                                  h.headers['Cache-Control'], h.headers['Connection'], h.wfile.getvalue()),
                                 (500, 'image/png', '0', 'no-store', 'close', b''))
                self.assertTrue(h.close_connection)

        target.write_bytes(b'X' + large_png[1:])
        os.utime(target, ns=(stat_before.st_atime_ns, stat_before.st_mtime_ns))
        assert_500()
        target.unlink()
        assert_500()
        os.mkfifo(target)
        assert_500()
        target.unlink()
        outside = self.config.root / 'escaped.png'
        outside.write_bytes(large_png)
        target.symlink_to(outside)
        assert_500()
        target.unlink()
        target.write_bytes(large_png)

        # Replace the generation directory itself with an internal symlink inside root -> must fail closed!
        moved_dir = self.config.root / 'moved-gen'
        pack.directory.rename(moved_dir)
        pack.directory.symlink_to(moved_dir)
        assert_500()
        with self.assertRaises(ValueError):
            snapshots.load(self.config)
        pack.directory.unlink()
        moved_dir.rename(pack.directory)

        # Publishing a new generation leaves an already-bound old generation intact.
        (self.art / 'short.png').write_bytes(png((10, 10), (9, 9, 9, 255)))
        snapshots.prepare(self.config)
        new_pack = snapshots.load(self.config)
        self.assertEqual(new_pack.manifest['generation'], 2)
        self.assertEqual(pack.lookup(summon_path), large_png)

    def test_given_read_only_verify_when_audited_then_no_writes_locks_sockets_or_engine_imports(self):
        self.artwork()
        snapshots.prepare(self.config)
        # Run in an isolated subprocess so addaudithook and fresh module state are strictly verified.
        script = '''
import os, sys
from pathlib import Path
from unittest.mock import patch
sys.path[:0] = sys.argv[1:3]
from ios_server import banner_fit, banner_inputs, banner_snapshots
from ios_server.config import Configuration
banner_inputs.HERE = Path(sys.argv[5])
config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
def guard(event, args):
    if event == 'open' and len(args) > 2 and isinstance(args[2], int):
        if args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            raise AssertionError('query write: ' + str(args[0]))
    if event.startswith('socket.') or event in ('os.mkdir', 'os.rename', 'os.remove', 'os.rmdir', 'os.symlink'):
        raise AssertionError('query mutation: ' + event)
sys.addaudithook(guard)
with patch.object(banner_fit, 'render', side_effect=AssertionError('fitted')), \
        patch('ios_server.banner_snapshots.InstanceLock', side_effect=AssertionError('locked')):
    report = banner_snapshots.verify(config)
assert report['ok'] and report['files'] == 4, report
assert not {'capture_server', 'player_state', 'data_paths'} & set(sys.modules)
'''
        done = self.child(script, str(self.config.root), str(self.config.data), str(self.documents))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_given_large_artwork_when_current_and_served_then_retained_traced_memory_is_bounded(self):
        self.artwork()
        # Generate two > 500 KiB incompressible PNGs so total output exceeds 1 MiB.
        total_source_bytes = 0
        for index, name in enumerate(('short.png', 'tall.png')):
            size = (640, 183) if index == 0 else (640, 392)
            image = Image.new('RGBA', size)
            image.putdata([((x * 31 + index * 17) % 256, (x * 71) % 256, (x * 113) % 256, 255)
                           for x in range(size[0] * size[1])])
            out = io.BytesIO()
            image.save(out, 'PNG', compress_level=0)
            raw = out.getvalue()
            total_source_bytes += len(raw)
            (self.art / name).write_bytes(raw)
        snapshots.prepare(self.config)
        tracemalloc.start()
        try:
            tracemalloc.reset_peak()
            pack = snapshots.current(self.config)
            current_after_bind, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        total_published = sum(artifact.size for artifact in pack.files.values())
        self.assertGreater(total_published, 1024 * 1024)
        self.assertLess(current_after_bind, total_published // 4)
        from ios_server.update_queries import DefaultSnapshotVerifier
        self.assertTrue(DefaultSnapshotVerifier().verify_all(self.config)['banners'].ok)
        path = next(iter(pack.files))
        sink = sound_harness.DigestSink()
        handler = SimpleNamespace(command='GET', wfile=sink, headers={})
        handler.send_response = lambda status: setattr(handler, 'status', status)
        handler.send_header = lambda k, v: handler.headers.update({k: v})
        handler.end_headers = lambda: None
        tracemalloc.start()
        try:
            tracemalloc.reset_peak()
            self.assertTrue(serve(handler, pack, path))
            _, serve_peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual((handler.status, sink.size, sink.digest.hexdigest()),
                         (200, pack.files[path].size, pack.files[path].sha256))
        self.assertLess(serve_peak, total_published)

    def test_given_unconfigured_query_when_verified_then_no_directories_or_processes(self):
        with patch.object(Path,'mkdir',side_effect=AssertionError('write')):
            self.assertFalse(snapshots.verify(self.config)['ok'])
        self.assertFalse(self.config.root.exists())

    def test_given_cli_prepare_and_verify_when_run_then_stdout_is_one_json_document(self):
        self.artwork()
        script='''
import sys,json,io
from pathlib import Path
from contextlib import redirect_stdout
sys.path[:0]=sys.argv[1:3]
from ios_server import banner_inputs
from ios_server.cli import main
import os
os.environ['EXVIUS_FREE_EVENT_UNITS']='0'
banner_inputs.HERE=Path(sys.argv[5])
for command in ('prepare-banners','verify-banners','prepare-banners'):
    out=io.StringIO()
    with redirect_stdout(out):code=main([command,'--root',sys.argv[3],'--data',sys.argv[4]])
    result=json.loads(out.getvalue());assert code==0 and result['images']==4,result
assert not {'capture_server','player_state','data_paths'}&set(sys.modules)
'''
        done=self.child(script,str(self.config.root),str(self.config.data),str(self.documents))
        self.assertEqual(done.returncode,0,done.stdout+done.stderr)

    def test_given_late_jp_banners_and_area_art_when_collected_then_hash_and_resolve_without_escaping(self):
        import revival_late_summons
        self.artwork()
        area = self.config.data / 'client/files/en/sd/area'
        area.mkdir(parents=True, exist_ok=True)
        area_png = png((240, 120), (9, 80, 170, 255))
        (area / 'event_4450.png').write_bytes(area_png)
        summon_art = self.config.data / 'summon_art/sub'
        summon_art.mkdir(parents=True, exist_ok=True)
        deal_png = png((300, 150), (190, 60, 20, 255))
        (summon_art / 'deal-9500001-detail.png').write_bytes(deal_png)
        full_dir = self.documents / 'summon/full'
        full_dir.mkdir(parents=True)
        for bid in revival_late_summons.LATE_JP_BANNER_IDS:
            art = {'banner': 'event_4450.png'} if bid == '9400177' else {'banner': 'short.png'}
            (full_dir / f'{bid}.json').write_text(json.dumps({'id': bid, 'art': art}), encoding='utf-8')
        for bid, fname in (('9655001', 'event_4450.png'), ('9656001', 'short.png')):
            (full_dir / f'{bid}.json').write_text(
                json.dumps({'id': bid, 'art': {'banner': fname, 'detail_banner': fname}}),
                encoding='utf-8',
            )
        (self.documents / 'gacha_authored.json').write_text(json.dumps({'banners': [
            {'id': '9655001', 'art': None},
            {'id': '9656001', 'art': None},
        ]}), encoding='utf-8')
        (self.documents / 'gacha_deals.json').write_text(json.dumps({'banners': [
            {'id': '9500001', 'art': {'banner': 'deal-9500001-main.png', 'detail_banner': 'deal-9500001-detail.png'}},
        ]}), encoding='utf-8')
        with patch.object(inputs, 'HERE', self.documents):
            inv = inputs.inspect(self.config)
            loaded = inputs.collect(self.config)
            prep_report = snapshots.prepare(self.config)
            ver_report = snapshots.verify(self.config)
            loaded_snap = snapshots.load(self.config)
        self.assertIn('summon/full/9400177.json', inv.sources['documents'])
        self.assertIn('summon/full/9655001.json', inv.sources['documents'])
        self.assertIn('summon/full/9656001.json', inv.sources['documents'])
        self.assertEqual(set(inv.sources['documents']), set(inputs.ALL_DOCUMENTS))
        # PRIOR_ALL_DOCUMENTS (69 docs) remains valid during manifest validation.
        prior_doc = json.loads(json.dumps({
            'sources': {
                **inv.sources,
                'documents': {k: v for k, v in inv.sources['documents'].items() if k in inputs.PRIOR_ALL_DOCUMENTS},
            },
            'images': {f'{mode}:{name}': {} for name in inv.sources['images'] for mode in fit.FRAMES},
        }))
        snapshots._validate_sources(prior_doc)
        self.assertIn('event_4450.png', loaded.images)
        self.assertEqual(loaded.sources['images']['event_4450.png']['path'],
                         'client/files/en/sd/area/event_4450.png')
        self.assertIn('deal-9500001-detail.png', loaded.images)
        self.assertEqual(loaded.sources['images']['deal-9500001-detail.png']['path'],
                         'summon_art/sub/deal-9500001-detail.png')
        self.assertTrue(prep_report['ok'] and prep_report['prepared_now'])
        self.assertTrue(ver_report['ok'] and ver_report['prepared'])
        self.assertIsNotNone(loaded_snap)
        outside = self.documents.parent / 'outside_9400177.json'
        outside.write_text('{}', encoding='utf-8')
        (full_dir / '9400177.json').unlink()
        (full_dir / '9400177.json').symlink_to(outside)
        with patch.object(inputs, 'HERE', self.documents), self.assertRaisesRegex(ValueError, 'escapes'):
            inputs.inspect(self.config)
        # Verify load_art_overrides() rejects an escaping symlink on authored art hydration.
        outside_art = self.documents.parent / 'outside_9655001.json'
        outside_art.write_text('{}', encoding='utf-8')
        (full_dir / '9655001.json').unlink()
        (full_dir / '9655001.json').symlink_to(outside_art)
        with self.assertRaisesRegex(ValueError, 'escapes'):
            revival_late_summons.load_art_overrides(self.documents)

    def test_given_current_snapshot_when_validated_then_use_dimension_inspection_only_for_unchanged_inputs(self):
        self.artwork()
        snapshots.prepare(self.config)
        full_calls = 0
        dim_calls = 0
        real_inspect = fit.inspect
        real_dims = fit.inspect_dimensions

        def counted_inspect(raw):
            nonlocal full_calls
            full_calls += 1
            return real_inspect(raw)

        def counted_dims(raw):
            nonlocal dim_calls
            dim_calls += 1
            return real_dims(raw)

        # current() validates unchanged sources and fitted outputs via inspect_dimensions() only.
        with patch.object(fit, 'inspect', side_effect=counted_inspect), \
                patch.object(fit, 'inspect_dimensions', side_effect=counted_dims):
            bound = snapshots.current(self.config)
        self.assertEqual(full_calls, 0)
        self.assertGreater(dim_calls, 0)
        self.assertEqual(len(bound.files), 4)

        # Standalone load() and inspect() keep full pixel decoding.
        full_calls = dim_calls = 0
        with patch.object(fit, 'inspect', side_effect=counted_inspect), \
                patch.object(fit, 'inspect_dimensions', side_effect=counted_dims):
            loaded = snapshots.load(self.config)
        self.assertEqual(dim_calls, 0)
        self.assertEqual(full_calls, len(loaded.files))

        full_calls = dim_calls = 0
        with patch.object(fit, 'inspect', side_effect=counted_inspect), \
                patch.object(fit, 'inspect_dimensions', side_effect=counted_dims):
            inputs.inspect(self.config)
        self.assertEqual(dim_calls, 0)
        self.assertEqual(full_calls, 2)

        # Tampered output fails closed on checksum before Pillow runs on it.
        relative = next(iter(bound.files))
        target = bound.directory / relative
        original_out = target.read_bytes()
        tampered = b'X' + original_out[1:]
        try:
            target.write_bytes(tampered)
            seen_dims = []
            def track_dims(raw):
                seen_dims.append(raw)
                return real_dims(raw)
            with patch.object(fit, 'inspect', side_effect=AssertionError('decoded tampered output')), \
                    patch.object(fit, 'inspect_dimensions', side_effect=track_dims):
                with self.assertRaisesRegex(ValueError, 'checksum'):
                    snapshots.current(self.config)
            self.assertEqual(len(seen_dims), 2)
            self.assertNotIn(tampered, seen_dims)
        finally:
            target.write_bytes(original_out)

        # Changed source invokes full inspect() on the changed PNG and fails stale before output loading.
        source_path = self.art / 'short.png'
        original_src = source_path.read_bytes()
        try:
            source_path.write_bytes(png((640, 160), (9, 8, 7, 255)))
            full_calls = dim_calls = 0
            with patch.object(fit, 'inspect', side_effect=counted_inspect), \
                    patch.object(fit, 'inspect_dimensions', side_effect=counted_dims):
                with self.assertRaisesRegex(ValueError, 'stale'):
                    snapshots.current(self.config)
            self.assertEqual(full_calls, 1)
            self.assertEqual(dim_calls, 1)
        finally:
            source_path.write_bytes(original_src)


class PreparedBannerEngine(unittest.TestCase):
    setUp = native_harness.NativePreparation.setUp
    fixture = native_harness.NativePreparation.fixture
    source = native_harness.NativePreparation.source
    artwork = BannerSnapshotBehavior.artwork
    vortex_artwork = art_harness.VortexPreparation.artwork
    install_sounds = sound_harness.SoundTableDelivery.install
    child = engine_harness.IosServerBehavior.child

    def test_given_prepared_engine_when_querying_entry_steps_and_boxes_then_fitted_native_names_resolve_without_query_writes(self):
        self.vortex_artwork()
        self.install_sounds()
        self.artwork()
        for relative in ('mst_decoded','text_decoded','client/files/common_lang'):
            (self.config.data/relative).mkdir(parents=True,exist_ok=True)
        engine_harness.IosServerBehavior.write_masters(self,self.config.data/'mst_decoded')
        prefix='''
import sys,json,os,copy
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=sys.argv[1:3]
sys.path.insert(0,str(Path(sys.argv[1])/'exvius'))
from ios_server.config import Configuration
from ios_server.engine import Engine
from ios_server import banner_inputs, vortex_art
import os
os.environ['EXVIUS_FREE_EVENT_UNITS']='0'
banner_inputs.HERE=Path(sys.argv[5])
vortex_art.HERE=Path(sys.argv[5])
config=Configuration(Path(sys.argv[3]),Path(sys.argv[4]))
'''
        done=self.child(prefix+'''
engine=Engine(config)
try:engine.initialize_campaign()
finally:engine.close()
''',str(self.config.root),str(self.config.data),str(self.documents))
        self.assertEqual(done.returncode,0,done.stdout+done.stderr)
        from ios_server.preparation import prepare_data
        sound_snapshots.prepare(self.config)
        home_banners.prepare(self.config)
        prepare_data(self.config, vortex_art=True, sounds=True)
        snapshots.prepare(self.config)
        done=self.child(prefix+'''
from local_game import LocalGame
from test_ios_summons import banner
from ios_server import banner_fit
import ffbe_crypto as crypto
engine=Engine(config,prepared=True)
try:
    server=engine.initialize();snapshot=engine.banners
    assert server.State.native_banners is snapshot
    summons=getattr(snapshot,'summons',snapshot)
    endpoints=json.loads((Path(sys.argv[2])/'endpoints.json').read_text())['by_class']
    def request(name):
        ep=endpoints[name];key=crypto.key16(ep['encode_key'])
        body={'TEAYk6R1':{'z5hB3P01':ep['request_id'],'ytHoz4E2':'1','9K0Pzcpd':'1167'},
              't7n6cVWf':{'qrVcDe48':crypto.cbc_encrypt(key,b'{}',double_pad=True)}}
        response=LocalGame.request(engine,'POST',ep['url'],json.dumps(body));assert response.status==200
        encoded=json.loads(response.body)['t7n6cVWf']['qrVcDe48']
        return json.JSONDecoder().raw_decode(crypto.cbc_decrypt(key,encoded).decode())[0]
    request('InitializeRequest')
    import ffbe_gacha as gacha
    import gacha_box
    common={'banner':'list.png','detail_banner':'short.png','detail_extra':['tall.png']}
    rows=[banner(9800001,art=common),banner(9800002,art=dict(common,detail_banner='tall.png'),gacha_layout=0),
          banner(9800003,art=common,type='step',steps=[{'cost':{'kind':'lapis','amount':1}},{'cost':{'kind':'lapis','amount':2}}]),
          banner(9800004,art=common,boxes=[[],[]],box_base_id=800000)]
    saved=config.state_file.read_bytes();player=server.State.player;before=copy.deepcopy(player.data)
    query=True
    def guard(event,args):
        if not query:return
        if event.startswith('socket.'):raise AssertionError('query network')
        # Preserve the canonical POST request recorder; artwork and campaign writes remain forbidden.
        if event=='open' and len(args)>2 and isinstance(args[2],int) and args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
            if not Path(args[0]).resolve().is_relative_to(config.root/'requests'):raise AssertionError('query write')
        if event in ('os.mkdir','os.rename','os.remove'):
            if event!='os.mkdir' or Path(args[0]).resolve()!=config.root/'requests':raise AssertionError('query filesystem mutation')
    sys.addaudithook(guard)
    with patch.object(gacha,'all_banners',return_value=rows),patch('gacha_archive.visible_banners',side_effect=lambda player,rows:rows),patch.object(banner_fit,'render',side_effect=AssertionError('query fitted')),patch.object(banner_fit.PillowBannerFrameRenderer,'render_frames',side_effect=AssertionError('query fitted')):
        out=request('GachaEntryRequest')
        def check(output):
            for row in output['IC0ueV5s']+output['4D5k8dpI']:
                for part in row['4yT7FUqj'].split(','):
                    if ':' not in part:assert part=='list.png';continue
                    name=part.split(':')[1];assert name.startswith('ios-fit-'),name
                    path='banner/en/sd/static_banner/gacha/sub/'+name
                    for method in ('GET','HEAD'):
                        response=LocalGame.request(engine,method,'/'+path)
                        assert response.status==200 and response.body==(snapshot.lookup(path) if method=='GET' else b'')
                        assert response.headers['Content-Length']==str(len(snapshot.lookup(path)))
        check(out)
        base=next(row for row in out['IC0ueV5s'] if row['X1IuZnj2']=='9800002')
        assert base['4yT7FUqj']=='0:'+Path(summons.manifest['images']['base:tall.png']['path']).name
        with patch.object(player,'gacha_step',return_value=1):
            next_step=gacha.gacha_groups([rows[2]]);check(next_step)
            assert next_step['IC0ueV5s'][0]['4yT7FUqj']=='0:'+Path(summons.manifest['images']['paid:tall.png']['path']).name
        assert config.state_file.read_bytes()==saved and player.data==before
        unknown='banner/en/sd/static_banner/gacha/sub/ios-fit-'+'0'*64+'.png'
        assert LocalGame.request(engine,'GET','/'+unknown).status==404
        assert LocalGame.request(engine,'GET','/banner/en/sd/static_banner/gacha/sub/%2e%2e/private.png').status==400
        query=False
        next_box=gacha_box.next_box({}, {'5yLD4dYI':[{'X1IuZnj2':'9800004','nqzG3b2v':gacha_box.detail_id(player,rows[3])}]})
        check(next_box)
        from ios_server.banner_snapshots import ImageArtifact
        assert all(isinstance(v, ImageArtifact) for v in summons.files.values())
        damaged_rel = summons.manifest['images']['base:tall.png']['path']
        damaged_path = summons.directory / damaged_rel
        original_bytes = damaged_path.read_bytes()
        try:
            damaged_path.write_bytes(b'corrupt-png')
            for method in ('GET', 'HEAD'):
                resp = LocalGame.request(engine, method, '/' + damaged_rel)
                assert (resp.status, resp.body, resp.headers.get('Content-Length'),
                        resp.headers.get('Content-Type'), resp.headers.get('Cache-Control')) == (
                    500, b'', '0', 'image/png', 'no-store'), (resp.status, resp.headers)
        finally:
            damaged_path.write_bytes(original_bytes)
finally:engine.close()
assert server.State.native_banners is None
''',str(self.config.root),str(self.config.data),str(self.documents))
        self.assertEqual(done.returncode,0,done.stdout[-6000:]+done.stderr)
        (self.art/'short.png').write_bytes(png(color=(1,2,3,255)))
        done=self.child(prefix+'''
from ios_server.runtime import InstanceLock
engine=Engine(config,prepared=True)
try:engine.initialize()
except ValueError as exc:assert 'stale' in str(exc),str(exc)
else:raise AssertionError('stale artwork accepted')
assert not {'capture_server','data_paths','player_state'}&set(sys.modules)
assert engine.banners is None
with InstanceLock(config.root):pass
''',str(self.config.root),str(self.config.data),str(self.documents))
        self.assertEqual(done.returncode,0,done.stdout+done.stderr)
        snapshots.prepare(self.config)
        done=self.child(prefix+'''
engine=Engine(config,prepared=True)
try:
    engine.initialize()
    assert engine.banners.summons.manifest['generation'] == 2
finally:engine.close()
''',str(self.config.root),str(self.config.data),str(self.documents))
        self.assertEqual(done.returncode,0,done.stdout+done.stderr)


if __name__=='__main__':unittest.main()
