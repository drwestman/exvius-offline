"""Append JSON rows to an encrypted client master table, leaving every existing line byte-identical.

Usage: append_table_rows.py <table.dat> <keyId> <identityField> <rows.json> [--check]
rows.json is a list of objects; a row is appended only when no existing row has the same
identity value, so the script is safe to re-run.
"""
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'source' / 'server'))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools' / 'vendor' / 'python'))
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes  # noqa: E402
from ffbe_crypto import IV, key16  # noqa: E402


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


def strip_padding(plain):
    layers = 0
    while plain:
        pad = plain[-1]
        if not 1 <= pad <= 16 or plain[-pad:] != bytes([pad]) * pad:
            break
        plain = plain[:-pad]
        layers += 1
        if layers > 4:
            raise ValueError('padding depth')
    return plain, layers


def decrypt(body, key):
    """Return (text, mode, layers). The client uses AES-ECB in some tables and AES-CBC in others."""
    data = base64.b64decode(body, validate=True)
    for mode in ('ecb', 'cbc'):
        cipher = modes.ECB() if mode == 'ecb' else modes.CBC(IV)
        try:
            dec = Cipher(algorithms.AES(key16(key)), cipher).decryptor()
            plain, layers = strip_padding(dec.update(data) + dec.finalize())
            text = plain.decode('utf-8')
            if layers and text.startswith('{'):
                return text, mode, layers
        except Exception:
            continue
    raise ValueError('line is neither readable ECB nor CBC')


def encrypt(text, key, layers, mode):
    body = text.encode('utf-8')
    for _ in range(layers):
        pad = 16 - len(body) % 16
        body += bytes([pad]) * pad
    cipher = modes.ECB() if mode == 'ecb' else modes.CBC(IV)
    enc = Cipher(algorithms.AES(key16(key)), cipher).encryptor()
    return base64.b64encode(enc.update(body) + enc.finalize())


def main():
    table = Path(sys.argv[1])
    key = sys.argv[2]
    identity = sys.argv[3]
    rows = json.loads(Path(sys.argv[4]).read_text(encoding='utf-8'))
    check = '--check' in sys.argv
    raw = table.read_bytes()
    lines = split(raw)
    seen, shapes = set(), set()
    for body, _ending in lines:
        if not body.strip():
            continue
        text, mode, layers = decrypt(body, key)
        shapes.add((mode, layers))
        for record in [r for r in text.split('\n') if r.strip()]:
            seen.add(str(json.loads(record).get(identity, '')))
    if len(shapes) != 1:
        raise SystemExit('mixed encodings %s' % sorted(shapes))
    mode, layers = shapes.pop()
    added = [r for r in rows if str(r.get(identity, '')) not in seen]
    output = bytearray(raw if raw.endswith(b'\n') else raw + b'\n')
    for row in added:
        output.extend(encrypt(json.dumps(row, ensure_ascii=False, separators=(',', ':')), key, layers, mode) + b'\n')
    print('%s: %d rows present (%s, padding %d), %d appended' % (table.name, len(seen), mode, layers, len(added)))
    for row in added:
        print('   ', row.get(identity), row.get('qtkvrS60', ''))
    if added and not check:
        table.write_bytes(bytes(output))
        print('written')


if __name__ == '__main__':
    main()
