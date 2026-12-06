"""Rewrite one text row inside an encrypted client text table, keeping every other byte identical."""
import base64
import sys
from pathlib import Path

sys.path.insert(0, 'source/server')
from ffbe_crypto import aes_ecb_decrypt, key16  # noqa: E402
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes  # noqa: E402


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
            raise ValueError('padding depth')
    if not layers:
        raise ValueError('no padding')
    return plain, layers


def encrypt(text, key, layers):
    body = text.encode('utf-8')
    for _ in range(layers):
        pad = 16 - len(body) % 16
        body += bytes([pad]) * pad
    enc = Cipher(algorithms.AES(key16(key)), modes.ECB()).encryptor()
    return base64.b64encode(enc.update(body) + enc.finalize())


def main():
    path = Path(sys.argv[1])
    key = sys.argv[2]
    old = sys.argv[3]
    new = sys.argv[4]
    check = '--check' in sys.argv
    raw = path.read_bytes()
    output = bytearray()
    changed = 0
    for body, ending in split(raw):
        if body.strip():
            plain, layers = decrypt(body, key)
            text = plain.decode('utf-8')
            if old in text:
                text = text.replace(old, new)
                body = encrypt(text, key, layers)
                changed += 1
        output.extend(body + (ending or b'\n'))
    print('%s: %d chunk(s) rewritten, %d bytes -> %d bytes' % (path.name, changed, len(raw), len(output)))
    if changed and not check:
        path.write_bytes(bytes(output))
        print('written')


if __name__ == '__main__':
    main()
