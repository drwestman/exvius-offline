"""BDD for native English labels, saved economy displays and snapshot upgrades."""
import copy
import hashlib
import json
import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import test_ios_preparation as harness
from ios_server import native_tables as rules, native_text as labels, preparation as prep
from ios_server.table_codec import master_rows, patch_text, text_lines
from exchange_catalogue import build_catalogue
from reward_tuples import parse
import revival_economy as economy


def documents():
    return {'content/revival_bundles.json':{'bundles':[{'id':'1','name':'Bundle'}]},
        'content/exbonus_text.json':{'1':{'name':'New ability','description':'New description'}},
        'battle_names.json':{'monster':{'1':'Monster'},'skill':{'1':'Skill'}},
        'colosseum_names.json':{}, 'content/ios_text_items.json':{'items':{'20:2':'Recovered item'}},
        'event_archive.json':{'events':[{'area':'7','native_mode':'tfa'}]}}


def render(shipped=None, banners=(), products=()):
    values={name:{} for name in labels.TEXT_SPECS}
    for table,rows in (shipped or {}).items(): values[table].update(rows)
    return labels.plan(values,documents(),banners,products,{})


class NativeLabelPolicy(unittest.TestCase):
    def test_given_revival_only_bundles_when_prepared_then_include_all_canonical_bundle_labels(self):
        from revival_economy import bundles
        doc=documents(); doc['content/revival_bundles.json']['bundles']=list(bundles())
        out,_=labels.plan({name:{} for name in labels.TEXT_SPECS},doc,[],[],{})
        for bundle in bundles():
            self.assertEqual(out['F_TEXT_BUNDLE']['MST_BUNDLE_NAME_'+str(bundle['id'])][0],bundle['name'])
        self.assertIn('MST_BUNDLE_NAME_990000126',out['F_TEXT_BUNDLE'])

    def test_given_usable_english_when_filling_hook_text_then_preserve_it_and_replace_only_missing_or_bad_text(self):
        shipped={'F_TEXT_ABILITY_NAME':{'MST_ABILITY_NAME_1':'Original ability'},
            'F_TEXT_MONSTER_NAME':{'MST_MONSTER_NAME_1':'Original monster'},
            'F_TEXT_MONSTER_SKILL_NAME':{'MST_MONSTER_SKILL_NAME_1':'TFA_PLACEHOLDER'},
            'F_TEXT_ITEM_NAME':{'MST_ITEM_NAME_2':'アイテム'}}
        before=copy.deepcopy(shipped); out,_=render(shipped)
        self.assertNotIn('MST_ABILITY_NAME_1',out['F_TEXT_ABILITY_NAME'])
        self.assertNotIn('MST_MONSTER_NAME_1',out['F_TEXT_MONSTER_NAME'])
        self.assertEqual(out['F_TEXT_MONSTER_SKILL_NAME']['MST_MONSTER_SKILL_NAME_1'],('Skill',True))
        self.assertEqual(out['F_TEXT_ITEM_NAME']['MST_ITEM_NAME_2'],('Recovered item',True))
        self.assertEqual(shipped,before)

    def test_given_existing_bundle_and_ticket_text_when_patched_then_append_missing_keys_without_overwriting(self):
        out,_=render()
        table='F_TEXT_BUNDLE'; key='MST_BUNDLE_NAME_1'
        raw=harness.text(rules.BY_NAME[table].key,[key+'^Shipped^Shipped'])
        new,_=patch_text(raw,rules.BY_NAME[table].key,out[table])
        rows=[line for _,lines,_ in text_lines(new,rules.BY_NAME[table].key) for line in lines]
        self.assertIn(key+'^Shipped^Shipped',rows)
        self.assertIn('MST_BUNDLE_DESC_1^Bundle^Bundle',rows)
        self.assertEqual(out['F_TEXT_ITEM_NAME']['MST_ITEM_NAME_106213050'][1],False)

    def test_given_banner_overrides_when_projected_then_preserve_names_except_explicit_overrides_and_add_details(self):
        banners=[{'id':'1','name':'Keep','draws':1},{'id':'2','name':'Override','name_override':True,'steps':[{}]},
                 {'id':'3','name':'Select','selection':True}]
        out,report=render({'F_TEXT_GACHA':{'MST_GACHA_NAME_1':'Retail','MST_GACHA_NAME_2':'Old'}},banners)
        self.assertNotIn('MST_GACHA_NAME_1',out['F_TEXT_GACHA'])
        self.assertEqual(out['F_TEXT_GACHA']['MST_GACHA_NAME_2'],('Override',True))
        self.assertIn('1-step summon',out['F_TEXT_GACHA']['MST_GACHA_EXPLAIN_LONG_2'][0])
        self.assertIn('Choose a unit',out['F_TEXT_GACHA']['MST_GACHA_EXPLAIN_SHORT_3'][0])
        self.assertFalse(out['F_TEXT_GACHA']['MST_GACHA_EXPLAIN_LONG_1'][1])
        self.assertEqual(report['banners'],3)

    def test_given_product_rewards_when_named_then_use_native_names_and_report_unresolved_references(self):
        products=[{'jPV7Xc4N':'1','P4puB2ch':'20:2:1000,50:1:20'},
                  {'jPV7Xc4N':'2','P4puB2ch':'27:999:1'}]
        out,report=render(products=products)
        self.assertEqual(out['F_TEXT_NV_SHOP_PRODUCT_NAME']['MST_NVSHOP_PRODUCT_NAME_1'][0],
                         'Recovered item x1,000, Lapis x20')
        self.assertEqual(report['unresolved_products'],['2'])
        self.assertEqual(report['named_products'],1)
        self.assertNotIn('MST_NVSHOP_PRODUCT_NAME_2',out['F_TEXT_NV_SHOP_PRODUCT_NAME'])

    def test_given_all_item_kinds_when_filling_then_cover_native_name_short_and_long_families(self):
        doc=documents(); doc['content/ios_text_items.json']['items']={kind+':1':'Name ^ '+kind for kind in labels.ITEM_TEXT}
        shipped={name:{} for name in labels.TEXT_SPECS}
        out,_=labels.plan(shipped,doc,[],[],{})
        for kind,entries in labels.ITEM_TEXT.items():
            for table,prefix in entries: self.assertEqual(out[table][prefix+'1'],('Name '+kind,True))

    def test_given_unit_metadata_when_decoded_with_injected_master_then_preserve_specific_and_generic_trust(self):
        lookup=Mock(return_value={'9mu4boy7':'20:2:1:100'})
        row=parse('10:904000105:1:100:1:0:100001234',lookup)[0]
        self.assertEqual(row['affinity_points'],['100',''])
        self.assertEqual(row['affinity_info'],['20:2:1:100',''])
        lookup.assert_called_once_with(100001234)
        generic=parse('10:904000105:1:100:1:0:100000050',lambda _:None)[0]
        self.assertEqual(generic['affinity_points'],['500',''])

    def test_given_pure_exchange_inputs_when_compiled_then_keep_prices_ids_limits_and_input_rows(self):
        rows=[{'ak2dhKm3':'1','7iJpH5zZ':'20:250000001:2','S21FT3L8':'7','kR4n5DxP':'1','x0NDnEC9':'3','Qy5EvcK1':'9'},
              {'ak2dhKm3':'2','7iJpH5zZ':'10:100000102:1','S21FT3L8':'8','kR4n5DxP':'0','Qy5EvcK1':'1'}]
        before=copy.deepcopy(rows)
        details,products,offers=build_catalogue(lambda _:rows,{},lambda raw:parse(raw,lambda _:None),
            permanent_shops=[],tickets=['2'],event_shops=[{'name':'Event','currency':[20,3],'event_areas':['7'],
                'products':[{'reward':'20:2:1','price':4,'limit':5}]}])
        by={row['jPV7Xc4N']:row for row in products}
        self.assertEqual((by['900000007']['e4mG8jTc'],by['900000007']['uYcL8IQ1']),('9','3'))
        self.assertEqual(by['900000008']['3X1gLufw'],'850003000')
        self.assertTrue(offers['900000008']['requires_currency'])
        self.assertEqual(offers['950000000']['event_areas'],['7'])
        self.assertEqual((by['950000000']['e4mG8jTc'],by['950000000']['uYcL8IQ1']),('4','5'))
        self.assertEqual(rows,before)

    def test_given_guarded_shipped_mapping_when_planning_labels_then_read_only_shipped_text_tables(self):
        from collections.abc import Mapping

        self.assertIsInstance(labels.SHIPPED_TEXT_TABLES, frozenset)
        self.assertEqual(len(labels.SHIPPED_TEXT_TABLES), 21)
        for name in labels.SHIPPED_TEXT_TABLES:
            self.assertTrue(rules.BY_NAME[name].localized, name)

        doc = documents()
        doc['content/ios_text_items.json']['items'] = {kind + ':1': 'Item ' + kind for kind in labels.ITEM_TEXT}
        base_shipped = {
            table.name: {'MST_GACHA_NAME_1': 'Retail'} if table.name == 'F_TEXT_GACHA' else {}
            for table in rules.TABLES if table.localized
        }
        accessed = set()

        class GuardedShipped(Mapping):
            def __getitem__(self, key):
                if key not in labels.SHIPPED_TEXT_TABLES:
                    raise AssertionError(f'plan() read unshipped localized table: {key}')
                accessed.add(key)
                return base_shipped[key]

            def get(self, key, default=None):
                if key not in labels.SHIPPED_TEXT_TABLES:
                    raise AssertionError(f'plan() read unshipped localized table via get(): {key}')
                accessed.add(key)
                return base_shipped.get(key, default)

            def __iter__(self):
                return iter(base_shipped)

            def __len__(self):
                return len(base_shipped)

        banners = [
            {'id': '1', 'name': 'Keep', 'draws': 1},
            {'id': '2', 'name': 'Override', 'name_override': True, 'steps': [{}]},
            {'id': '3', 'name': 'Select', 'selection': True},
        ]
        products = [
            {'jPV7Xc4N': str(idx), 'P4puB2ch': f'{kind}:99:2'}
            for idx, kind in enumerate(sorted(labels.REWARD_NAMES), start=1)
        ]
        out_guarded, report_guarded = labels.plan(GuardedShipped(), doc, banners, products, {})
        out_full, report_full = labels.plan(base_shipped, doc, banners, products, {})
        self.assertEqual(out_guarded, out_full)
        self.assertEqual(report_guarded, report_full)
        self.assertTrue(accessed <= labels.SHIPPED_TEXT_TABLES)
        self.assertEqual(accessed, labels.SHIPPED_TEXT_TABLES)

    def test_given_real_gacha_corpus_when_slim_banner_loader_runs_then_match_catalogue_without_populating_cache(self):
        import dataclasses
        import tempfile
        import revival_deals
        import revival_summons
        from ios_server import native_inputs

        self.assertTrue(dataclasses.is_dataclass(native_inputs.InspectedInputs))
        inspected = native_inputs.InspectedInputs({}, {}, '0' * 64, {}, {})
        with self.assertRaises(dataclasses.FrozenInstanceError):
            inspected.fingerprint = '1' * 64

        revival_summons.catalogue.cache_clear()
        revival_deals.banners.cache_clear()
        revival_deals.printed.cache_clear()
        self.addCleanup(revival_summons.catalogue.cache_clear)
        self.addCleanup(revival_summons._standard.cache_clear)
        self.addCleanup(revival_deals.banners.cache_clear)
        self.addCleanup(revival_deals.printed.cache_clear)

        loader: native_inputs.BannerLabelLoader = native_inputs.SlimBannerLabelLoader()
        with patch.object(revival_summons, 'catalogue', side_effect=AssertionError('catalogue called')), \
                patch.object(revival_deals, 'apply_printed', side_effect=AssertionError('apply_printed called')):
            slim_banners = loader.load()

        self.assertEqual(revival_summons.catalogue.cache_info().currsize, 0)
        self.assertEqual(revival_deals.banners.cache_info().currsize, 0)
        self.assertEqual(revival_deals.printed.cache_info().currsize, 0)

        full_banners = revival_summons.catalogue()
        shipped = {name: {} for name in labels.TEXT_SPECS}
        shipped['F_TEXT_GACHA'] = {'MST_GACHA_NAME_150': 'Existing Standard'}
        doc = {name: json.loads((native_inputs.HERE / name).read_bytes()) for name in native_inputs.DOCUMENTS}
        slim_out, slim_cov = labels.plan(shipped, doc, slim_banners, [], {})
        full_out, full_cov = labels.plan(shipped, doc, full_banners, [], {})
        self.assertEqual(slim_out, full_out)
        self.assertEqual(slim_cov, full_cov)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adversarial = {
                'gacha_catalogue.json': {'banners': [
                    {
                        'id': '101',
                        'name': 'Nested Selection',
                        'selection': {'id': 'inner-sel', 'steps': [1, 2, 3], 'pool': {'tiers': [{'id': 't1'}]}},
                        'draws': 3,
                    },
                    {
                        'id': '102',
                        'name': 'Empty Selection Dict',
                        'selection': {},
                        'steps': [{'id': 'step1', 'banners': [1], 'deep': {'a': 1}}, {'other': 2}],
                    },
                ]},
                'gacha_community.json': {'banners': [
                    {'id': '103', 'name': 'Empty Steps', 'steps': [], 'draws': 5},
                ]},
                'gacha_named.json': {'banners': [
                    {'id': '104', 'name': 'Name Override Dict', 'name_override': {'id': 'nested'}, 'steps': [{}]},
                ]},
                'gacha_authored.json': {'banners': [
                    {'id': '105', 'name': 'Default Draws'},
                ]},
                'gacha_deals.json': {'banners': [
                    {'id': '101', 'name': 'Deal Override', 'selection': {'x': 1}, 'draws': 11},
                ]},
                'gacha_standard.json': {'banners': [
                    {'id': '101', 'name': 'Standard Should Not Override'},
                    {'id': '106', 'name': 'Served Standard', 'draws': 10},
                    {'id': '107', 'name': 'Unserved Standard', 'serve': False},
                ]},
            }
            for filename, payload in adversarial.items():
                (root / filename).write_text(json.dumps(payload), encoding='utf-8')
            revival_summons.catalogue.cache_clear()
            revival_summons._standard.cache_clear()
            revival_deals.banners.cache_clear()
            with patch.object(revival_summons, 'HERE', root), patch.object(revival_deals, 'HERE', root):
                slim_syn = native_inputs.SlimBannerLabelLoader().load()
                self.assertEqual(revival_summons.catalogue.cache_info().currsize, 0)
                full_syn = revival_summons.catalogue()
            self.assertEqual(
                labels.plan(shipped, documents(), slim_syn, [], {}),
                labels.plan(shipped, documents(), full_syn, [], {}),
            )

            outside = root.parent / 'outside_gacha.json'
            outside.write_text('{"banners":[]}', encoding='utf-8')
            (root / 'gacha_standard.json').unlink()
            (root / 'gacha_standard.json').symlink_to(outside)
            with self.assertRaisesRegex(ValueError, 'escapes'):
                native_inputs.SlimBannerLabelLoader(root=root).load()

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('catalogue', 'community', 'named', 'authored', 'deals', 'standard'):
                (root / f'gacha_{name}.json').write_text('{"banners":[]}', encoding='utf-8')
            outside_full = root.parent / 'outside_full'
            outside_full.mkdir(exist_ok=True)
            (root / 'summon').mkdir()
            (root / 'summon' / 'full').symlink_to(outside_full)
            with self.assertRaisesRegex(ValueError, 'escapes'):
                native_inputs.SlimBannerLabelLoader(root=root).load()

    def test_given_updated_profile_when_slim_banner_loader_runs_then_remap_promo_units_and_match_catalogue(self):
        import revival_summons
        from ios_server import native_inputs

        revival_summons.catalogue.cache_clear()
        self.addCleanup(revival_summons.catalogue.cache_clear)

        slim_updated = native_inputs.SlimBannerLabelLoader(updated=True).load()
        full_updated = revival_summons.catalogue(updated=True)
        shipped = {name: {} for name in labels.TEXT_SPECS}
        doc = {name: json.loads((native_inputs.HERE / name).read_bytes()) for name in native_inputs.DOCUMENTS}
        slim_out, slim_cov = labels.plan(shipped, doc, slim_updated, [], {})
        full_out, full_cov = labels.plan(shipped, doc, full_updated, [], {})

        self.assertEqual(slim_out['F_TEXT_GACHA']['MST_GACHA_NAME_9700999'], ('Promo Units Summon', True))
        self.assertEqual(
            slim_out['F_TEXT_GACHA']['MST_GACHA_NAME_9700001'],
            ("Cloud Strife, Avalanche's Barret Featured Summon", True),
        )
        self.assertIn('MST_GACHA_EXPLAIN_LONG_9700999', slim_out['F_TEXT_GACHA'])
        self.assertIn('MST_GACHA_EXPLAIN_SHORT_9700999', slim_out['F_TEXT_GACHA'])
        self.assertEqual(slim_out, full_out)
        self.assertEqual(slim_cov, full_cov)

    def test_given_banner_document_provenance_when_enumerated_then_track_primary_late_and_escaping_links(self):
        import tempfile
        import revival_late_summons
        from ios_server import native_inputs

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('catalogue', 'community', 'named', 'authored', 'deals', 'standard'):
                (root / f'gacha_{name}.json').write_text('{"banners":[]}', encoding='utf-8')
            same_targets = native_inputs._banner_source_targets(root, root.resolve())
            self.assertEqual(
                [key for key, _ in same_targets],
                ['gacha_catalogue.json', 'gacha_community.json', 'gacha_named.json',
                 'gacha_authored.json', 'gacha_standard.json'],
            )
            other_here = root.parent / 'other_here'
            diff_targets = native_inputs._banner_source_targets(root, other_here.resolve())
            self.assertIn('banners/gacha_deals.json', [key for key, _ in diff_targets])

            full_dir = root / 'summon' / 'full'
            full_dir.mkdir(parents=True)
            for bid in revival_late_summons.LATE_JP_BANNER_IDS:
                (full_dir / f'{bid}.json').write_text('{}', encoding='utf-8')
            with_late = native_inputs._banner_source_targets(root, root.resolve())
            keys = [key for key, _ in with_late]
            self.assertEqual(len(keys), 5 + len(revival_late_summons.LATE_JP_BANNER_IDS))
            self.assertIn(f'summon/full/{revival_late_summons.LATE_JP_BANNER_IDS[0]}.json', keys)

            outside = root.parent / 'outside_banner.json'
            outside.write_text('{}', encoding='utf-8')
            first_late = full_dir / f'{revival_late_summons.LATE_JP_BANNER_IDS[0]}.json'
            first_late.unlink()
            first_late.symlink_to(outside)
            with self.assertRaisesRegex(ValueError, 'escapes'):
                native_inputs._banner_source_targets(root, root.resolve())

            dangling_outside = root.parent / 'missing_outside_full'
            import shutil
            shutil.rmtree(full_dir)
            full_dir.symlink_to(dangling_outside)
            with self.assertRaisesRegex(ValueError, 'escapes'):
                native_inputs._banner_source_targets(root, root.resolve())


class NativeLabelPreparation(unittest.TestCase):
    setUp=harness.NativePreparation.setUp
    fixture=harness.NativePreparation.fixture
    source=harness.NativePreparation.source
    pointer=harness.NativePreparation.pointer
    assert_shared=harness.NativePreparation.assert_shared

    def saved(self,multiplier):
        data={}; economy.initialize(data); data['ios_economy']['settings']['multiplier']=multiplier
        self.config.state_file.parent.mkdir(parents=True,exist_ok=True)
        self.config.state_file.write_text(json.dumps(data))
        return data

    def reward(self,pack,table,column='dX6cor8j'):
        return master_rows(pack.lookup(pack.manifest['tables'][table.name]['path']),table.key)[0][1][column]

    def test_given_saved_policy_when_preparing_then_convert_five_masters_once_and_ignore_environment_edits(self):
        self.fixture(); self.saved(2)
        before=self.config.state_file.read_bytes()
        with patch.dict(os.environ,{'EXVIUS_LAPIS_MULTIPLIER':'999'}):
            report=prep.prepare_data(self.config)
        pack=prep.load_prepared(self.config)
        self.assertEqual(report['preparation']['economy']['source'],'campaign')
        for table in rules.ECONOMY_TABLES:
            if table.name=='F_RB_SS_MST':
                self.assertEqual(self.reward(pack,table,'dJ1g6p8h'),'50:1:40')
                self.assertEqual(self.reward(pack,table,'6Emk0agT'),'50:1:4')
            else: self.assertEqual(self.reward(pack,table),'50:1:40:100:1,20:1:3:100:1')
        with patch.dict(os.environ,{'EXVIUS_LAPIS_MULTIPLIER':'bad'}):
            self.assertTrue(prep.verify_data(self.config)['ok'])
            self.assertFalse(prep.prepare_data(self.config)['prepared_now'])
        self.assertEqual(self.config.state_file.read_bytes(),before); self.assert_shared()

    def test_given_unrelated_campaign_progress_when_verified_then_keep_prepared_settings_current_without_writes(self):
        self.fixture(); data=self.saved(5); prep.prepare_data(self.config)
        data['progress']={'unrelated':123}; self.config.state_file.write_text(json.dumps(data))
        before=self.config.state_file.read_bytes()
        with patch('pathlib.Path.mkdir',side_effect=AssertionError('query wrote')):
            self.assertTrue(prep.verify_data(self.config)['ok'])
        self.assertEqual(self.config.state_file.read_bytes(),before)

    def test_given_changed_saved_multiplier_when_prepared_again_then_rebuild_from_raw_rewards(self):
        self.fixture(); self.saved(5); prep.prepare_data(self.config); old=prep.load_prepared(self.config)
        self.saved(3); self.assertFalse(prep.verify_data(self.config)['ok'])
        self.assertEqual(prep.prepare_data(self.config)['generation'],2)
        new=prep.load_prepared(self.config); table=rules.ECONOMY_TABLES[0]
        self.assertTrue(self.reward(old,table).startswith('50:1:100:'))
        self.assertTrue(self.reward(new,table).startswith('50:1:60:'))
        self.assert_shared()

    def test_given_provisional_defaults_when_environment_changes_then_reprepare_without_initializing_campaign(self):
        self.fixture()
        with patch.dict(os.environ,{'EXVIUS_LAPIS_MULTIPLIER':'5'}): prep.prepare_data(self.config)
        with patch.dict(os.environ,{'EXVIUS_LAPIS_MULTIPLIER':'2'}):
            self.assertFalse(prep.verify_data(self.config)['ok'])
            report=prep.prepare_data(self.config)
        self.assertEqual(report['preparation']['economy']['source'],'provisional')
        self.assertEqual(report['generation'],2)
        self.assertFalse(self.config.state_file.exists())

    def test_given_corrupt_saved_settings_when_preparing_then_keep_save_and_snapshot_without_repair(self):
        self.fixture(); data=self.saved(5); prep.prepare_data(self.config); before=self.pointer().read_bytes()
        data['ios_economy']['settings']['multiplier']='bad'; self.config.state_file.write_text(json.dumps(data))
        saved=self.config.state_file.read_bytes()
        self.assertIn('economy',prep.verify_data(self.config)['error'])
        with self.assertRaisesRegex(ValueError,'economy'): prep.prepare_data(self.config)
        self.assertEqual(self.pointer().read_bytes(),before); self.assertEqual(self.config.state_file.read_bytes(),saved)

    def test_given_malformed_label_metadata_when_preparing_then_keep_current_snapshot_and_report_error(self):
        from ios_server import native_inputs
        self.fixture(); prep.prepare_data(self.config); before=self.pointer().read_bytes()
        metadata=self.root/'metadata'
        for name in native_inputs.DOCUMENTS:
            target=metadata/name; target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes((native_inputs.HERE/name).read_bytes())
        (metadata/'content/revival_bundles.json').write_text('[]')
        with patch.object(native_inputs,'HERE',metadata):
            with self.assertRaisesRegex(ValueError,'metadata'): prep.prepare_data(self.config)
            self.assertIn('metadata',prep.verify_data(self.config)['error'])
        self.assertEqual(self.pointer().read_bytes(),before)

    def core_snapshot(self):
        sources={table.name:(10,self.source(table).read_bytes()) for table in rules.CORE_TABLES}
        outputs,versions,changes=rules.build(sources,1,tables=rules.CORE_TABLES)
        records={name:{'path':str(self.source(next(t for t in rules.CORE_TABLES if t.name==name)).relative_to(self.config.data)),
            'version':10,'sha256':hashlib.sha256(raw).hexdigest()} for name,(_,raw) in sources.items()}
        manifest={'version':1,'scope':'core-native-tables','reference_commit':prep.REVIVAL_COMMIT,
            'source_root':str(self.config.data),'pipeline_version':1,'generation':1,'fingerprint':'a'*64,'sources':records,'tables':{}}
        for table in rules.CORE_TABLES:
            raw=outputs[table.name]
            manifest['tables'][table.name]={'path':table.path(versions[table.name]),'version':versions[table.name],
                'source_version':10,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                'md5':hashlib.md5(raw).hexdigest(),'changed_rows':changes[table.name]}
        prep._publish(self.config,manifest,outputs)

    def test_given_valid_core_snapshot_when_expanding_then_preserve_old_generation_and_advance_all_versions(self):
        self.fixture(); self.core_snapshot(); old=prep.load_prepared(self.config)
        self.assertEqual(len(old.files),7); self.assertFalse(prep.verify_data(self.config)['ok'])
        report=prep.prepare_data(self.config); new=prep.load_prepared(self.config)
        self.assertEqual((report['generation'],report['tables']),(2,364))
        for name,row in old.manifest['tables'].items():
            self.assertGreaterEqual(new.manifest['tables'][name]['version'],row['version'])
            self.assertEqual((old.directory/row['path']).read_bytes(),old.files[row['path']])
        self.assertGreater(new.manifest['tables'][rules.INDEX.name]['version'], old.manifest['tables'][rules.INDEX.name]['version'])

    def test_given_core_snapshot_and_missing_new_source_when_expanding_then_leave_old_pointer_available(self):
        self.fixture(); self.core_snapshot(); before=self.pointer().read_bytes()
        self.source(rules.ECONOMY_TABLES[0]).unlink()
        with self.assertRaisesRegex(ValueError,'Missing native'): prep.prepare_data(self.config)
        self.assertEqual(self.pointer().read_bytes(),before)
        self.assertEqual(len(prep.load_prepared(self.config).files),7)

    def _copy_banner_root(self, *, include_late=True):
        import revival_late_summons
        root = self.root / 'banners'
        root.mkdir(parents=True, exist_ok=True)
        for name in ('catalogue', 'community', 'named', 'authored', 'deals', 'standard'):
            payload = (
                {'banners': [{'id': '100', 'name': 'Deal Alpha', 'draws': 1}]}
                if name == 'deals'
                else {'banners': [{'id': '200', 'name': 'Named Alpha', 'draws': 1}]}
                if name == 'named'
                else {'banners': []}
            )
            (root / f'gacha_{name}.json').write_text(json.dumps(payload), encoding='utf-8')
        if include_late:
            full = root / 'summon' / 'full'
            full.mkdir(parents=True, exist_ok=True)
            for bid in revival_late_summons.LATE_JP_BANNER_IDS:
                (full / f'{bid}.json').write_text(
                    json.dumps({'id': bid, 'name': f'Late {bid}', 'draws': 1}),
                    encoding='utf-8',
                )
        return root

    def _copy_metadata_root(self, banner_root):
        from ios_server import native_inputs
        metadata = self.root / 'metadata'
        for name in native_inputs.DOCUMENTS:
            target = metadata / name
            target.parent.mkdir(parents=True, exist_ok=True)
            source_path = (banner_root / name) if name == 'gacha_deals.json' else (native_inputs.HERE / name)
            target.write_bytes(source_path.read_bytes())
        return metadata

    def test_given_verified_snapshot_when_inputs_match_or_drift_then_fast_path_and_fallback_match_oracle(self):
        import revival_late_summons
        import revival_summons
        import revival_update
        from ios_server import native_inputs, native_text

        self.fixture()
        banner_root = self._copy_banner_root(include_late=True)
        metadata_root = self._copy_metadata_root(banner_root)
        self.assertEqual(rules.PIPELINE_VERSION, 11)

        with patch.object(native_inputs, 'HERE', metadata_root), \
                patch.object(revival_summons, 'HERE', banner_root):
            collected = native_inputs.collect(self.config)
            native_manifest = {
                'version': 6,
                'pipeline_version': rules.PIPELINE_VERSION,
                'reference_commit': prep.REVIVAL_COMMIT,
                'source_root': str(self.config.data),
                'sources': collected[1],
                'preparation': collected[3],
                'fingerprint': collected[2],
            }
            # Fast-path hit skips SlimBannerLabelLoader.load and native_text.plan
            with patch.object(native_inputs.SlimBannerLabelLoader, 'load', side_effect=AssertionError('loaded banners')), \
                    patch.object(native_inputs, 'plan', side_effect=AssertionError('planned labels')):
                fast = native_inputs.inspect_against_snapshot(self.config, native_manifest)
            self.assertIsNone(fast.labels)
            self.assertEqual(fast.provenance, collected[1])
            self.assertEqual(fast.fingerprint, collected[2])
            self.assertEqual(fast.context, collected[3])
            self.assertIn('gacha_named.json', fast.provenance['documents'])
            first_bid = revival_late_summons.LATE_JP_BANNER_IDS[0]
            self.assertIn(f'summon/full/{first_bid}.json', fast.provenance['documents'])

            # Pre-v11 manifest bypasses fast-path and executes full validation
            old_manifest = dict(native_manifest, pipeline_version=10)
            with patch.object(native_inputs.SlimBannerLabelLoader, 'load', wraps=native_inputs.SlimBannerLabelLoader().load) as spy:
                legacy = native_inputs.inspect_against_snapshot(self.config, old_manifest)
            self.assertEqual(spy.call_count, 1)
            self.assertIsNotNone(legacy.labels)
            self.assertEqual(legacy.fingerprint, collected[2])

            # Custom injected loader bypasses fast-path
            class CustomLoader:
                def load(self):
                    return ()
            injected = native_inputs.inspect_against_snapshot(
                self.config, native_manifest, banner_loader=CustomLoader(),
            )
            self.assertIsNotNone(injected.labels)
            self.assertEqual(injected.context['labels']['banners'], 0)

            # Same-size restored-mtime edit to primary gacha_named.json falls back & detects change
            named_path = banner_root / 'gacha_named.json'
            st = named_path.stat()
            orig_named = named_path.read_text(encoding='utf-8')
            edited_named = orig_named.replace('Alpha', 'Betax')
            self.assertEqual(len(edited_named.encode('utf-8')), st.st_size)
            named_path.write_text(edited_named, encoding='utf-8')
            os.utime(named_path, ns=(st.st_atime_ns, st.st_mtime_ns))
            edited = native_inputs.inspect_against_snapshot(self.config, native_manifest)
            self.assertIsNotNone(edited.labels)
            self.assertNotEqual(edited.fingerprint, collected[2])
            self.assertEqual(edited.labels['F_TEXT_GACHA']['MST_GACHA_NAME_200'], ('Named Betax', True))
            named_path.write_text(orig_named, encoding='utf-8')

            # Same-size restored-mtime edit to supplemental summon/full/*.json falls back & detects change
            late_path = banner_root / 'summon' / 'full' / f'{first_bid}.json'
            lst = late_path.stat()
            orig_late = late_path.read_text(encoding='utf-8')
            edited_late = orig_late.replace(f'Late {first_bid}', f'Edit {first_bid}')
            self.assertEqual(len(edited_late.encode('utf-8')), lst.st_size)
            late_path.write_text(edited_late, encoding='utf-8')
            os.utime(late_path, ns=(lst.st_atime_ns, lst.st_mtime_ns))
            edited_supp = native_inputs.inspect_against_snapshot(self.config, native_manifest)
            self.assertIsNotNone(edited_supp.labels)
            self.assertNotEqual(edited_supp.fingerprint, collected[2])
            late_path.write_text(orig_late, encoding='utf-8')

            # Same-size edit to DOCUMENTS metadata file falls back & detects change
            bundle_path = metadata_root / 'content' / 'revival_bundles.json'
            bst = bundle_path.stat()
            orig_bundle = bundle_path.read_bytes()
            edited_bundle = orig_bundle.replace(b' ', b'\n', 1) if b' ' in orig_bundle else orig_bundle
            if edited_bundle != orig_bundle:
                self.assertEqual(len(edited_bundle), bst.st_size)
                bundle_path.write_bytes(edited_bundle)
                os.utime(bundle_path, ns=(bst.st_atime_ns, bst.st_mtime_ns))
                edited_doc = native_inputs.inspect_against_snapshot(self.config, native_manifest)
                self.assertIsNotNone(edited_doc.labels)
                self.assertNotEqual(
                    edited_doc.provenance['documents']['content/revival_bundles.json'],
                    collected[1]['documents']['content/revival_bundles.json'],
                )
                bundle_path.write_bytes(orig_bundle)

            # Malformed banner JSON falls back and raises ValueError/JSONDecodeError
            named_path.write_text('{broken', encoding='utf-8')
            with self.assertRaises(ValueError):
                native_inputs.inspect_against_snapshot(self.config, native_manifest)
            named_path.write_text(orig_named, encoding='utf-8')

            # Saved update-policy change (updated=False -> updated=True) falls back cleanly
            data = {}
            revival_update.initialize(data)
            self.config.state_file.parent.mkdir(parents=True, exist_ok=True)
            self.config.state_file.write_text(json.dumps(data), encoding='utf-8')
            with patch.object(native_inputs.SlimBannerLabelLoader, 'load', wraps=native_inputs.SlimBannerLabelLoader(updated=True).load) as upd_spy:
                upd_result = native_inputs.inspect_against_snapshot(self.config, native_manifest)
            self.assertEqual(upd_spy.call_count, 1)
            self.assertIsNotNone(upd_result.labels)
            self.assertIn('update', upd_result.context)
            self.assertNotEqual(upd_result.fingerprint, collected[2])


if __name__=='__main__': unittest.main()
