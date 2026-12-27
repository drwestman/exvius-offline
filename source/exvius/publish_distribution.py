"""Stage or publish the approved public source and release assets."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
REPO = 'Elvlin/exvius-offline'
STAGE = ROOT / 'source/build/distribution/repository'
SKIP = {'.git', '.gradle', '.idea', '.pytest_cache', '__pycache__', 'build', 'out', 'node_modules'}
PRIVATE_SUFFIXES = {'.jks', '.keystore', '.p12', '.pfx', '.pem', '.key', '.apk', '.zip', '.pyc'}
PUBLIC_SOURCE_FOLDERS = ('exvius', 'server', 'memorial', 'harness', 'docs', 'server_app')
NATIVE_SOURCE_SUFFIXES = {'.c', '.cc', '.cpp', '.cxx', '.h', '.hh', '.hpp', '.hxx', '.inc'}
NATIVE_BUILD_SUFFIXES = {'.so', '.a', '.o', '.obj', '.elf', '.dylib', '.dll'}
SENSITIVE = re.compile(rb'(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-proj-[A-Za-z0-9_-]{30,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)')


def run(*args, capture=False):
    result = subprocess.run(list(args), cwd=ROOT, capture_output=capture, text=True)
    if result.returncode:
        raise RuntimeError('Command failed: ' + ' '.join(args[:3]) + (': ' + result.stderr[:400] if capture else ''))
    return result.stdout if capture else ''


def public_source_entries():
    selected = []
    for folder in PUBLIC_SOURCE_FOLDERS:
        for source in sorted((ROOT / 'source' / folder).rglob('*')):
            relative = source.relative_to(ROOT)
            parts = {part.casefold() for part in relative.parts}
            if not source.is_file() or source.is_symlink() or parts & (SKIP | {'custom-engine', 'native-engine'}):
                continue
            if 'libgame' in source.name.casefold() or source.suffix.lower() in NATIVE_SOURCE_SUFFIXES | NATIVE_BUILD_SUFFIXES:
                continue
            if source.suffix.lower() in PRIVATE_SUFFIXES or source.name in {'.env', 'local.properties', 'key.properties'}:
                continue
            selected.append((source, relative))
    selected.append((ROOT / 'source/README.md', Path('source/README.md')))
    return selected


def copy_entries(stage, selected):
    for source, relative in selected:
        if source.stat().st_size >= 95 * 1024 * 1024:
            raise ValueError('Large file belongs in release assets: ' + str(relative))
        if source.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.jar'} and SENSITIVE.search(source.read_bytes()):
            raise ValueError('Possible private credential in: ' + str(relative))
    for source, relative in selected:
        target = stage / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def prepare_public_source(stage):
    stage = stage.resolve()
    main_releases = (ROOT / 'build/release/main').resolve()
    if stage == main_releases or not stage.is_relative_to(main_releases):
        raise ValueError('Public source staging must be inside a main release directory')
    if (stage / 'source').exists():
        raise ValueError('Public source staging already exists: ' + str(stage / 'source'))
    selected = public_source_entries()
    copy_entries(stage, selected)
    print(f'Prepared {len(selected)} public source files in {stage / "source"}.', flush=True)


def prepare():
    assert STAGE.resolve().is_relative_to((ROOT / 'source/build/distribution').resolve())
    STAGE.mkdir(parents=True, exist_ok=True)
    for folder in ('source', 'release', 'data'):
        target = STAGE / folder
        if target.exists():
            if target.resolve().parent != STAGE.resolve():
                raise ValueError('Unexpected staging directory: ' + str(target))
            shutil.rmtree(target)
    selected = public_source_entries()
    selected.extend((ROOT / path, Path(path)) for path in ('README.md', 'data/README.md', 'data/latest.json'))
    selected.extend((path, path.relative_to(ROOT)) for path in (ROOT / 'release').rglob('*') if path.is_file())
    copy_entries(STAGE, selected)
    (STAGE / '.gitignore').write_text('''/logs/
/tools/vendor/
/repository snapshots/
/source/build/
/source/out/
.gradle/
__pycache__/
*.pyc
*.apk
!/release/*.apk
*.zip
*.jks
*.keystore
*.part
.env
local.properties
''')
    print(f'Prepared {len(selected)} source and documentation files. Saves, logs, signing keys and build outputs excluded.', flush=True)


def publish(version, upload, allow_public=False):
    sys.path.insert(0, str(ROOT / 'tools/release'))
    from check_change_proof import require_release, file_hash
    manifest = ROOT / 'data/latest.json'
    revision = json.loads(manifest.read_bytes())['revision']
    stage = ROOT / 'build/release/main' / f'r{revision}'
    proof = require_release(stage / 'data/latest.json', 'main')
    if file_hash(manifest) != proof.digest or proof.app['version'] != version:
        raise ValueError('Main version or manifest differs from change proof')
    for name in ('app.json', f'notes-v{version}.md', proof.apk.name):
        if file_hash(ROOT / 'release' / name) != file_hash(stage / 'release' / name):
            raise ValueError('Main release file differs from change proof: ' + name)
    if upload:
        for asset in [*proof.added, proof.app]:
            local = ROOT / 'source/build/distribution/assets' / asset['url'].split('/')[-1]
            if file_hash(local) != asset['sha256'] or f'/v{version}/' not in asset['url']:
                raise ValueError('Main upload differs from change proof: ' + local.name)
    metadata = json.loads(run('gh', 'repo', 'view', REPO, '--json', 'isPrivate,url', capture=True))
    if not metadata['isPrivate'] and not allow_public:
        raise ValueError('Public publication requires the explicit --allow-public option.')
    prepare()
    if not (STAGE / '.git').is_dir():
        run('git', '-C', str(STAGE), 'init', '-b', 'main')
        run('git', '-C', str(STAGE), 'remote', 'add', 'origin', 'https://github.com/' + REPO + '.git')
    origin = run('git', '-C', str(STAGE), 'remote', 'get-url', 'origin', capture=True).strip()
    if origin != 'https://github.com/' + REPO + '.git':
        raise ValueError('Unexpected source snapshot repository')
    run('git', '-C', str(STAGE), 'config', 'user.name', 'Elvlin')
    run('git', '-C', str(STAGE), 'config', 'user.email', '74374870+Elvlin@users.noreply.github.com')
    run('git', '-C', str(STAGE), 'config', 'core.autocrlf', 'false')
    run('git', '-C', str(STAGE), 'add', 'README.md', '.gitignore', 'source', 'release', 'data')
    status = run('git', '-C', str(STAGE), 'diff', '--cached', '--name-only', capture=True)
    if status.strip():
        run('git', '-C', str(STAGE), 'commit', '-q', '-m', 'Publish Exvius Offline ' + version + ' preview source and downloads')
    run('git', '-C', str(STAGE), '-c', 'credential.https://github.com.helper=', '-c',
        'credential.https://github.com.helper=!gh auth git-credential', 'push', '-u', 'origin', 'main')
    run('gh', 'repo', 'edit', REPO, '--add-topic', 'ffbe', '--add-topic', 'offline',
        '--add-topic', 'preservation', '--add-topic', 'android', '--add-topic', 'fan-project')
    tag = 'v' + version
    release = subprocess.run(['gh', 'release', 'view', tag, '--repo', REPO, '--json', 'assets'],
                             capture_output=True, text=True)
    if release.returncode:
        run('gh', 'release', 'create', tag, '--repo', REPO, '--target', 'main', '--prerelease',
            '--title', 'Exvius Offline ' + tag + ' Preview', '--notes-file', str(ROOT / f'release/notes-v{version}.md'))
        assets = []
    else:
        assets = json.loads(release.stdout)['assets']
    if upload:
        present = {asset['name']: asset for asset in assets}
        directory = ROOT / 'source/build/distribution/assets'
        manifest = json.loads((ROOT / 'data/latest.json').read_text())
        paths = [directory / pack['url'].rsplit('/', 1)[-1] for pack in manifest['packs']
                 if '/v' + version + '/' in pack['url']]
        paths.append(directory / f'exvius-offline-v{version}.apk')
        missing = []
        for path in paths:
            if path.name in present:
                if present[path.name]['size'] != path.stat().st_size:
                    raise ValueError('Existing release asset differs: ' + path.name)
            else:
                missing.append(str(path))
        if missing:
            print(f'Uploading {len(missing)} release assets ({sum(Path(p).stat().st_size for p in missing) / 1e9:.2f} GB).', flush=True)
            run('gh', 'release', 'upload', tag, '--repo', REPO, *missing)
    print('Private preview: https://github.com/' + REPO, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--version', default='0.1.1')
    parser.add_argument('--upload', action='store_true')
    parser.add_argument('--stage-only', action='store_true')
    parser.add_argument('--source-only-output', type=Path, help='Stage only public source inside build/release/main.')
    parser.add_argument('--allow-public', action='store_true', help='Allow uploads to an already public repository. Does not change visibility.')
    args = parser.parse_args()
    if args.source_only_output:
        if args.upload or args.stage_only:
            parser.error('--source-only-output stages public source only')
        prepare_public_source(args.source_only_output)
    elif args.stage_only:
        prepare()
    else:
        publish(args.version, args.upload, args.allow_public)
