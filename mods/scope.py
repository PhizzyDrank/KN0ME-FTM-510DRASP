"""Band scope colours: the six palettes the FTX-1 project added to the FTX-1's scope (its freq/scope.c, docs/scope-colors.md), weak to strong.

The 510D's bars are pictures one pixel wide, one for each height, drawn side by side.  The blue ones get new pixels in place; the yellow and orange
ones, which mark a channel, stay Yaesu's.  A shade belongs to a height, so a weak signal is dark and a strong one reaches the bright end."""
import struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'rxvm'))
from pictures import find
BASE, AREA, TALL = 0xFFC00000, range(0xFFEE5280, 0xFFEE5C86), 54
LOOKS = {'NEON': (0x39C0, 0x9C80, 0xFF40, 0xFF82, 0xFFA5, 0xFFC7, 0xFFD3, 0xFFFF), 'DARK': (0x2965, 0x39E7, 0x528A, 0x6B4D, 0x8C71, 0xB596),
         'TOXIC': (0x11E0, 0x3CC0, 0x77E0, 0x97E0, 0xB7E0, 0xD7E8, 0xEFF2, 0xFFFF), 'PLASMA': (0x280D, 0x48BB, 0x32DF, 0x063F, 0x3799, 0x8FF3, 0xE7F2, 0xFFFF),
         'CRIMSON': (0x4000, 0x8000, 0xB800, 0xE000, 0xF8A2, 0xFA28, 0xFB8E, 0xFDF7), 'OCEAN': (0x0111, 0x023B, 0x037D, 0x04DD, 0x05FB, 0x06FC, 0x7FDE, 0xEFFF)}
split = lambda v: (v >> 11, v >> 5 & 63, v & 31)


def shade(ramp, up):
    t = min(up / TALL, 1) * (len(ramp) - 1); i = min(int(t), len(ramp) - 2); a, b = split(ramp[i]), split(ramp[i + 1])
    r, g, b = (round(x + (y - x) * (t - i)) for x, y in zip(a, b)); return r << 11 | g << 5 | b


def runs(rom, name):
    out = {}
    for s in find(rom):
        if s.w == 1 and s.data in AREA and s.format == 0:
            old = rom[s.data - BASE:][:2 * s.h]; r, _, b = split(struct.unpack_from('<H', old)[0]); r1, _, b1 = split(struct.unpack_from('<H', old, 2 * s.h - 2)[0])
            if b == b1 == 31 and r1 < r: out[s.data] = (s.data, old, struct.pack(f'<{s.h}H', *(shade(LOOKS[name], s.h - 1 - y) for y in range(s.h))))
    assert len(out) >= 10
    return [out[a] for a in sorted(out)]
