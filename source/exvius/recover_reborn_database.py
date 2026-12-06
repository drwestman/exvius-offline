"""Stream the explicitly approved Reborn solid block; retain only its SQLite DB."""
from __future__ import annotations

import hashlib
import json
import lzma
from pathlib import Path
import re
import sqlite3
import time
import urllib.request
import zlib

from read_7z_header import read_header

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'Japan content/Season 5/web-sources/battles/followup'
DESTINATION = EVIDENCE / 'reborn-ffbe-data.db'
PARTIAL = EVIDENCE / 'reborn-ffbe-data.db.partial'
PROGRESS = EVIDENCE / 'reborn-extraction-progress.json'
SOURCE = 'https://drive.google.com/file/d/1DCw_qFpe03-rCnMiKMWAS5EV56XYO-GA/view?usp=drive_link'
DOWNLOAD = 'https://drive.usercontent.google.com/download?id=1DCw_qFpe03-rCnMiKMWAS5EV56XYO-GA&export=download&confirm=t'


def main():
    if DESTINATION.exists() or PARTIAL.exists():
        raise SystemExit('Database or partial already exists; inspect saved progress before resuming.')
    header_path = EVIDENCE / 'reborn-assets.decoded-header.bin'
    header = header_path.read_bytes()
    assert hashlib.sha256(header).hexdigest() == '6eaa80f3234d82f2fc9798ed5376c4e606ccdb658f2e3802c9ba8548a95a4d6a'
    metadata = read_header(header)
    entries = [entry for entry in metadata['files'] if entry['name'] == 'assets/static_data/ffbe-data.db']
    assert len(entries) == 1
    member = entries[0]
    folder = metadata['folders'][member['folder']]
    assert folder['packed_count'] == 1 and len(folder['coders']) == 1
    coder = folder['coders'][0]
    assert coder['method'] == '21'
    assert folder['packed_size'] == 2543642070 and member['size'] == 78180352
    assert member['crc32'] is not None, 'Require the archived member CRC before retaining its body'
    codec = getattr(lzma, '_decode_filter_properties')(lzma.FILTER_LZMA2, bytes.fromhex(coder['properties']))
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=[codec])
    member_start = member['unpacked_offset']
    member_end = member_start + member['size']
    packed_start = folder['packed_offset']
    packed_end = packed_start + folder['packed_size'] - 1
    state = {
        'status': 'starting_approved_stream',
        'approval': 'User explicitly approved streamed extraction, up to about2.54GB network; save only database.',
        'source': SOURCE,
        'archive_member': member['name'],
        'destination': DESTINATION.relative_to(ROOT).as_posix(),
        'member_expected_bytes': member['size'],
        'member_expected_crc32': member['crc32'],
        'network_byte_cap': folder['packed_size'],
        'network_bytes_read': 0,
        'uncompressed_bytes_processed': 0,
        'database_bytes_written': 0,
        'full_archive_saved': False,
        'other_unpacked_assets_saved': False,
        'active_integration': False,
        'automatic_network_retries': 0,
    }
    def checkpoint():
        PROGRESS.write_text(json.dumps(state, indent=2) + '\n', encoding='utf-8')

    checkpoint()
    request = urllib.request.Request(DOWNLOAD, headers={
        'Range': f'bytes={packed_start}-{packed_end}',
        'User-Agent': 'Mozilla/5.0',
    })
    last_message = time.monotonic()
    database_crc = 0
    digest = hashlib.sha256()
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            content_range = response.headers.get('Content-Range', '')
            match = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', content_range)
            if response.status != 206 or not match or int(match[1]) != packed_start or int(match[2]) != packed_end:
                raise RuntimeError(f'Unexpected range response: HTTP{response.status}, {content_range!r}')
            if int(match[3]) != 5153779360:
                raise RuntimeError('Archive total size changed; refusing stale metadata')
            state['status'] = 'streaming_approved_solid_block'
            checkpoint()
            print(f"Archive member CRC available: {member['crc32']:08x}; streaming capped at {folder['packed_size']} bytes", flush=True)
            with PARTIAL.open('xb') as output:
                while state['uncompressed_bytes_processed'] < member_end:
                    if decoder.needs_input:
                        remaining = folder['packed_size'] - state['network_bytes_read']
                        if remaining <= 0:
                            raise RuntimeError('Packed block ended before complete database extraction')
                        chunk = response.read(min(1024 * 1024, remaining))
                        if not chunk:
                            raise RuntimeError('Network stream ended early; no automatic multi-GB retry')
                        state['network_bytes_read'] += len(chunk)
                    else:
                        chunk = b''
                    unpacked = decoder.decompress(chunk, max_length=4 * 1024 * 1024)
                    position = state['uncompressed_bytes_processed']
                    if position + len(unpacked) > member_start:
                        left = max(0, member_start - position)
                        right = min(len(unpacked), member_end - position)
                        selected = unpacked[left:right]
                        output.write(selected)
                        digest.update(selected)
                        database_crc = zlib.crc32(selected, database_crc)
                        state['database_bytes_written'] += len(selected)
                    state['uncompressed_bytes_processed'] += len(unpacked)
                    if decoder.eof and state['uncompressed_bytes_processed'] < member_end:
                        raise RuntimeError('LZMA stream ended before database member')
                    if time.monotonic() - last_message >= 30:
                        checkpoint()
                        print(f"Wire {state['network_bytes_read'] / 1e9:.3f} GB; decoded/discarded prefix {state['uncompressed_bytes_processed'] / 1e9:.3f} GB; DB saved {state['database_bytes_written'] / 1e6:.1f} MB", flush=True)
                        last_message = time.monotonic()
        if state['database_bytes_written'] != member['size'] or PARTIAL.stat().st_size != member['size']:
            raise RuntimeError('Extracted member size does not match archive')
        if database_crc != member['crc32']:
            raise RuntimeError(f'Database CRC mismatch: {database_crc:08x} != {member["crc32"]:08x}')
        with PARTIAL.open('rb') as stream:
            if stream.read(16) != b'SQLite format 3\x00':
                raise RuntimeError('Recovered member is not a SQLite database')
        PARTIAL.replace(DESTINATION)
        uri = DESTINATION.resolve().as_uri() + '?mode=ro&immutable=1'
        with sqlite3.connect(uri, uri=True) as database:
            check = database.execute('PRAGMA quick_check(1)').fetchone()[0]
            if check != 'ok':
                raise RuntimeError(f'SQLite integrity result: {check}')
            table_names = [row[0] for row in database.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        state.update({
            'status': 'database_extracted_and_integrity_checked',
            'member_actual_crc32': database_crc,
            'member_sha256': digest.hexdigest(),
            'sqlite_quick_check': check,
            'table_count': len(table_names),
            'monster_related_table_names': [name for name in table_names if 'monster' in name.lower()],
            'unrelated_prefix_bytes_retained': 0,
            'target_enemy_rows_checked': False,
        })
        checkpoint()
        print(json.dumps(state, indent=2), flush=True)
    except BaseException as error:
        state['status'] = 'extraction_failed_or_interrupted'
        state['error'] = f'{type(error).__name__}: {error}'
        state['partial_path'] = PARTIAL.relative_to(ROOT).as_posix() if PARTIAL.exists() else None
        checkpoint()
        raise


if __name__ == '__main__':
    main()
