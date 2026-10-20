"""Adapt the included pre-flags .kx export to this branch's player format.

The old export has no flags DWORD and stores class IDs in one byte. This
converter preserves every other byte, and checks the graph's structure before
writing. Run with input.kx output.kx, or omit output to inspect only.
"""
from pathlib import Path
import argparse
import struct


class Reader:
    def __init__(self, data):
        self.data = data
        self.pos = 0

    def take(self, count):
        if count < 0 or self.pos + count > len(self.data):
            raise ValueError(f"Read beyond file at {self.pos}, count {count}")
        result = self.data[self.pos:self.pos + count]
        self.pos += count
        return result

    def byte(self):
        return self.take(1)[0]

    def u32(self):
        return struct.unpack('<I', self.take(4))[0]

    def short(self):
        value = self.byte()
        return (value & 127) | (self.byte() << 7) if value & 128 else value

    def string(self):
        end = self.data.index(0, self.pos)
        return self.take(end + 1 - self.pos)[:-1]

    def f16(self):
        if self.byte() not in (0, 0x80, 1, 0x81):
            self.take(1)

    def f24(self):
        if self.byte() not in (0, 1, 0xff):
            self.take(2)


def convert(data, verbose=True):
    r = Reader(data)
    sizes = []
    for _ in range(2):
        size = r.u32()
        sizes.append(size)
        r.take((size + 3) & ~3)
    bpm = r.u32() / 65536
    song_length = r.u32()
    count = r.short()
    spline_count = r.short()
    roots = [r.short() for _ in range(16)]
    assert all(root <= count for root in roots), roots
    classes_start = r.pos
    classes = []
    converted_classes = bytearray()
    while True:
        convention = r.u32()
        converted_classes.extend(struct.pack('<I', convention))
        if not convention:
            break
        ident = r.byte()
        packing = r.string().decode('ascii')
        assert all(letter.lower() in 'gfeisbcm-' for letter in packing), packing
        classes.append((convention, ident, packing))
        converted_classes.extend(struct.pack('<H', ident))
        converted_classes.extend(packing.encode('ascii') + b'\0')
    graph_start = r.pos
    operators = []
    for i in range(count):
        value = r.byte()
        class_index = value & 127
        assert class_index < len(classes), (i, class_index)
        convention = classes[class_index][0]
        inputs = 1 if value & 128 else r.byte() if convention & 0x80000000 else (convention >> 8) & 15
        for _ in range(inputs):
            delta = 0 if value & 128 else r.short()
            assert 0 <= i - 1 - delta < i, (i, delta)
        operators.append(class_index)
    graph_end = r.pos
    for i, class_index in enumerate(operators):
        convention = classes[class_index][0]
        for _ in range((convention >> 12) & 15):
            link = r.short()
            assert link <= count, (i, link)
    parameters_start = r.pos
    blob_sizes = []
    for class_index, (convention, ident, packing) in enumerate(classes):
        for i, op_class in enumerate(operators):
            if op_class != class_index:
                continue
            for letter in packing.lower():
                if letter == 'g':
                    r.f16()
                elif letter == 'f':
                    r.f24()
                elif letter != '-':
                    r.take(dict(e=2, i=4, s=2, b=1, c=4, m=3)[letter])
            for _ in range((convention >> 16) & 7):
                r.string()
            for _ in range((convention >> 20) & 7):
                assert struct.unpack('<H', r.take(2))[0] <= spline_count
            if convention & 0x80000:
                blob_sizes.append(r.u32())
    animation_start = r.pos
    command_sizes = [0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                     0, 0, 0, 0, 0, 0, 16, 4, 4, 2, 0, 0, 0, 8]
    for i in range(count):
        while True:
            command = r.byte()
            if command >= 128:
                r.take(1)
            else:
                assert command < len(command_sizes), (i, command, r.pos)
                r.take(command_sizes[command])
            if command == 1:
                break
    events_start = r.pos
    event_count = r.short()
    for _ in range(event_count):
        assert r.short() < count
        r.take(8)
        r.f24()
        r.f24()
        r.take(1)
        for _ in range(9):
            r.f24()
        r.take(4)
        assert r.short() <= spline_count
        r.f16()
        r.f16()
    splines_start = r.pos
    for _ in range(spline_count):
        channels = r.byte() & 7
        for _ in range(channels):
            for _ in range(r.short()):
                r.take(1)
                r.f16()
    blobs_start = r.pos
    r.take(sum(blob_sizes))
    assert r.pos == len(data), (r.pos, len(data), 'trailing bytes')
    result = struct.pack('<I', 2) + data[:classes_start] + converted_classes + data[graph_start:]
    if verbose:
        print(f"song={sizes[0]}, samples={sizes[1]}, bpm={bpm:g}, length={song_length}")
        print(f"operators={count}, splines={spline_count}, classes={len(classes)}, events={event_count}, roots={roots}")
        print(f"Offsets: classes={classes_start}, graph={graph_start}:{graph_end}, parameters={parameters_start}, animation={animation_start}, events={events_start}, splines={splines_start}, blobs={blobs_start}, end={r.pos}")
        print(f"Converted size: {len(result)} bytes")
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    args = parser.parse_args()
    result = convert(args.input.read_bytes())
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(result)
        print(f"Wrote {args.output}")
