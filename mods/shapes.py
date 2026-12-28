"""The 44 glyphs in the panel as outlines (mods/outline.py), one set for the start-up screen, the strip and C4FM calls, and the code that fills them (mods/c/glyph_panel.c).
All of it lies in pictures that Yaesu never shows (mods/room.py), none in the flash gap, so it may go in a file for the radio."""
import struct
import cc, outline, room
from c4fm import NAMES, ROWS, WIDE
from glyphs import PLACE
SUB = 0xFFC00000
LETTER, WIDTH = 0xFFF51507, 0xFFF58BD5                   # Yaesu's routines: draw a character, how wide is it


def place():
    """-> [(address, bytes)], where the list of glyphs is"""
    parts, at = [], room.SHAPES[0][0] + 7 & ~7; arts = at; at += 8 * len(NAMES); rows, rest = b'', iter(room.SHAPES[1:]); end = room.SHAPES[0][1]; first, data = at, b''; G = outline.glyphs()
    for n in NAMES:
        w, s = G[n]
        if at + len(s) > end: parts.append((first, data)); first, end = next(rest); at, data = first, b''
        rows += struct.pack('<IHH', at, w, 0); data += s; at += len(s)
    return [(arts, rows), *parts, (first, data)], arts


def build(white=None):
    """white: the sharp letters' routine (mods/sharp.py), which then gets every character that is no glyph"""
    names = {'arts': place()[1], 'blit': 0xFFF4F443, 'letter_on': LETTER + 5, 'width_on': WIDTH + 4, **({'white': white} if white else {})}
    code, s = cc.build('glyph_panel', room.CODE[0] + 7 & ~7, False, names, {'GLYPHS': len(NAMES) + 1, 'PLACE': PLACE, 'ROWS': ROWS, 'WIDE': WIDE, **({'SHARP': 1} if white else {})})
    return code, s


def after(code): return (room.CODE[0] + 7 & ~7) + len(code) + 7 & ~7


def runs(rom, white=None):
    at = lambda a, n: rom[a - SUB:a - SUB + n]; out = [*place()[0], (room.CODE[0] + 7 & ~7, build(white)[0])]
    for a, d in out: room.check(rom, a, len(d))
    return [(a, at(a, len(d)), d) for a, d in out]
