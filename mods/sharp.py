"""The small letters at the screen's full resolution (mods/font_art.py) in place of Yaesu's 7x14 dots drawn double: menus, lists, function tiles, names, messages.

One code path draws them all, for white and for coloured letters; mods/c/sharp.c stands before both.  Same boxes, so nothing moves.
Arrows, bars, dots and the like are drawn too; only Japanese letters are still Yaesu's dots with the corners rounded.  Everything lies in four pictures that Yaesu's program
never names (headers 0xFFF0198C, 0xFFF01998, 0xFFF02400): no blank flash is needed.  The two "100" pictures, drawn double too, get new pixels in place."""
import struct, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'rxvm'), str(ROOT / 'mods')]
import cc, font_art
from pictures import BASE, Picture, palette
ALPHABET, ALPHABET_END, CODE, CODE_END = 0xFFDCB2A4, 0xFFDCF474, 0xFFE57960, 0xFFE59886
SIGNS = CODE_END - 6268                                  # behind the code: ten numbers of wide signs, 14 narrow ones of 28 rows, the wide ones of 25
WHITE, COLOURED, LOOKUP = 0xFFF51507, 0xFFF51830, 0xFFF513E4
SPARE = (0xFFF0198C, 0xFFDCB2A4), (0xFFF01998, 0xFFDCD38C), (0xFFF02400, 0xFFE5795A)
HUNDRED = 0xFFF00F6C, 0xFFF00F78


def alphabet():
    G = font_art.letters(); out = b''
    for c in range(33, 127):
        v = np.rint(G[chr(c)] * 15).astype(int); assert v[:2].max() < 2 and v[27:].max() < 2, chr(c)       # rows 0, 1 and 27 stay empty
        v = v[2:27]; out += (v[:, ::2] | v[:, 1::2] << 4).astype('u1').tobytes()
    return out


def signs():
    pack = lambda k: (lambda v: (v[:, ::2] | v[:, 1::2] << 4).astype('u1').tobytes())(np.rint(k * 15).astype(int)); narrow, wide = font_art.signs(), font_art.wide()
    assert list(narrow) == list(range(0xF0, 0xFE)) and len(wide) == 10 and all(np.rint(k * 15)[[0, 1, 27]].max() == 0 for k in wide.values())
    return struct.pack('<10H', *wide) + b''.join(map(pack, narrow.values())) + b''.join(pack(k[2:27]) for k in wide.values())


def hundred(rom, a):
    o = a - BASE; w, h, p, f = struct.unpack_from('<HHIB', rom, o); old = np.frombuffer(rom, 'u1', w * h, p - BASE).reshape(h, w); pal = np.array(palette(rom, f)); rgb = lambda v: np.array([v >> 11, (v >> 5 & 63) / 2, v & 31])
    paint = pal[old]; ink = 0xFFFF; ground = next(v for v in np.unique(paint) if v != ink); assert len(np.unique(paint)) == 2
    k = np.zeros((h, w)); P = font_art.P; one = P().box(2, 0, 5, 22).poly((2, 0), (3, 0), (3, 4), (0, 6), (0, 3)).cover()[:22]; nought = P().ring(0, 0, 10, 22, 4.2).cover()[:22]
    k[:, 0:6] = one[:, :6]; k[:, 8:18] = nought[:, :10]; k[:, 20:30] = nought[:, :10]
    shades = np.array([rgb(int(v)) for v in pal]); want = rgb(int(ground)) + (rgb(ink) - rgb(int(ground))) * k[..., None]
    new = np.abs(shades[None, None] - want[:, :, None]).sum(-1).argmin(-1).astype('u1'); return p, old.tobytes(), new.tobytes()


def build(dark=False): return cc.build('sharp', CODE, False, {'lookup': LOOKUP, 'white_on': WHITE + 5, 'coloured_on': COLOURED + 5, 'alphabet': ALPHABET, 'signs': SIGNS}, {'DARK': 1} if dark else {})


def white(rom, dark=False): return build(dark)[1]['white']


def runs(rom, hook=True, dark=False):
    """hook: False if the routine for white letters is reached another way (mods/c4fm.py).  dark: dark letters on our amber."""
    at = lambda a, n: rom[a - BASE:a - BASE + n]; assert at(WHITE, 5) == at(COLOURED, 5) == bytes.fromhex('7100c4') + at(WHITE + 3, 2)
    for h, d in SPARE: assert struct.unpack('<I', at(h + 4, 4))[0] == d and struct.pack('<I', h) not in rom
    table, more = alphabet(), signs(); assert ALPHABET + len(table) <= ALPHABET_END and SIGNS + len(more) <= CODE_END
    code, s = build(dark); assert CODE + len(code) <= SIGNS
    jump = lambda a, to: (a, at(a, 5), b'\x04' + (to - a & 0xFFFFFF).to_bytes(3, 'little') + b'\x03')
    return [(ALPHABET, at(ALPHABET, len(table)), table), (CODE, at(CODE, len(code)), code), (SIGNS, at(SIGNS, len(more)), more), *([jump(WHITE, s['white'])] if hook else []), jump(COLOURED, s['coloured'])] + [hundred(rom, a) for a in HUNDRED]
