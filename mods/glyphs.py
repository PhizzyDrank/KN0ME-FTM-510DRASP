"""The FTX-1 project's 44 glyphs and its icons on the 510D's panel.  Only pictures and numbers change, no code is added.

  Start-up screen  the glyph, six times its size, in place of Yaesu's logo; the radio writes its callsign under it as before.
  Top strip        the glyph at its own size, between the GPS and REC icons.  The strip is one picture there, painted once and kept as the
                   background; before, a column one pixel wide was painted 320 times.  Only the LOG icon (GPS log) can cover it.
  Icons            the padlock, and pictures for the words TN, TSQ, DCS, PR and RTN beside the frequency.

  python3 mods/glyphs.py               lists the glyphs       (needs numpy and Pillow: sh r.sh mods/glyphs.py)"""
import struct, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'rxvm'), str(ROOT / 'mods')]
import glyph_art, icon_art
from pictures import BASE, find, pixels
ART = dict(glyph_art.GLYPHS)
NAMES = list(ART)
BLANK, BLANK_END = 0xFFFA0000, 0xFFFD7C00                # erased flash; mods/looks.py fills it from 0xFFF84000
STRIP, LOGO = 0xFFF01EC0, 0xFFF01D94                     # Yaesu's picture headers
STRIPS = (0xFFF44C6B, 0xFFF45569, 0xFFF45ED8, 0xFFF4A9B0, 0xFFF4D980)          # five screens' loops: the address of the column's header in them
LOGO_AT = 0xFFF58695                                     # mov.w #43, x ; mov.w #98, y ; then the logo's header (another start screen has its own)
PLACE = 123                                              # the strip glyph's middle
ICONS = {'ENC': (0xFFF01380, 0xFFF0138C), 'TSQ': (0xFFF01398, 0xFFF013A4), 'DCS': (0xFFF00FE4, 0xFFF00FF0), 'PR': (0xFFF012CC, 0xFFF012F0), 'RTN': (0xFFF012FC, 0xFFF01308)}   # selected, other band
LOCK = 0xFFF010C8
u32 = lambda v: struct.pack('<I', v)


def mix(ground, ink, k):
    f = lambda v: ((v >> 11), (v >> 5 & 63), (v & 31)); a, b = f(ground), f(ink)
    r, g, bl = (np.rint(x + (y - x) * k).astype(int) for x, y in zip(a, b)); return r << 11 | g << 5 | bl


def cover(name, z):
    """0-1 per pixel, 19 z rows; from the drawing at 16 samples a pixel, never enlarged from a smaller one."""
    im = ART[name](); return np.asarray(im.resize((im.width // 16 * z, 19 * z), Image.BOX), float) / 255


class Flash:
    def __init__(s, rom): s.rom, s.at, s.runs = rom, BLANK, []

    def put(s, data):
        at = s.at; s.at += len(data) + 3 & ~3; assert s.at < BLANK_END
        s.change(at, b'\xff' * len(data), data); return at

    def change(s, at, old, new):
        assert s.rom[at - BASE:at - BASE + len(old)] == old, hex(at); s.runs.append((at, old, new))

    def picture(s, px):
        h, w = px.shape; at = s.put(px.astype('<u2').tobytes()); return s.put(struct.pack('<HHII', w, h, at, 0))


def glyph(rom, name):
    f = Flash(rom); pics = {p.addr: p for p in find(rom)}
    strip = np.repeat(np.array(pixels(rom, pics[STRIP])).reshape(22, 1), 320, 1); c = cover(name, 1); x = PLACE - c.shape[1] // 2
    strip[1:20, x:x + c.shape[1]] = [[mix(int(g), 0xFFFF, k) for k in row] for g, row in zip(strip[1:20, 0], c)]
    head = f.picture(strip)
    for at in STRIPS:
        f.change(at, u32(STRIP), u32(head))
        end = rom.index(b'\x40\x01', at - BASE); assert 10 < end - (at - BASE) < 30      # the loop's limit, 320 columns: one picture now
        f.change(BASE + end, b'\x40\x01', b'\x01\x00')
    c = cover(name, 6); head = f.picture(mix(0, 0xFFFF, c))
    f.change(LOGO_AT, b'\x3d\x03\x2b\x3d\x02\x62', bytes([0x3D, 3, (320 - c.shape[1]) // 2, 0x3D, 2, 8]))
    f.change(BASE + rom.index(u32(LOGO), LOGO_AT - BASE, LOGO_AT - BASE + 24), u32(LOGO), u32(head))
    return f.runs


def icons(rom):
    f = Flash(rom); f.at = 0xFFFD0000; pics = {p.addr: p for p in find(rom)}

    def swap(addr, c):
        p = pics[addr]; old = np.array(pixels(rom, p)).reshape(p.h, p.w); k = np.zeros((p.h, p.w)); y = (p.h - c.shape[0]) // 2
        x = p.w - c.shape[1] - 2 * (p.w > c.shape[1] + 1); k[y:y + c.shape[0], x:x + c.shape[1]] = c; o = addr - BASE + 4
        at = f.put(mix(int(old.min()), int(old.max()), k).astype('<u2').tobytes()); f.change(addr + 4, rom[o:o + 5], u32(at) + b'\0')
    swap(LOCK, icon_art.LOCK / 15)
    for n, a in ICONS.items():
        for addr in a: swap(addr, dict(icon_art.ICONS)['IC_' + n] / 15)
    return f.runs


if __name__ == '__main__':
    print(*NAMES, sep='  ')
