"""Set one field on matching rows of an encrypted client master table, leaving other lines byte-identical.

Usage: set_table_field.py <table.dat> <keyId> <whereField> <whereValue> <setField> <setValue> [--check]
"""
import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'source' / 'server'))
sys.path.insert(0, str(ROOT / 'tools' / 'vendor' / 'python'))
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
    data = base64.b64decode(body, validate=True)
    for mode in ('ecb', 'cbc'):
        cipher = modes.ECB() if mode == 'ecb' else modes.CBC(IV)
        try:
            dec = Cipher(algorithms.AES(key), cipher).decryptor()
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
    enc = Cipher(algorithms.AES(key), cipher).encryptor()
    return base64.b64encode(enc.update(body) + enc.finalize())


def main():
    table = Path(sys.argv[1])
    key = key16(sys.argv[2])
    where_field, where_value = sys.argv[3], sys.argv[4]
    set_field, set_value = sys.argv[5], sys.argv[6]
    check = '--check' in sys.argv
    output = bytearray()
    changed, seen = 0, 0
    for body, ending in split(table.read_bytes()):
        if body.strip():
            text, mode, layers = decrypt(body, key)
            rewritten = []
            for record in text.split('\n'):
                if not record.strip():
                    rewritten.append(record)
                    continue
                row = json.loads(record)
                if str(row.get(where_field)) == where_value and str(row.get(set_field)) != set_value:
                    row[set_field] = set_value
                    record = json.dumps(row, ensure_ascii=False, separators=(',', ':'))
                    changed += 1
                    seen += 1
                rewritten.append(record)
            new_text = '\n'.join(rewritten)
            if changed:
                body = encrypt(new_text, key, layers, mode)
        output.extend(body + (ending or b'\n'))
    print('%s: %d rows set %s=%s where %s=%s' % (table.name, changed, set_field, set_value, where_field, where_value))
    if changed and not check:
        table.write_bytes(bytes(output))
        print('written')


if __name__ == '__main__':
    main()
