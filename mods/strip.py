"""Looks for the status strip (the grey bar on top, 22 rows): Yaesu's picture is one column drawn 320 times; this gives the column its own pixels.
The strip's letters and icons have the grey painted in, so they get copies on the new ground."""
import struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'rxvm'))
from pictures import find, pixels
from glyphs import BASE, STRIP
AT = 0xFFF92000                                         # blank flash between the digits and the glyphs; looks.apply() refuses an overlap
GREY = 0x3186
LETTERS = range(0xFFEFD690, 0xFFEFD858)
ICONS = (0xFFF00EDC, 0xFFF00FA8, 0xFFF01050, 0xFFF01074, 0xFFF01080, 0xFFF010C8, 0xFFF01284, 0xFFF013D4, 0xFFF013EC, 0xFFF016B0, 0xFFF016BC,
         0xFFF016C8, 0xFFF016D4, 0xFFF016E0, 0xFFF016EC, 0xFFF016F8, 0xFFF01704, 0xFFF018E4, 0xFFF01908)
LOOKS = {'BLACK': ((0, 0, 0), (70, 70, 74)), 'NAVY': ((16, 36, 88), (70, 140, 255)), 'STEEL': ((66, 74, 90), (150, 160, 180)),
         'PLUM': ((66, 22, 78), (230, 90, 220)), 'FOREST': ((10, 58, 34), (60, 210, 110))}
split = lambda v: (v >> 11, v >> 5 & 63, v & 31)
join = lambda c: c[0] << 11 | c[1] << 5 | c[2]


def runs(rom, name):
    g, line = ((r >> 3, v >> 2, b >> 3) for r, v, b in LOOKS[name]); old, top = split(GREY), (31, 63, 31); out, data = [], bytearray()

    def ground(v):                                       # grey becomes the new colour, white stays white, all between in proportion
        return join(tuple(max(0, min(t, round(n + (x - o) * (t - n) / (t - o)))) for x, o, n, t in zip(split(v), old, g, top)))

    def put(addr, px):
        o = addr - BASE; out.append((addr + 4, rom[o + 4:o + 9], struct.pack('<IB', AT + len(data), 0))); data.extend(struct.pack(f'<{len(px)}H', *px))
        while len(data) % 4: data.append(255)
    put(STRIP, [join(g)] * 21 + [join(line)])
    for p in find(rom):
        if p.addr in ICONS or p.addr in LETTERS:
            px = pixels(rom, p)
            if GREY in px: put(p.addr, [ground(v) for v in px])
    return [(AT, b'\xff' * len(data), bytes(data))] + out
