"""STYLE: the whole screen in ten looks, five dark and five light, after the FTX-1's setting of the same name.  A line of our own in the setup menu, behind BRIGHTNESS.

A look is colours only.  Everything is still painted in DARK's; the panel turns them into the look's when it copies rows to the display (mods/c/style_panel.c), so no page can be forgotten.
The soft edges of letters and glyphs are mixed anew from the two colours beside them.
DARK is the factory's choice and is not touched at all.  Greys go through ten steps, from the page to the letters; colours keep their hue, and on a light page they are made dark enough to be
read (4.5:1); the yellow of what is chosen becomes a deep colour there, its black letters pale ones."""
import cc, ledmenu, room
from c4fm import MAIN, turned
SUB = 0xFFC00000
LEVELS = 0, 33, 41, 49, 58, 90, 107, 148, 173, 205       # DARK's greys: page, bar, box, unlit, line, held, switched off, the other receiver, label, letters


def snap(c):
    """The nearest colour the display has, its hue first: greys rounded part by part come out green or pink"""
    near = lambda v, n: {max(0, min(n, int(v * n / 255) + d)) for d in (-1, 0, 1, 2)}; err = lambda q: sum((a - b) ** 2 for a, b in zip(q, c)) + 6 * sum(((q[i] - q[1]) - (c[i] - c[1])) ** 2 for i in (0, 2))
    return min(((round(r * 255 / 31), round(g * 255 / 63), round(b * 255 / 31)) for r in near(c[0], 31) for g in near(c[1], 63) for b in near(c[2], 31)), key=err)


mix = lambda a, b, k: tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def look(page, bar, key, seam, off, koff, dim, label, chosen=(0, 0, 0), foot=None):
    light = sum(page) > 380; unlit = mix(page, off, .45) if light else mix(page, seam, .6); foot = foot or mix(key, seam, .45 if light else .25); top = mix(key, (255, 255, 255), .6 if light else .16)
    return [page, bar, key, unlit, seam, off, koff, mix(koff, dim, .75), dim, label, chosen, top, *(mix(key, foot, i / 12) for i in range(13)), mix(seam, off, .55) if light else seam]


LOOKS = {'BLACKICE': look((4, 7, 11), (12, 20, 30), (18, 30, 43), (34, 51, 68), (62, 84, 104), (100, 122, 141), (150, 172, 190), (226, 236, 244)),
         'LAKE': look((23, 36, 48), (16, 27, 37), (9, 16, 24), (52, 72, 92), (82, 102, 121), (120, 137, 152), (176, 193, 206), (240, 245, 249)),
         'GHOST': look((0, 0, 0), (0, 0, 0), (18, 19, 21), (59, 61, 67), (70, 73, 79), (108, 111, 119), (152, 155, 162), (232, 233, 236)),
         'SLATE': look((9, 11, 13), (18, 22, 27), (24, 29, 34), (44, 51, 58), (68, 77, 86), (104, 114, 124), (152, 162, 172), (228, 232, 236)),
         'GLACIER': look((205, 220, 232), (236, 243, 248), (240, 246, 250), (168, 188, 205), (140, 160, 179), (98, 116, 134), (44, 64, 86), (14, 34, 56), (0, 84, 152)),
         'STRATA': look((206, 220, 232), (178, 199, 217), (239, 245, 250), (170, 187, 203), (122, 146, 168), (92, 111, 130), (40, 62, 86), (16, 38, 62), (44, 82, 118)),
         'TINT': look((246, 247, 248), (222, 228, 234), (232, 236, 240), (196, 203, 210), (140, 147, 156), (106, 114, 124), (50, 56, 64), (22, 26, 32), (40, 80, 120)),
         'CERAMIC': look((226, 234, 241), (254, 254, 254), (248, 251, 253), (178, 192, 205), (136, 156, 176), (98, 114, 130), (36, 52, 70), (20, 36, 54), (0, 88, 160)),
         'DRIFT': look((222, 223, 222), (252, 252, 252), (246, 247, 248), (180, 183, 188), (140, 144, 151), (103, 108, 115), (56, 61, 68), (24, 27, 32), (60, 66, 76))}
NAMES = ['DARK', *LOOKS]
CODE, TABLES, COLOUR = 0xFFC8EE90, 0xFFC91F4C, 0xFFCA0648; EDGE = 0xFFCBA910      # panel: pictures that nothing shows (mods/room.py)
COPY_AT = 0xFFF4E9F1                                     # and where Yaesu starts a copy to the display: mov.l #0x5BF94, r1; bsr.w start
ITEM, LABELS, BODY, END, SHOW = 2, 0xFFF7A600, 0xFFF7A800, 0xFFF7AA00, 0xFFED8830
EEPROM = 0x2B3


def stored(e, new=None):
    """The look by name in the radio's settings memory; new: the same memory with this one"""
    if new: e = bytearray(e); e[EEPROM] = 0xA0 | NAMES.index(new); return bytes(e)
    b = e[EEPROM]; return NAMES[b & 15] if b >> 4 == 10 and b & 15 < len(NAMES) else 'DARK'


def main_runs(rom):
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n)); text = b''.join(bytes([len(n)]) + (n.ljust(15) + '\x01').encode('utf-16-be') for n in NAMES)
    code, s = cc.build('style_body', BODY, True, {'changed': 0xFFF315D3, 'show': 0xFFEDB8E5, 'labels': LABELS, 'old_step': int.from_bytes(ledmenu.step(rom, ITEM)[1], 'big')}, {'LOOKS': len(LOOKS)})
    assert LABELS + len(text) <= BODY and BODY + len(code) <= END and set(rom[LABELS - MAIN:END - MAIN]) == {255}, len(code); assert peek(SHOW, 5) == bytes.fromhex('a80939b330'), peek(SHOW, 5).hex()
    return [(LABELS, b'\xff' * len(text), text), turned(rom, BODY, code), (*ledmenu.step(rom, ITEM), s['step'].to_bytes(4, 'big')), turned(rom, SHOW, b'\x05' + (s['labelled'] - SHOW & 0xFFFFFF).to_bytes(3, 'little') + b'\x03')]


def sub_runs(rom):
    at = lambda a, n: rom[a - SUB:a - SUB + n]; table = bytes(LEVELS) + b''.join(bytes(v for c in k for v in snap(c)) for k in LOOKS.values()); assert all(len(k) == len(LEVELS) + 16 for k in LOOKS.values())
    colour, c = cc.build('style_colour', COLOUR, False, {'levels': TABLES, 'looks': TABLES + len(LEVELS)}, {'STOPS': len(LEVELS)})
    edge, e = cc.build('style_edge', EDGE, False, {'new': c['new']})
    code, s = cc.build('style_panel', CODE, False, {'start': 0xFFF51049, 'turned': c['turned'], 'new': c['new'], 'room': c['room'], 'pictures': c['pictures'], 'plain': c['plain'], 'edge': e['edge'], 'fetch': e['fetch']}, {'LOOKS': len(LOOKS)})
    for (a, n), (first, last) in zip(((CODE, len(code)), (TABLES, len(table)), (COLOUR, len(colour)), (EDGE, len(edge))), room.STYLE): room.check(rom, a, n); assert first <= a and a + n - 1 <= last, (hex(a), n)
    assert at(COPY_AT, 9) == bytes.fromhex('fb1294bf050039') + (0xFFF51049 - COPY_AT - 6 & 0xFFFF).to_bytes(2, 'little'), at(COPY_AT, 9).hex()
    return [(CODE, at(CODE, len(code)), code), (COLOUR, at(COLOUR, len(colour)), colour), (EDGE, at(EDGE, len(edge)), edge), (TABLES, at(TABLES, len(table)), table), (COPY_AT, at(COPY_AT, 9), b'\x05' + (s['show'] - COPY_AT & 0xFFFFFF).to_bytes(3, 'little') + b'\x03' * 5)]


if __name__ == '__main__':
    lum = lambda c: sum(k * ((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else k * v / 3294 for k, v in zip((.2126, .7152, .0722), c)); con = lambda a, b: (max(lum(a), lum(b)) + .05) / (min(lum(a), lum(b)) + .05)
    for n, k in LOOKS.items():
        page, bar, box, unlit, line, held, off, other, dim, ink, chosen = k[:11]; foot = k[24]
        print(f'{n:9s}', *(f'{t} {con(a, b):4.1f}' for t, a, b in (('letters/page', ink, page), ('letters/bar', ink, bar), ('letters/key', ink, foot), ('label/key', dim, foot), ('other/page', other, page), ('off/key', off, foot), ('unlit/page', unlit, page), ('chosen', chosen if sum(page) > 380 else (255, 192, 0), page))), sep='  ')
