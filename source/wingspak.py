"""Read and write Soldner .pak files (WINGSPAK).

Format: big-endian header and directory,
file data back to back from 0x10, zlib entries = u32 LE uncompressed size + zlib stream).

    read_pak(path)          -> {r'\Content\...\file': (offset, size, flags)}
    read_file(path, entry)  -> bytes (decompressed)
    write_pak(path, files)  files = {r'\Content\...\file': bytes}
"""
import struct
import zlib

SEP = '\\'


def read_pak(path):
    with open(path, 'rb') as f:
        d = f.read()
    if d[:8] != b'WINGSPAK':
        raise ValueError('%s: not a WINGSPAK file' % path)
    entries = {}

    def walk(o, prefix):
        n = struct.unpack_from('>I', d, o)[0]
        o += 4
        for _ in range(n):
            ln = d[o]
            name = d[o + 1:o + 1 + ln].decode('latin-1')
            o += 1 + ln
            kind = d[o]
            o += 1
            if kind & 1:
                o = walk(o, prefix + SEP + name)
            else:
                off, size, flags = struct.unpack_from('>QQI', d, o)
                o += 20
                entries[prefix + SEP + name] = (off, size, flags)
        return o

    walk(struct.unpack_from('>Q', d, 8)[0], '')
    return entries


def read_file(path, entry):
    off, size, flags = entry
    with open(path, 'rb') as f:
        f.seek(off)
        raw = f.read(size)
    if flags == 0:
        return raw
    if flags == 1:
        n = struct.unpack_from('<I', raw, 0)[0]
        if n == 0:
            return b''
        data = zlib.decompress(raw[4:])
        if len(data) != n:
            raise ValueError('size mismatch in pak entry')
        return data
    raise ValueError('pak entry flags %#x not supported' % flags)


def find(paths, name):
    """Return (pak, key, entry) for the highest-priority pak in `paths` (lowest first)."""
    want = name.lower()
    for pak in reversed(paths):
        for key, entry in read_pak(pak).items():
            if key.lower() == want:
                return pak, key, entry
    return None


def write_pak(path, files, compress=True):
    """files: {r'\\Content\\...\\name.ext': bytes}. Folders are built from the paths."""
    tree = {}
    for key, data in files.items():
        parts = [p for p in key.split(SEP) if p]
        node = tree
        for p in parts[:-1]:
            node = node.setdefault(p, {})
            if not isinstance(node, dict):
                raise ValueError('path clash at %s' % key)
        node[parts[-1]] = data

    body = bytearray()
    placed = {}

    def place(node, prefix):
        for name in sorted(node, key=str.lower):
            v = node[name]
            if isinstance(v, dict):
                place(v, prefix + SEP + name)
        for name in sorted(node, key=str.lower):
            v = node[name]
            if not isinstance(v, dict):
                if compress:
                    blob = struct.pack('<I', len(v)) + (zlib.compress(v) if v else b'')
                    flags = 1
                else:
                    blob, flags = v, 0
                placed[prefix + SEP + name] = (0x10 + len(body), len(blob), flags)
                body.extend(blob)

    place(tree, '')

    def directory(node, prefix):
        out = bytearray()
        names_dirs = sorted([n for n in node if isinstance(node[n], dict)], key=str.lower)
        names_files = sorted([n for n in node if not isinstance(node[n], dict)], key=str.lower)
        out += struct.pack('>I', len(names_dirs) + len(names_files))
        for n in names_dirs:                     # the shipped writer puts folders first
            b = n.encode('latin-1')
            out += bytes([len(b)]) + b + b'\x01'
            out += directory(node[n], prefix + SEP + n)
        for n in names_files:
            b = n.encode('latin-1')
            off, size, flags = placed[prefix + SEP + n]
            out += bytes([len(b)]) + b + b'\x00' + struct.pack('>QQI', off, size, flags)
        return out

    dir_block = directory(tree, '')
    with open(path, 'wb') as f:
        f.write(b'WINGSPAK' + struct.pack('>Q', 0x10 + len(body)))
        f.write(body)
        f.write(dir_block)
