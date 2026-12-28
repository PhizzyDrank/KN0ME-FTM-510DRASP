"""python rxvm/xref.py sub|main text TEXT | const HEX [HEX] | call HEX  -- where a string is, and who uses an address."""
import sys, struct
from image import load


def tools(name):
    base, d = load(name)
    if name == 'main':
        code = b''.join(d[i:i + 4][::-1] for i in range(0, len(d) - len(d) % 4, 4))
    else:
        code = d
    return base, d, code


def const(name, v):
    """Code (little-endian immediates) and data tables that hold the 32-bit value v."""
    base, d, code = tools(name)
    out = []
    for blob, pat, kind in ((code, struct.pack('<I', v), 'code'), (d, struct.pack('>I' if name == 'main' else '<I', v), 'data')):
        i = blob.find(pat)
        while i >= 0:
            out.append((kind, hex(base + i))); i = blob.find(pat, i + 1)
    return out


def calls(name, t):
    base, d, code = tools(name)
    out = []
    for i in range(len(code) - 4):
        if code[i] in (4, 5):
            o = int.from_bytes(code[i + 1:i + 4], 'little'); o -= (o >> 23) << 24
            if base + i + o == t: out.append(hex(base + i))
        elif code[i] in (0x38, 0x39):
            o = int.from_bytes(code[i + 1:i + 3], 'little'); o -= (o >> 15) << 16
            if base + i + o == t: out.append(hex(base + i))
    return out


if __name__ == '__main__':
    name, what = sys.argv[1:3]
    for x in sys.argv[3:]:
        if what == 'text':
            base, d, _ = tools(name)
            i = d.find(x.encode())
            while i >= 0:
                print(x, hex(base + i), d[max(0, i - 24):i + 60]); i = d.find(x.encode(), i + 1)
        elif what == 'const': print(x, const(name, int(x, 16)))
        else: print(x, calls(name, int(x, 16)))
