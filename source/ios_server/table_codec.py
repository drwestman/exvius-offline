"""Pure native table codecs: CBC/ECB JSON masters and ECB localized text records.

Wire facts follow the pinned revival ios_tables/ios_texts implementations.
Preserve each source line's padding shape and emit LF between encrypted lines.
"""
import base64
import codecs
import copy
from dataclasses import dataclass
import json
from typing import Protocol

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from ffbe_crypto import IV, _raw_cbc, cbc_decrypt, cbc_encrypt, key16


@dataclass(frozen=True)
class CipherRowSpan:
    line: str
    offset: int
    length: int


class MasterRowDecoder(Protocol):
    def iter_rows(self, raw, key, *, mode='cbc'):
        ...


class MasterPayloadReader(Protocol):
    """Read-only native table payload contract without ciphertext synthesis."""

    def iter_master_payloads(self, raw, key, *, mode='cbc', row_decoder=None):
        ...

    def read_text_records(self, raw, key):
        ...


def _first_nonempty_bytes(raw):
    start = 0
    n = len(raw)
    while start < n:
        nl = raw.find(b'\n', start)
        cr = raw.find(b'\r', start)
        if nl == -1:
            end = cr if cr != -1 else n
        elif cr == -1:
            end = nl
        else:
            end = min(nl, cr)
        line = bytes(raw[start:end]).strip()
        if line:
            return line
        start = end + 1
    return b''


def _is_plaintext_master(raw):
    return _first_nonempty_bytes(raw).startswith(b'{')


def _encrypt_master_row(row, key, mode, double):
    plain = json.dumps(row, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    if mode == 'cbc':
        return cbc_encrypt(key16(key), plain, double_pad=double)
    return base64.b64encode(_ecb(key, _pad(plain, 2 if double else 1), True)).decode('ascii')


def _iter_plaintext_master_dicts(raw):
    found = False
    text = raw.decode('utf-8') if isinstance(raw, bytes) else bytes(raw).decode('utf-8')
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        row = json.loads(stripped)
        if not isinstance(row, dict):
            raise ValueError('Native master row must be a JSON object.')
        found = True
        yield row
    if not found:
        raise ValueError('Native master table has no rows.')


def _iter_plaintext_master_rows(raw, key, mode):
    double = mode == 'cbc'
    for row in _iter_plaintext_master_dicts(raw):
        yield _encrypt_master_row(row, key, mode, double), row, double


class SerialMasterRowDecoder:
    """Reference per-record master decoder used as the parity oracle."""

    def iter_rows(self, raw, key, *, mode='cbc'):
        if mode not in ('cbc', 'ecb'):
            raise ValueError('Unsupported native master cipher.')
        if _is_plaintext_master(raw):
            yield from _iter_plaintext_master_rows(raw, key, mode)
            return
        k16 = key16(key)
        found = False
        for line in _master_lines(raw):
            stripped = line.strip()
            if not stripped:
                continue
            cipher_bytes = base64.b64decode(stripped, validate=True)
            if mode == 'cbc':
                plain = cbc_decrypt(k16, stripped)
            else:
                plain = _ecb(key, cipher_bytes)
                pad = plain[-1] if plain else 0
                if not 1 <= pad <= 16 or plain[-pad:] != bytes([pad]) * pad:
                    raise ValueError('Invalid native master padding.')
                plain = plain[:-pad]
            pad = plain[-1] if plain else 0
            double = 1 <= pad <= 16 and plain[-pad:] == bytes([pad]) * pad
            row = json.loads(plain[:-pad] if double else plain)
            if not isinstance(row, dict):
                raise ValueError('Native master row must be a JSON object.')
            found = True
            yield stripped, row, double
        if not found:
            raise ValueError('Native master table has no rows.')


_IV_INT = int.from_bytes(IV, 'big')


class BatchedMasterRowDecoder:
    """Bounded batch master decoder reusing one cipher context per batch."""

    def __init__(self, batch_bytes=64 * 1024):
        if batch_bytes < 16:
            raise ValueError('Batch size must be at least one AES block.')
        self.batch_bytes = batch_bytes

    def iter_rows(self, raw, key, *, mode='cbc'):
        if mode not in ('cbc', 'ecb'):
            raise ValueError('Unsupported native master cipher.')
        if _is_plaintext_master(raw):
            yield from _iter_plaintext_master_rows(raw, key, mode)
            return
        k16 = key16(key)
        found = False
        spans = []
        chunks = []
        batch_size = 0

        def flush():
            nonlocal found
            data = b''.join(chunks)
            plain_buf = _raw_cbc(True, k16, data) if mode == 'cbc' else _ecb_raw(k16, data)
            for index, span in enumerate(spans):
                end = span.offset + span.length
                if mode == 'cbc' and index > 0:
                    first16 = (
                        int.from_bytes(plain_buf[span.offset:span.offset + 16], 'big')
                        ^ int.from_bytes(data[span.offset - 16:span.offset], 'big')
                        ^ _IV_INT
                    ).to_bytes(16, 'big')
                    plain = first16 if span.length == 16 else first16 + plain_buf[span.offset + 16:end]
                else:
                    plain = plain_buf[span.offset:end]
                pad = plain[-1] if plain else 0
                if not 1 <= pad <= 16 or plain[-pad:] != bytes([pad]) * pad:
                    raise ValueError('Invalid native master padding.')
                plain = plain[:-pad]
                inner_pad = plain[-1] if plain else 0
                double = 1 <= inner_pad <= 16 and plain[-inner_pad:] == bytes([inner_pad]) * inner_pad
                row = json.loads(plain[:-inner_pad] if double else plain)
                if not isinstance(row, dict):
                    raise ValueError('Native master row must be a JSON object.')
                found = True
                yield span.line, row, double

        for line in _master_lines(raw):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                chunk = base64.b64decode(stripped, validate=True)
                if not chunk or len(chunk) % 16:
                    raise ValueError(f'ciphertext not 16-byte aligned (len={len(chunk)})')
            except Exception:
                if spans:
                    yield from flush()
                raise
            if spans and batch_size + len(chunk) > self.batch_bytes:
                yield from flush()
                spans.clear()
                chunks.clear()
                batch_size = 0
            spans.append(CipherRowSpan(stripped, batch_size, len(chunk)))
            chunks.append(chunk)
            batch_size += len(chunk)
            if batch_size >= self.batch_bytes:
                yield from flush()
                spans.clear()
                chunks.clear()
                batch_size = 0
        if spans:
            yield from flush()
        if not found:
            raise ValueError('Native master table has no rows.')


_DEFAULT_DECODER = BatchedMasterRowDecoder()


def master_rows(raw, key, *, mode='cbc', row_decoder=None):
    """Return an eager list for callers that need decoded records."""
    return list(_master_rows(raw, key, mode=mode, row_decoder=row_decoder))


def iter_master_payloads(raw, key, *, mode='cbc', row_decoder=None):
    """Yield decoded master row dicts without re-encrypting plaintext inputs."""
    if mode not in ('cbc', 'ecb'):
        raise ValueError('Unsupported native master cipher.')
    if _is_plaintext_master(raw):
        yield from _iter_plaintext_master_dicts(raw)
        return
    for _, row, _ in _master_rows(raw, key, mode=mode, row_decoder=row_decoder):
        yield row


def _master_lines(raw, *, encoding='ascii'):
    """Decode bounded chunks, retaining only fragments of an unfinished record."""
    decoder = codecs.getincrementaldecoder(encoding)('strict')
    fragments = []
    for offset in range(0, len(raw), 64 * 1024):
        chunk = decoder.decode(raw[offset:offset + 64 * 1024], final=offset + 64 * 1024 >= len(raw))
        # Keep str.splitlines' line separators, including CR-only sources. A
        # CR/LF split across chunks adds a blank line, ignored by the reader.
        for line in chunk.splitlines(keepends=True):
            if not line.endswith(('\n', '\r', '\v', '\f', '\x1c', '\x1d', '\x1e')):
                fragments.append(line)
                continue
            if fragments:
                fragments.append(line)
                line = ''.join(fragments)
                fragments.clear()
            yield line
    if fragments:
        yield ''.join(fragments)


def _master_rows(raw, key, *, mode, row_decoder=None):
    """Share all validation rules without retaining the decoded table."""
    decoder = _DEFAULT_DECODER if row_decoder is None else row_decoder
    return decoder.iter_rows(raw, key, mode=mode)


def validate_master(raw, key, *, mode='cbc', row_decoder=None):
    """Check every record eagerly without retaining the decoded table."""
    for _ in _master_rows(raw, key, mode=mode, row_decoder=row_decoder):
        pass


def patch_master(raw, key, transform, *, mode='cbc', row_decoder=None):
    out, changed = [], 0
    for line, row, double in master_rows(raw, key, mode=mode, row_decoder=row_decoder):
        result = transform(copy.deepcopy(row))
        if result != row:
            changed += 1
            if result is None:
                continue
            line = _encrypt_master_row(result, key, mode, double)
        out.append(line)
    return ('\n'.join(out) + '\n').encode('ascii'), changed


def normalize_master(raw, key, *, mode='cbc', row_decoder=None):
    """Validate a passthrough table and normalize outer lines without copying rows."""
    return ('\n'.join(line for line, _, _ in _master_rows(raw, key, mode=mode, row_decoder=row_decoder)) + '\n').encode('ascii')


def append_master(raw, key, additions, *, mode='cbc', row_decoder=None):
    """Append records using the source table's registered cipher and padding shape."""
    rows = master_rows(raw, key, mode=mode, row_decoder=row_decoder)
    lines = [line for line, _, _ in rows]
    double = rows[0][2]
    for row in additions:
        lines.append(_encrypt_master_row(row, key, mode, double))
    return ('\n'.join(lines) + '\n').encode('ascii')


def build_checksum_row(template, id_column, identity, updates):
    """Clone a checksum table row schema with zeroed numeric fields and updates applied."""
    row = {}
    for key, value in template.items():
        if key == 'source':
            continue
        if isinstance(value, str) and value.isascii() and value.isdigit():
            row[key] = '0'
        elif value == '':
            row[key] = ''
        else:
            row[key] = '0'
    row[id_column] = str(identity)
    for key, value in updates.items():
        row[key] = str(value)
    return row


def _ecb_raw(k16, data, encrypt=False):
    cipher = Cipher(algorithms.AES(k16), modes.ECB())
    op = cipher.encryptor() if encrypt else cipher.decryptor()
    return op.update(data) + op.finalize()


def _ecb(key, data, encrypt=False):
    return _ecb_raw(key16(key), data, encrypt=encrypt)


def _pad(data, layers):
    for _ in range(layers):
        n = 16 - len(data) % 16
        data += bytes([n]) * n
    return data


def _validate_text_records(records):
    if not records:
        raise ValueError('Invalid native text record.')
    for record in records:
        if record.find('^') <= 0:
            raise ValueError('Invalid native text record.')
    return records


def _iter_encrypted_text_lines(raw, key):
    found = False
    for line in raw.decode('ascii').splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        plain = _ecb(key, base64.b64decode(stripped, validate=True))
        layers = 0
        while plain and 1 <= plain[-1] <= 16 and plain[-plain[-1]:] == bytes([plain[-1]]) * plain[-1]:
            plain = plain[:-plain[-1]]
            layers += 1
        if layers not in (1, 2):
            raise ValueError('Unsupported native text padding.')
        records = _validate_text_records(plain.decode('utf-8').splitlines())
        found = True
        yield stripped, records, layers
    if not found:
        raise ValueError('Native text table has no records.')


def _iter_encrypted_text_records(raw, key):
    for _, records, _ in _iter_encrypted_text_lines(raw, key):
        yield from records


def read_text_records(raw, key):
    """Yield decoded caret-delimited text records without re-encrypting plaintext inputs."""
    first = _first_nonempty_bytes(raw)
    if not first:
        raise ValueError('Native text table has no records.')
    if b'^' in first:
        records = _validate_text_records([line for line in raw.decode('utf-8').splitlines() if line.strip()])
        return iter(records)
    return _iter_encrypted_text_records(raw, key)


def text_lines(raw, key):
    first = _first_nonempty_bytes(raw)
    if not first:
        raise ValueError('Native text table has no records.')
    if b'^' in first:
        records = _validate_text_records([line for line in raw.decode('utf-8').splitlines() if line.strip()])
        layers = 1
        encrypted = base64.b64encode(_ecb(key, _pad(('\n'.join(records) + '\n').encode('utf-8'), layers), True)).decode('ascii')
        return [(encrypted, records, layers)]
    return list(_iter_encrypted_text_lines(raw, key))


def patch_text(raw, key, entries):
    """Apply explicit text replacements/additions while retaining native columns."""
    out, seen, changed = [], set(), 0
    columns, shape_layers = None, None
    for line, records, layers in text_lines(raw, key):
        touched = False
        for index, record in enumerate(records):
            fields = record.split('^')
            seen.add(fields[0])
            if columns is None:
                columns, shape_layers = len(fields) - 1, layers
            if fields[0] in entries:
                entry = entries[fields[0]]
                value, replace = entry if isinstance(entry, tuple) else (entry, True)
                replacement = [value] * (len(fields) - 1)
                if replace and fields[1:] != replacement:
                    records[index] = '^'.join([fields[0], *replacement])
                    touched = True
                    changed += 1
        if touched:
            line = base64.b64encode(_ecb(key, _pad(('\n'.join(records)+'\n').encode(), layers), True)).decode()
        out.append(line)
    missing = sorted(entries.keys() - seen)
    if missing:
        plain = ''.join('^'.join([name] + [entries[name][0] if isinstance(entries[name], tuple) else entries[name]] * columns)
                        + '\n' for name in missing).encode()
        out.append(base64.b64encode(_ecb(key, _pad(plain, shape_layers), True)).decode())
        changed += len(missing)
    return ('\n'.join(out) + '\n').encode('ascii'), changed
