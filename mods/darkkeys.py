"""Black letters on our amber on the lit keys and buttons (keypads, OK, CANCEL, MEM CH, small symbols), as mods/c/sharp.c does for text: white on it is hard to read.
They are pictures; only the white in them changes, in their own places.  Not to colour 0: some are drawn with that left out, as if it were glass."""
import struct
import numpy as np
from pictures import BASE, PALETTES, find, pixels
AMBER = 0xFE00
split = lambda v: (v >> 11, v >> 5 & 63, v & 31)


def lit(v):
    """an amber ground with white on it, and no black yet"""
    r, g, b = split(v); amber = (r > 27) & (abs(g - 48) < 8) & (b < 6); white = (r > 24) & (g > 50) & (b > 22); black = (r < 3) & (g < 6) & (b < 3)
    return amber.mean() > .15 and white.sum() > 6 and black.mean() < .03 and ((g > r * 2 + 8) & (b < 20)).mean() < .02


def runs(rom, stock):
    """rom: with the amber already in it; stock: Yaesu's, which tells the free places in his palettes (black, and used by no picture): eight mixes of amber and black go there"""
    out, done, pals, all_ = [], set(), {}, find(rom); mix = [max(0x0020, round(31 * k / 8) << 11 | round(48 * k / 8) << 5) for k in range(8)]
    for p in all_:
        v = np.array(pixels(rom, p))
        if p.data in done or not lit(v): continue
        done.add(p.data); r, g, b = split(v); amber = np.clip((r - b) / 31, 0, 1); o = p.data - BASE; keep = b < 2
        if not p.format: new = np.where(keep, v, np.array(mix + [AMBER])[np.rint(amber * 8).astype(int)]).astype('<u2').tobytes()
        else:
            f = p.format - 1; at = PALETTES - BASE + 512 * f
            if f not in pals:
                used = set().union(*(stock[q.data - BASE:q.data - BASE + q.w * q.h] for q in find(stock) if q.format == p.format))
                free = [i for i in range(256) if rom[at + 2 * i:at + 2 * i + 2] == b'\0\0' == stock[at + 2 * i:at + 2 * i + 2] and i not in used][-8:]; assert len(free) == 8, (p.format, len(free))
                full = min(range(256), key=lambda i: abs(struct.unpack_from('<H', rom, at + 2 * i)[0] - AMBER)); pals[f] = np.array(free + [full], 'u1')
                out += [(BASE + at + 2 * i, b'\0\0', struct.pack('<H', c)) for i, c in zip(free, mix)]
            new = np.where(keep, np.frombuffer(rom, 'u1', len(v), o), pals[f][np.rint(amber * 8).astype(int)]).astype('u1').tobytes()
        out.append((p.data, bytes(rom[o:o + len(new)]), new))
    assert len(done) > 200, len(done); return out
