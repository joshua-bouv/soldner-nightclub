"""Token-level reader and writer for binary DirectX .x files ("xof 0303bin 0032").

Token ids (Microsoft X file format, binary): 1 NAME, 2 STRING (+ WORD terminator), 3 INTEGER,
5 GUID, 6 INTEGER_LIST, 7 FLOAT_LIST (32-bit here), 10..20 punctuation, 31 template,
40..53 type keywords. The game's meshes store data objects as runs of lists with no
separators between them.

    tokens(d)          -> list of (tid, value, start, end) with byte spans
    matching_close(toks, i_open) -> index of the '}' closing the '{' at i_open
    Writer             -> builds token bytes (name, string, ints, floats, open, close)
"""
import struct

NO_DATA = set(range(10, 21)) | {31} | set(range(40, 54))
OBRACE, CBRACE = 10, 11
STRING_TERMINATOR = 0x14          # ';' - what every string in the shipped meshes ends with


def tokens(d):
    if d[:16] != b'xof 0303bin 0032':
        raise ValueError('only "xof 0303bin 0032" files are handled, got %r' % d[:16])
    out = []
    o, n = 16, len(d)
    while o < n:
        start = o
        tid = struct.unpack_from('<H', d, o)[0]
        o += 2
        if tid == 1:
            c = struct.unpack_from('<I', d, o)[0]
            val = d[o + 4:o + 4 + c].decode('latin-1')
            o += 4 + c
        elif tid == 2:
            c = struct.unpack_from('<I', d, o)[0]
            val = d[o + 4:o + 4 + c].decode('latin-1')
            o += 4 + c + 2
        elif tid == 3:
            val = struct.unpack_from('<I', d, o)[0]
            o += 4
        elif tid == 5:
            val = d[o:o + 16]
            o += 16
        elif tid == 6:
            c = struct.unpack_from('<I', d, o)[0]
            val = list(struct.unpack_from('<%dI' % c, d, o + 4))
            o += 4 + 4 * c
        elif tid == 7:
            c = struct.unpack_from('<I', d, o)[0]
            val = list(struct.unpack_from('<%df' % c, d, o + 4))
            o += 4 + 4 * c
        elif tid in NO_DATA:
            val = None
        else:
            raise ValueError('unknown token %d at %#x' % (tid, start))
        out.append((tid, val, start, o))
    return out


def matching_close(toks, i_open):
    depth = 0
    for i in range(i_open, len(toks)):
        if toks[i][0] == OBRACE:
            depth += 1
        elif toks[i][0] == CBRACE:
            depth -= 1
            if depth == 0:
                return i
    raise ValueError('unbalanced braces')


def find_frame(toks, name):
    """Index of the '{' that opens `Frame <name> {`."""
    for i in range(len(toks) - 2):
        if (toks[i][0] == 1 and toks[i][1] == 'Frame' and toks[i + 1][0] == 1
                and toks[i + 1][1] == name and toks[i + 2][0] == OBRACE):
            return i + 2
    raise KeyError('frame %r not found' % name)


class Writer:
    def __init__(self):
        self.b = bytearray()

    def name(self, s):
        e = s.encode('latin-1')
        self.b += struct.pack('<HI', 1, len(e)) + e
        return self

    def string(self, s):
        e = s.encode('latin-1')
        self.b += struct.pack('<HI', 2, len(e)) + e + struct.pack('<H', STRING_TERMINATOR)
        return self

    def ints(self, vals):
        vals = [int(v) for v in vals]
        self.b += struct.pack('<HI', 6, len(vals)) + struct.pack('<%dI' % len(vals), *vals)
        return self

    def floats(self, vals):
        vals = [float(v) for v in vals]
        self.b += struct.pack('<HI', 7, len(vals)) + struct.pack('<%df' % len(vals), *vals)
        return self

    def open(self, *names):
        for n in names:
            self.name(n)
        self.b += struct.pack('<H', OBRACE)
        return self

    def close(self):
        self.b += struct.pack('<H', CBRACE)
        return self

    def raw(self, data):
        self.b += data
        return self


def reserialize(toks, d):
    """Rebuild bytes from parsed tokens with Writer (used to check the writer)."""
    w = Writer()
    for tid, val, s, e in toks:
        if tid == 1:
            w.name(val)
        elif tid == 2:
            if struct.unpack_from('<H', d, e - 2)[0] != STRING_TERMINATOR:
                w.raw(d[s:e])              # keep an unusual terminator byte for byte
            else:
                w.string(val)
        elif tid == 6:
            w.ints(val)
        elif tid == 7:
            w.floats(val)
        else:
            w.raw(d[s:e])
    return bytes(w.b)
