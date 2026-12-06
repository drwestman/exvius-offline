"""Add the Material Shop rows to the client master/text tables and the engine copies.

Shop id 300 (unused: the exchange table only had 200), 16 products 300001-300016,
100 Lapis each, one material per row. Existing rows and every unrelated ciphertext
line stay byte-identical; new lines use the padding depth the active file already
demonstrates. Run with --check to validate without writing.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import sys

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'source' / 'server'))
from ffbe_crypto import aes_ecb_decrypt, key16  # noqa: E402

SHOP_ID = '300'
PRICE = '100'
MATERIALS = [
    ('360000000', 'Steal of the Light Sapphire'),
    ('360000300', 'Assault Ship Artillery (Blue Pearl)'),
    ('360000400', 'Shining Brave Force IV Crystal'),
    ('360000500', 'Dark Force Crystal I'),
    ('360001000', 'Scorching Fury Azure Pearl'),
    ('360001300', 'Thunder Clap Power Azure Pearl'),
    ('360001800', "Traitor's Senator Azure Pearl"),
    ('360001900', 'Sapphire of the Guardian of Dark Power'),
    ('360002200', "Sapphire of the Empire's Strongest Swordsman"),
    ('360002500', 'Sapphire of the Al Bhed Machina'),
    ('360002800', 'Sapphire of the Black Phoenix Blade'),
    ('360003100', 'Sapphire of the Warlord Who Claims Demonic Ancestry'),
    ('360003600', 'Sapphire of Intrigue in the City of Water'),
    ('360004300', 'Sapphire of the Monster in the Waterway'),
    ('360004700', 'Sapphire of the Dark Dragon Blade'),
    ('360005100', 'Sapphire of the Dreadful Impure King'),
]

TABLES = {
    'exchange': dict(
        source='data/client/files/mst/Ver25_5hYf3xv1.dat',
        overlay='data/overlay/mst/Ver25_5hYf3xv1.dat',
        decoded='data/mst_decoded/F_EXCHANGE_SHOP_ITEM_MST.ndjson',
        key='sg3fXED8', layout='per_row'),
    'names': dict(
        source='data/client/files/localized_texts/en/Ver2_r1ZLxyyg.dat',
        overlay='data/overlay/localized_texts/en/Ver2_r1ZLxyyg.dat',
        decoded='data/text_decoded/F_TEXT_EXCHANGE_SHOP_ITEM.ndjson',
        key='fT1SbKUm', layout='single'),
    'shopname': dict(
        source=None,
        overlay='data/overlay/localized_texts/en/Ver11_NYz5Oxm4.dat',
        decoded='data/text_decoded/F_TEXT_SHOP.ndjson',
        key='yBd5wOHp', layout='single'),
}


def split(raw):
    out = []
    for line in raw.splitlines(keepends=True):
        if line.endswith(b'\r\n'):
            out.append((line[:-2], b'\r\n'))
        elif line.endswith((b'\n', b'\r')):
            out.append((line[:-1], line[-1:]))
        else:
            out.append((line, b''))
    return out


def decrypt(body, key):
    plain = aes_ecb_decrypt(key16(key), base64.b64decode(body, validate=True))
    layers = 0
    while plain:
        pad = plain[-1]
        if not 1 <= pad <= 16 or plain[-pad:] != bytes([pad]) * pad:
            break
        plain = plain[:-pad]
        layers += 1
        if layers > 4:
            raise ValueError('Unsupported padding depth')
    if not layers:
        raise ValueError('Line carries no PKCS padding')
    return plain, layers


def encrypt(text, key, layers):
    body = text if isinstance(text, bytes) else text.encode('utf-8')
    for _ in range(layers):
        pad = 16 - len(body) % 16
        body += bytes([pad]) * pad
    enc = Cipher(algorithms.AES(key16(key)), modes.ECB()).encryptor()
    return base64.b64encode(enc.update(body) + enc.finalize())


def encrypted_lines(raw, key):
    rows = []
    for body, ending in split(raw):
        if body.strip():
            plain, layers = decrypt(body, key)
            rows.append((body, ending, plain, layers))
    return rows


def records(plain):
    return [line for line in plain.decode('utf-8').split('\n') if line]


def build_exchange_rows():
    rows = []
    for index, (item, name) in enumerate(MATERIALS, start=1):
        product = '%s%03d' % (SHOP_ID, index)
        row = {
            'wpM08VZ7': product,
            'KdJeEr65': SHOP_ID,
            '8f7mxN3j': PRICE,
            'G4L0YIB2': name,
            '4ubeU0nI': '2',
            '6uIYE15X': item,
            'Qy5EvcK1': '1',
        }
        rows.append(json.dumps(row, ensure_ascii=False, separators=(',', ':')))
    return rows


def build_name_rows():
    rows = []
    for index, (_item, name) in enumerate(MATERIALS, start=1):
        product = '%s%03d' % (SHOP_ID, index)
        rows.append('MST_EXCHANGESHOP_ITEM_NAME_%s^%s^%s' % (product, name, name))
    return rows


def build_shop_name_rows():
    return ['MST_SHOP_NAME_%s^Material Shop^Material Shop' % SHOP_ID]


def identity(kind, record):
    return json.loads(record)['wpM08VZ7'] if kind == 'exchange' else record.split('^', 1)[0]


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def apply_table(kind, new_records, check):
    entry = TABLES[kind]
    base = Path(ROOT / (entry['source'] or entry['overlay']))
    raw = base.read_bytes()
    lines = encrypted_lines(raw, entry['key'])
    if not lines:
        raise SystemExit('%s has no encrypted lines' % kind)
    depths = {row[3] for row in lines}
    if len(depths) != 1:
        raise SystemExit('%s mixes padding depths %s' % (kind, sorted(depths)))
    layers = depths.pop()
    if entry['layout'] == 'per_row':
        before = [row[2].decode('utf-8') for row in lines]
    else:
        before = []
        for row in lines:
            before.extend(records(row[2]))
    added = []
    for record in new_records:
        key = identity(kind, record)
        if any(identity(kind, old) == key for old in before):
            raise SystemExit('%s already has %s' % (kind, key))
        added.append((key, record))

    if entry['layout'] == 'per_row':
        output = bytearray()
        for body, ending, _plain, _layers in lines:
            output.extend(body + (ending or b'\n'))
        for _key, record in added:
            output.extend(encrypt(record, entry['key'], layers) + b'\n')
        patched = bytes(output)
        after = [decrypt(body, entry['key'])[0].decode('utf-8')
                 for body, _ending in split(patched) if body.strip()]
    else:
        # Text tables hold several encrypted chunks; append to the last one and keep
        # every earlier chunk byte-identical.
        output = bytearray()
        for index, (body, ending, _plain, _layers) in enumerate(lines):
            if index == len(lines) - 1:
                text = _plain
                for _key, record in added:
                    if not text.endswith(b'\n'):
                        text += b'\n'
                    text += record.encode('utf-8')
                body = encrypt(text, entry['key'], layers)
            output.extend(body + (ending or b'\n'))
        patched = bytes(output)
        after = []
        for body, _ending in split(patched):
            if body.strip():
                after.extend(records(decrypt(body, entry['key'])[0]))

    expected = before + [record for _key, record in added]
    if after != expected:
        raise SystemExit('%s round-trip differs: %d vs %d records' % (kind, len(after), len(expected)))
    print('%s: %d -> %d records, padding %d, %s' % (
        kind, len(before), len(after), layers,
        hashlib.sha256(patched).hexdigest()[:16]))
    if not check:
        write(Path(ROOT / entry['overlay']), patched)
        decoded_path = Path(ROOT / entry['decoded'])
        decoded = decoded_path.read_text(encoding='utf-8')
        if decoded and not decoded.endswith('\n'):
            decoded += '\n'
        for _key, record in added:
            decoded += record + '\n'
        write(decoded_path, decoded.encode('utf-8'))
    return after


def repair_exchange(check):
    """Rename the item id field on rows written with the wrong key (6uIE15X vs 6uIYE15X)."""
    entry = TABLES['exchange']
    path = Path(ROOT / entry['overlay'])
    lines = encrypted_lines(path.read_bytes(), entry['key'])
    wanted = {json.loads(record)['wpM08VZ7'] for record in build_exchange_rows()}
    output = bytearray()
    fixed = 0
    for body, ending, plain, layers in lines:
        record = plain.decode('utf-8')
        obj = json.loads(record)
        if obj.get('wpM08VZ7') in wanted and '6uIE15X' in obj:
            obj['6uIYE15X'] = obj.pop('6uIE15X')
            body = encrypt(json.dumps(obj, ensure_ascii=False, separators=(',', ':')), entry['key'], layers)
            fixed += 1
        output.extend(body + (ending or b'\n'))
    decoded_path = Path(ROOT / entry['decoded'])
    decoded = decoded_path.read_text(encoding='utf-8').splitlines()
    repaired = []
    for line in decoded:
        if not line.strip():
            continue
        obj = json.loads(line)
        if obj.get('wpM08VZ7') in wanted and '6uIE15X' in obj:
            obj['6uIYE15X'] = obj.pop('6uIE15X')
            line = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
        repaired.append(line)
    print('exchange repair: %d encrypted rows, %d decoded rows' % (fixed, len(repaired)))
    if not check:
        write(path, bytes(output))
        write(decoded_path, ('\n'.join(repaired) + '\n').encode('utf-8'))
    return fixed


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check', action='store_true', help='validate only, write nothing')
    ap.add_argument('--repair', action='store_true', help='fix the item field name on already-written rows')
    args = ap.parse_args()
    if args.repair:
        repair_exchange(args.check)
        print('done' + ('' if not args.check else ' (check only)'))
        return
    apply_table('exchange', build_exchange_rows(), args.check)
    apply_table('names', build_name_rows(), args.check)
    apply_table('shopname', build_shop_name_rows(), args.check)
    print('done' + ('' if not args.check else ' (check only)'))


if __name__ == '__main__':
    main()
