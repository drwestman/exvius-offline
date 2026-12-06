"""Read a CRC-verified decoded 7z header, without any packed asset data.

Layout authority: https://raw.githubusercontent.com/ip7z/7zip/main/DOC/7zFormat.txt
This helper inspects metadata only. It never fabricates missing archive bytes.
"""
from __future__ import annotations

import json
from pathlib import Path
import struct
import sys


class Reader:
    def __init__(self, data):
        self.data = data
        self.pos = 0

    def take(self, size):
        result = self.data[self.pos:self.pos + size]
        if len(result) != size:
            raise ValueError('Truncated header')
        self.pos += size
        return result

    def byte(self, expected=None):
        result = self.take(1)[0]
        if expected is not None and result != expected:
            raise ValueError(f'Unexpected tag {result:#x}; expected {expected:#x} at {self.pos - 1}')
        return result

    def number(self):
        first = self.byte()
        value = 0
        mask = 128
        for index in range(8):
            if not first & mask:
                return value | ((first & (mask - 1)) << (index * 8))
            value |= self.byte() << (index * 8)
            mask >>= 1
        return value

    def bits(self, count):
        raw = self.take((count + 7) // 8)
        return [bool(raw[i // 8] & (128 >> (i % 8))) for i in range(count)]

    def digests(self, count):
        defined = [True] * count if self.byte() else self.bits(count)
        values = [struct.unpack('<I', self.take(4))[0] if flag else None for flag in defined]
        return values


def read_header(data):
    reader = Reader(data)
    reader.byte(1)
    tag = reader.byte()
    if tag != 4:
        raise ValueError('Only inline MainStreamsInfo headers supported; no guessed external metadata')
    reader.byte(6)
    pack_position = reader.number()
    pack_count = reader.number()
    reader.byte(9)
    pack_sizes = [reader.number() for _ in range(pack_count)]
    tag = reader.byte()
    if tag == 10:
        reader.digests(pack_count)
        tag = reader.byte()
    assert tag == 0
    reader.byte(7)
    reader.byte(11)
    folder_count = reader.number()
    reader.byte(0)
    folders = []
    for index in range(folder_count):
        coders = []
        input_count = output_count = 0
        for _ in range(reader.number()):
            flags = reader.byte()
            assert not flags & 0x80
            method = reader.take(flags & 15).hex()
            inputs = reader.number() if flags & 16 else 1
            outputs = reader.number() if flags & 16 else 1
            properties = reader.take(reader.number()).hex() if flags & 32 else ''
            input_count += inputs
            output_count += outputs
            coders.append({'method': method, 'inputs': inputs, 'outputs': outputs, 'properties': properties})
        pairs = [(reader.number(), reader.number()) for _ in range(output_count - 1)]
        packed_count = input_count - len(pairs)
        packed_indices = [reader.number() for _ in range(packed_count)] if packed_count > 1 else []
        unbound_outputs = sorted(set(range(output_count)) - {pair[1] for pair in pairs})
        assert len(unbound_outputs) == 1
        folders.append({'folder': index, 'coders': coders, 'packed_count': packed_count,
                        'output_count': output_count, 'unbound_output': unbound_outputs[0],
                        'bind_pairs': pairs, 'packed_indices': packed_indices})
    reader.byte(12)
    for folder in folders:
        sizes = [reader.number() for _ in range(folder['output_count'])]
        folder['unpacked_size'] = sizes[folder['unbound_output']]
    tag = reader.byte()
    crc_values = [None] * folder_count
    if tag == 10:
        crc_values = reader.digests(folder_count)
        tag = reader.byte()
    assert tag == 0
    for folder, crc in zip(folders, crc_values):
        folder['crc32'] = crc
        folder['substream_count'] = 1
    tag = reader.byte()
    substream_crcs = None
    if tag == 8:
        tag = reader.byte()
        if tag == 13:
            for folder in folders:
                folder['substream_count'] = reader.number()
            tag = reader.byte()
        for folder in folders:
            count = folder['substream_count']
            sizes = [reader.number() for _ in range(max(0, count - 1))] if tag == 9 else []
            if count > 1 and tag != 9:
                raise ValueError('Missing explicit substream sizes')
            if count:
                sizes.append(folder['unpacked_size'] - sum(sizes))
            assert all(size >= 0 for size in sizes)
            folder['substream_sizes'] = sizes
        if tag == 9:
            tag = reader.byte()
        if tag == 10:
            count = sum(0 if folder['substream_count'] == 1 and folder['crc32'] is not None
                        else folder['substream_count'] for folder in folders)
            substream_crcs = reader.digests(count)
            tag = reader.byte()
        assert tag == 0
        tag = reader.byte()
    else:
        for folder in folders:
            folder['substream_sizes'] = [folder['unpacked_size']]
    crc_cursor = 0
    for folder in folders:
        count = folder['substream_count']
        if count == 1 and folder['crc32'] is not None:
            folder['substream_crcs'] = [folder['crc32']]
        elif substream_crcs is not None:
            folder['substream_crcs'] = substream_crcs[crc_cursor:crc_cursor + count]
            crc_cursor += count
        else:
            folder['substream_crcs'] = [None] * count
        assert len(folder['substream_crcs']) == count
    if substream_crcs is not None:
        assert crc_cursor == len(substream_crcs)
    assert tag == 0
    reader.byte(5)
    file_count = reader.number()
    names = None
    empty_streams = [False] * file_count
    while True:
        tag = reader.byte()
        if tag == 0:
            break
        property_data = reader.take(reader.number())
        if tag == 17:
            assert property_data[0] == 0
            names = property_data[1:].decode('utf-16le').split('\0')
            assert names[-1] == ''
            names.pop()
        elif tag == 14:
            empty_streams = Reader(property_data).bits(file_count)
    reader.byte(0)
    assert reader.pos == len(data)
    assert names is not None and len(names) == file_count
    packed_index = 0
    packed_offset = 32 + pack_position
    streams = []
    for folder in folders:
        sizes = pack_sizes[packed_index:packed_index + folder['packed_count']]
        assert len(sizes) == folder['packed_count']
        folder['packed_sizes'] = sizes
        folder['packed_offset'] = packed_offset
        folder['packed_size'] = sum(sizes)
        packed_offset += sum(sizes)
        packed_index += folder['packed_count']
        offset = 0
        for size, crc in zip(folder['substream_sizes'], folder['substream_crcs']):
            streams.append({'folder': folder['folder'], 'unpacked_offset': offset,
                            'size': size, 'crc32': crc})
            offset += size
    assert packed_index == len(pack_sizes)
    assert sum(not empty for empty in empty_streams) == len(streams)
    files = []
    cursor = 0
    for index, (name, empty) in enumerate(zip(names, empty_streams)):
        entry = {'index': index, 'name': name, 'empty_stream': empty}
        if not empty:
            entry.update(streams[cursor])
            cursor += 1
        files.append(entry)
    return {'file_count': file_count, 'folders': folders, 'files': files}


if __name__ == '__main__':
    metadata = read_header(Path(sys.argv[1]).read_bytes())
    print(json.dumps({'file_count': metadata['file_count'],
                      'folders': [{k: v for k, v in folder.items() if k != 'substream_sizes'}
                                  for folder in metadata['folders']],
                      'database_entries': [entry for entry in metadata['files'] if entry['name'].endswith('.db')]}, indent=2))
