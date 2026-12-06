"""Build the complete static data download from the same sources as the native cache installer."""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[2]
CONTENT = {'mst', 'en', 'common_lang', 'localized_texts', 'homeMarquee'}
ASSETS = 'https://github.com/Elvlin/exvius-offline/releases/download'
RULES_ASSETS = ('gacha_named.json', 'content/field_treasures.json')


def client_assets(output, tag, rules_apk=None):
    """Pack original APK resources for Android's standard resource loader."""
    approved_rules = []
    if rules_apk:
        # Snapshot first so the accepted external archive can also be the input.
        with zipfile.ZipFile(rules_apk) as approved:
            for entry in approved.infolist():
                if not entry.filename.startswith('assets/rules/') or entry.is_dir():
                    continue
                if Path(entry.filename).name in {'native_content.zip', 'native_content.json',
                                                 'save_profile.json', 'testsave.json'}:
                    raise ValueError('Private fixture or embedded repair archive in approved rules')
                body = approved.read(entry.filename)
                approved_rules.append((entry, body))
        if not approved_rules:
            raise ValueError('The prepared main client has no approved rules to move into the data pack')
    output.mkdir(parents=True, exist_ok=True)
    source = ROOT / 'repository snapshots/FFBE-Global-v9.0.0-original.apk'
    archive_path = output / 'game-assets.apk'
    ignored = {'audience_network.dex', 'helpshift', 'hs__data', 'api_key.txt', 'sdkbox_config.json'}
    count = 0
    with zipfile.ZipFile(source) as original, zipfile.ZipFile(archive_path, 'w') as archive:
        for entry in sorted(original.infolist(), key=lambda row: row.filename):
            name = entry.filename
            if not name.startswith('assets/') or entry.is_dir() or name.split('/')[1] in ignored:
                continue
            overlay = ROOT / 'data/apk_overlay' / name
            body = overlay.read_bytes() if overlay.is_file() else original.read(name)
            info = zipfile.ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
            info.compress_type = entry.compress_type
            archive.writestr(info, body)
            count += 1
        # The downloaded archive is mounted by GameAssets on the same Android
        # AssetManager that native FileUtils uses for ordinary APK assets.
        for relative in (() if rules_apk else RULES_ASSETS):
            source_rule = ROOT / 'source/server' / relative
            if not source_rule.is_file():
                continue
            name = 'assets/rules/' + relative
            if name in archive.namelist():
                raise ValueError('Rules asset unexpectedly exists in original APK: ' + name)
            info = zipfile.ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, source_rule.read_bytes())
            count += 1
        for entry, body in approved_rules:
            archive.writestr(entry, body)
            count += 1
    target = output / 'exvius-client-assets.zip'
    with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_STORED) as pack:
        pack.write(archive_path, 'static/client/game-assets.apk')
    row = {'id': 'client-assets', 'url': ASSETS + '/' + tag + '/' + target.name,
           'size': target.stat().st_size, 'unpackedSize': archive_path.stat().st_size,
           'sha256': sha256(target)}
    return row, count


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def inputs():
    files = {}
    # Keep the established precedence: preserved originals override recovered
    # files, and accepted repairs override both. Never include a player save.
    for folder in ('memorial_fill', 'client/files', 'overlay'):
        base = ROOT / 'data' / folder
        for path in sorted(base.rglob('*')):
            if path.is_file() and not path.is_symlink():
                relative = path.relative_to(base)
                if relative.parts[0] in CONTENT:
                    files['native/' + relative.as_posix()] = path
        print('   listed data/%s: %d files so far' % (folder, len(files)), flush=True)
    for folder in ('mst_decoded', 'text_decoded', 'prepared_tables', 'cpk_extract', 'gacha_community/art'):
        base = ROOT / 'data' / folder
        for path in sorted(base.rglob('*')):
            if path.is_file() and not path.is_symlink():
                files['static/' + path.relative_to(ROOT / 'data').as_posix()] = path
        print('   listed data/%s: %d files so far' % (folder, len(files)), flush=True)
    rewards = ROOT / 'source/server/content/omitted_global_mission_rewards.json'
    if rewards.is_file():
        files['static/mst_decoded/omitted_global_mission_rewards.json'] = rewards
    version_source = ROOT / 'data/overlay/shared_prefs/gamedata.xml'
    if not version_source.is_file():
        version_source = ROOT / 'data/client/shared_prefs/gamedata.xml'
    version_root = ET.parse(version_source).getroot()
    clean = ET.Element('map')
    registry = {}
    for row in version_root:
        name = row.get('name', '')
        if name.startswith('keyF_'):
            if row.tag != 'string':
                raise ValueError('Unexpected native resource version type: ' + name)
            registry[name] = row.text or ''
            ET.SubElement(clean, 'string', {'name': name}).text = row.text
    files['static/client/shared_prefs/gamedata.xml'] = ET.tostring(clean, encoding='utf-8', xml_declaration=True)
    files['metadata/registry.json'] = json.dumps(registry, sort_keys=True).encode()
    from native_master_index import (COMPLEX_SCHEMAS, SCHEMAS, build_index,
                                     client_manifest, validate_release_indexes)
    print('   building game table indexes...', flush=True)
    for info in client_manifest(ROOT / 'repository snapshots/FFBE-Global-v9.0.0-original.apk').values():
        if info['table'] not in SCHEMAS and info['table'] not in COMPLEX_SCHEMAS:
            continue
        version = registry.get('key' + info['table'])
        name = 'native/mst/Ver' + str(version) + '_' + info['token'] + '.dat'
        if name in files:
            source = files[name]
            raw = source.read_bytes() if isinstance(source, Path) else source
            files['native/mst/' + info['token'] + '.i'] = build_index(info['table'], raw, info['key'], version)
    print('   checking game table indexes...', flush=True)
    validate_release_indexes(files, ROOT, registry)
    print('   data folder listed: %d files' % len(files), flush=True)
    return files


def build(output, tag, revision, limit, rules_apk=None):
    output.mkdir(parents=True, exist_ok=True)
    files = inputs()
    manifest = {'schema': 1, 'revision': revision, 'version': '2026.10.30.' + str(revision),
                'minAppVersionCode': 9001, 'packs': []}
    archive = None
    raw = 0
    number = 0

    def finish():
        archive.close()
        size = target.stat().st_size
        if size >= 2 * 1024 ** 3:
            raise ValueError('GitHub release file exceeds its size limit: ' + target.name)
        manifest['packs'].append({'id': 'data-' + str(number).zfill(3),
            'url': ASSETS + '/' + tag + '/' + target.name,
            'size': size, 'unpackedSize': raw, 'sha256': sha256(target)})
        print(f'Finished {target.name}: {size / 1e6:.1f} MB, expanded {raw / 1e6:.1f} MB', flush=True)

    # Put runtime tables and version metadata first, followed by native assets.
    ordered = sorted(files, key=lambda key: (key.startswith('native/'), key))
    for name in ordered:
        source = files[name]
        size = source.stat().st_size if isinstance(source, Path) else len(source)
        if size > limit - 4 * 1024 * 1024:
            raise ValueError('A single resource exceeds the pack size: ' + name)
        if archive is None or raw + size > limit - 4 * 1024 * 1024:
            if archive is not None:
                finish()
            number += 1
            target = output / f'exvius-data-{number:03}.zip'
            archive = zipfile.ZipFile(target, 'w', allowZip64=True)
            raw = 0
        info = zipfile.ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED if name.endswith(('.json', '.ndjson', '.xml', '.csv', '.txt')) else zipfile.ZIP_STORED
        info.external_attr = 0o100644 << 16
        with archive.open(info, 'w', force_zip64=True) as destination:
            if isinstance(source, Path):
                with source.open('rb') as stream:
                    for block in iter(lambda: stream.read(1024 * 1024), b''):
                        destination.write(block)
            else:
                destination.write(source)
        raw += size
    if archive is not None:
        finish()
    asset_pack, _ = client_assets(output, tag, rules_apk)
    manifest['packs'].insert(0, asset_pack)
    manifest['minAppVersionCode'] = 9002
    manifest['downloadBytes'] = sum(p['size'] for p in manifest['packs'])
    manifest['installedBytes'] = sum(p['unpackedSize'] for p in manifest['packs'])
    manifest['files'] = len(files) + 1
    destination = ROOT / 'data/latest.json'
    destination.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(f'Complete: {len(files)} files, {len(manifest["packs"])} parts, {manifest["downloadBytes"] / 1e9:.2f} GB', flush=True)
    return manifest


def add_client_assets(output, tag, revision, rules_apk=None):
    """Add the small resource pack without rebuilding unchanged 14 GB parts."""
    path = ROOT / 'data/latest.json'
    manifest = json.loads(path.read_text(encoding='utf-8'))
    row, count = client_assets(output, tag, rules_apk)
    manifest['packs'] = [row] + [p for p in manifest['packs'] if p['id'] != row['id']]
    manifest.update(revision=revision, version='2026.10.30.' + str(revision), minAppVersionCode=9002)
    manifest['downloadBytes'] = sum(p['size'] for p in manifest['packs'])
    manifest['installedBytes'] = sum(p['unpackedSize'] for p in manifest['packs'])
    manifest['files'] = 0
    for pack in manifest['packs']:
        with zipfile.ZipFile(output / pack['url'].rsplit('/', 1)[-1]) as archive:
            manifest['files'] += len(archive.infolist())
    path.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(f'Added {count} original APK resources: {row["size"] / 1e6:.1f} MB. Existing data parts reused.', flush=True)
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT / 'source/build/distribution/assets')
    parser.add_argument('--tag', default='v0.1.0')
    parser.add_argument('--revision', type=int, default=1)
    parser.add_argument('--pack-mib', type=int, default=1400)
    parser.add_argument('--add-client-assets', action='store_true')
    parser.add_argument('--rules-apk', type=Path,
                        help='Matching approved rules archive to deliver as downloaded data, never inside the app APK.')
    args = parser.parse_args()
    if (ROOT / 'custom-engine/src/edits/ds_tables.cpp').is_file() and args.rules_apk is None:
        parser.error('The native main build requires --rules-apk with its complete approved rules archive.')
    if args.add_client_assets:
        add_client_assets(args.output, args.tag, args.revision, args.rules_apk)
    else:
        build(args.output, args.tag, args.revision, args.pack_mib * 1024 * 1024, args.rules_apk)
