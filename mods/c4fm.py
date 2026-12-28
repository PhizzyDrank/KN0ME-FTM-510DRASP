"""The caller's glyph before the callsign on a C4FM call, and your own sent with yours: the FTX-1 project's docs/scope-line.md, "The glyph on the air",
for the 510D.  Same code on the air as the FTX-1's (make_main_c4fm_glyph.py), so the two understand each other.  Only the number is sent.

  On the air   60 characters go with a call; the first of the four spare fields, characters 40-44, says  G L, 'A' + (g >> 3), 'A' + (g & 7), 'A' + (g * 7 + 3 & 15)
  MAIN, heard  it writes the call as panel codes, 0x51 ('>') first (0xFFED4385 upper band, 0xFFED4635 lower).  The '>' becomes the glyph's code
               when all five characters fit, else it stays
  MAIN, sent   command 08 gives the voice chip the four spare fields; five spaces in the first become the code (0xFFEB1CAC)
  SUB          its text table gets 44 more characters, U+E001 up.  Two hooks: the routine that draws a character (0xFFF51507) fills the glyph's outline
               (mods/shapes.py), the one that says how wide it is (0xFFF58BD5) knows ours too, so the call moves along

MAIN's data is big-endian, its code little-endian: in the file each word of code is turned round (address ^ 3)."""
import struct, sys
from pathlib import Path
import numpy as np
import glyph_art, room
NAMES = [n for n, _ in glyph_art.GLYPHS]
MAIN, SUB = 0xFFE80000, 0xFFC00000
TABLE, TABLE_AT = 0x100000000 - 1395426, (0xFFF51D7E, 0xFFF51D91, 0xFFF51DC8, 0xFFF51E19, 0xFFF51EA5)      # the panel's text table, four bytes a code, and where the code names it
SPACE, FEW = bytes.fromhex('03002000'), {145: 0xA6, 178: 0xAD}
CODES = [c for c in range(192, 240) if c not in (202, 203, 204, 205, 211, 212)] + list(FEW)      # codes that are spaces there; two more: the broken bar and the
assert len(CODES) == len(NAMES)                                                    # soft hyphen (from 240 up they are signals to the panel)
ROWS, WIDE = 28, 40                                                                # as tall as the call's letters; no wider, so ten letters fit behind it
H = bytes.fromhex
u32 = lambda v: struct.pack('<I', v & 0xFFFFFFFF)


def field(g): return bytes([71, 76, 65 + (g >> 3), 65 + (g & 7), 65 + (g * 7 + 3 & 15)]) if g else b' ' * 5


class Code:
    """A few RX instructions as bytes, with labels for short branches and 24-bit jumps."""
    def __init__(s, at): s.at, s.b, s.lab, s.fix = at, bytearray(), {}, []
    def __call__(s, *h):
        for x in h: s.b += H(x) if isinstance(x, str) else x
        return s
    def L(s, n): s.lab[n] = len(s.b); return s
    def br(s, op, n): s.fix.append((len(s.b), n)); s.b += bytes([op, 0]); return s
    def far(s, op, to): s.b += bytes([op]) + (to - s.at - len(s.b) & 0xFFFFFF).to_bytes(3, 'little'); return s
    def done(s):
        for i, n in s.fix: d = s.lab[n] - i; assert -128 <= d < 128; s.b[i + 1] = d & 255
        return bytes(s.b)
BEQ, BNE, BGTU, BRA, JUMP, CALL = 0x20, 0x21, 0x24, 0x2E, 0x04, 0x05


def turned(rom, at, code):
    """[(address, old, new)] for code in MAIN's file, whole words"""
    a = at & ~3; n = (at + len(code) + 3 & ~3) - a; old = rom[a - MAIN:a - MAIN + n]; new = bytearray(old)
    for i, c in enumerate(code): new[(at + i ^ 3) - a] = c
    return (a, old, bytes(new))


def main_runs(rom, own=0):
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n)); runs, at = [], 0xFFF40000
    table = b''.join(field(g) + bytes([CODES[g - 1], 0, 0]) for g in range(1, len(NAMES) + 1))                   # data: not turned
    runs.append((at, b'\xff' * len(table), table)); tab, at = at, at + len(table)
    for site, spare, off in ((0xFFED4385, 0x808A36, 34953), (0xFFED4635, 0x808ABA, 34983)):
        old = H('3c6351c96603') + struct.pack('<H', off); assert peek(site, 8) == old, hex(site)
        c = Code(at)('6e25', 'fb22', u32(spare), 'ec23', '592504', 'fb42', u32(tab), '7541', bytes([len(NAMES)]))    # r3, r5: the field; r4: our list
        c.L('loop')('ec42', '4732').br(BNE, 'next')('594204', '4752').br(BEQ, 'found')
        c.L('next')('6284', '6011').br(BNE, 'loop')('754151').br(BRA, 'store')
        c.L('found')('594105').L('store')('6f25', 'c76103', 'cb61', struct.pack('<H', off), '02')
        code = c.done(); runs += [turned(rom, at, code), turned(rom, site, Code(site).far(CALL, at)('03030303').done())]; at += len(code) + 3 & ~3
    if own:
        site, his = 0xFFEB1CAC, H('e4e001e90e01c91a6702'); assert peek(site, 10) == his      # copies a packet's first word last, returns
        f = field(own)
        c = Code(at)('58e1', '6181').br(BNE, 'end')('72ef246b', '627f', 'ecf1', '740120202020').br(BNE, 'end')('59f104', '755120').br(BNE, 'end')
        c('fb12', u32(int.from_bytes(f[:4], 'big')), 'e3f1', '7541', f[4:], 'c7f104')
        c('59f118', '7111', bytes([sum(f) - 160 & 255]), 'c7f118').L('end')(his)                                     # and the packet's sum
        code = c.done(); runs += [turned(rom, at, code), turned(rom, site, Code(site).far(JUMP, at).done())]
    return runs


def picture(name):
    """as the panel shows it on black, point for point"""
    import outline
    n, s = outline.glyphs()[name]; w = min(WIDE, (n * ROWS * 2 + 19) // 38); h = (19 * WIDE * 2 + n) // (2 * n) if n * ROWS > 19 * WIDE else ROWS
    k = np.zeros((ROWS, w), int); top = (ROWS - h) // 2; k[top:top + h] = outline.fill(s, w * 2048 // n, h * 2048 // 19, w, h)
    return ((31 * k + 32 >> 6) << 11 | (63 * k + 32 >> 6) << 5 | (31 * k + 32 >> 6)).astype('<u2')


def sub_runs(rom, white=None):
    """white: the sharp letters' routine (mods/sharp.py).  The pictures and the code are in mods/shapes.py."""
    import shapes
    code, s = shapes.build(white); at = shapes.after(code); t = bytearray(rom[TABLE - SUB:TABLE - SUB + 960]); peek = lambda a, n: rom[a - SUB:a - SUB + n]
    for g, c in enumerate(CODES, 1):
        assert t[4 * c:4 * c + 4] == (struct.pack('<HH', 3, FEW[c]) if c in FEW else SPACE), c; t[4 * c:4 * c + 4] = struct.pack('<HH', 3, 0xE000 + g)
    room.check(rom, at, 960); assert peek(shapes.LETTER, 3) == H('7100c4') and peek(shapes.WIDTH, 2) == H('60c0')
    jump = lambda a, to, n: (a, peek(a, n), Code(a).far(JUMP, to).done().ljust(n, b'\x03'))
    return [(at, peek(at, 960), bytes(t)), *((a, u32(TABLE), u32(at)) for a in TABLE_AT), jump(shapes.LETTER, s['drawn'], 5), jump(shapes.WIDTH, s['measured'], 4)]
