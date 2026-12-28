"""The function list, keypads, memory list, setting pages and pop-ups in the FTX-1's language (the FTX-1 project: docs/redesign.md), at the screen's own resolution.

  Title    flat dark bar (0x18E4), white
  Rows     black, a thin line between them; the chosen one flat 0xFE00 with BLACK letters
  Keys     the FTX-1's machined key; the chosen one 0xFE00 with black letters
  Values   a flat dark box; while it is being changed 0xFE00 with black letters
  Letters  Roboto Bold (mods/fonts), black on the accent wherever they stand

Yaesu's pages stay: places, touch, keys and knobs are his.  His pages are put together from about 40 frames, some key words and a few routines for a line of text; mods/c/skin.c stands
before those.  The frames' own pictures are then never shown, and what is needed here lies in them: nothing in the flash gap."""
import os, struct
from pathlib import Path
import numpy as np
import mainscreen, meter, room
from PIL import Image, ImageDraw, ImageFont
from pictures import BASE, find, pixels
KEY, KEY_LIT, ROW, ROW_LIT, FIELD, FIELD_LIT, FLAT_LIT, WORD, WORD_DIM, WORD_LIT, TILE, TILE_LIT, TILE_DIM, MODE, MODE_DIM, METER, GROUND = range(17)
F = 0xFFF00000; W = 0xFFEF0000
FRAMES = {KEY: (0x2370, 0x2400, 0x240C, 0x2418, 0x2424, 0x2430, 0x243C, 0x2448, 0x2454, 0x1DDC), KEY_LIT: (0x237C, 0x2460, 0x246C, 0x2478, 0x2484, 0x2490, 0x249C, 0x1DD0),
          ROW: (0x2388, 0x2394, 0x23A0, 0x23AC, 0x23B8, 0x23C4, 0x23D0, 0x23DC), ROW_LIT: (0x1DAC, 0x1DB8, 0x1DC4, 0x1DE8, 0x1DF4, 0x1E00, 0x1E0C),
          FIELD: (0x24A8, 0x24C0, 0x24CC, 0x24E4, 0x24F0, 0x2508, 0x2520, 0x252C, 0x2538, 0x2544, 0x2550, 0x255C, 0x2568, 0x2574, 0x258C, 0x25A4), FIELD_LIT: (0x24D8, 0x24FC, 0x2514, 0x2598), FLAT_LIT: (0x23E8, 0x23F4)}
N, D, L = WORD, WORD_DIM, WORD_LIT
WORDS = {'0': (0xCAFC, N, L), '1': (0xCB14, N, L), '2': (0xCB2C, N, L), '3': (0xCB44, N, L), '4': (0xCB5C, N, L), '5': (0xCB74, N, L), '6': (0xCB8C, N, L), '7': (0xCBA4, N, L), '8': (0xCBBC, N, L), '9': (0xCBD4, N, L),
         'A': (0xCBEC, N), '*': (0xCBF8, N, L), 'A ': (0xCC10, L), 'B': (0xCC1C, N, L), 'C': (0xCC34, N, L), 'D': (0xCC4C, N, L), 'E': (0xCC64, N, L), '#': (0xCC7C, N, L), 'N': (0xCC94, L), 'S': (0xCCAC, N, L), 'W': (0xCCC4, N, L),
         'FREQUENCY': (0xCD3C, N, L), 'MEM CH': (0xCD54, N, L), 'MEM LIST': (0xCD6C, N, L), 'CANCEL': (0xCD9C, N, L), 'DELETE': (0xCDB4, N, D, L), 'EDIT': (0xCDD8, N, D, L), 'OK': (0xCDFC, N, L),
         'RECALL': (0xCE14, N, D, D, L), 'WRITE': (0xCE44, N, D, L), 'M-GRP ON': (0xCE68, N, D, D, L), 'MR': (0xCE98, N, D, D, L), 'ENT': (0xCA3C, N, L), 'MTXT': (0xCA6C, N, L), 'Caps': (0xCA0C, D, L, N, L), 'Space': (0xCA9C, N, L, N, L),
         '#%^': (0xC964, N, L), '123': (0xC9A0, N, L), 'ABC': (0xC9D0, N, L)}
T = {'APRS': 0x1A88, 'CALLSIGN': 0x1AA0, 'CLONE': 0x1AB8, 'CONFIG': 0x1AD0, 'DATA': 0x1AE8, 'DISPLAY': 0x1B00, 'GM': 0x1B18, 'MEMORY': 0x1B30, 'OPTION': 0x1B48, 'RESET': 0x1B60, 'SCAN': 0x1B78, 'SIGNALING': 0x1BB4, 'TX/RX': 0x1BCC, 'WIRES-X': 0x1BE4}
TILES = {k: (0x10000 + a, TILE_LIT, TILE) for k, a in T.items()} | {'SD CARD': (0x11B90, TILE_DIM, TILE_LIT, TILE)}
MODES = [(0x11410, 'AM'), (0x11464, 'DMR'), (0x1147C, 'DN'), (0x11494, 'DW'), (0x114AC, 'FM'), (0x114C4, 'AM'), (0x11518, 'DMR'), (0x11530, 'DN'), (0x11548, 'DW'), (0x11560, 'FM'), (0x11578, 'VW'), (0x11590, 'WFM'), (0x115A8, 'VW'), (0x115C0, 'WFM')]
WORDS |= TILES | {n + ' ' * (i + 2): (a, MODE, MODE_DIM) for i, (a, n) in enumerate(MODES)}
SHORT = {'ACCESSORIES': 'ADD-ONS'}                        # on its tile only: one word, too long for it
KEYS = {0x11A64: METER, 0xCD84: KEY, 0xCD90: KEY_LIT, 0xC94C: FIELD_LIT, 0xC958: FIELD}
SIZES = {'text': (18, 700, 80, 1, (ASCII := ''.join(map(chr, range(33, 127))))), 'narrow': (17, 700, 75, 0, ASCII), 'small': (12, 700, 84, 1, ASCII), 'digit': (25, 700, 92, 1, '0123456789ABCDENSW*#'),
         'big': (16, 700, 88, 0, ASCII), 'slim': (15, 700, 75, 0, ASCII), 'tiny': (13, 700, 75, 0, ASCII), 'mark': (11, 700, 88, 0, '0123456789.FMAWDNVROLUE'), 'tag': (9, 700, 88, 1, 'TRX')}      # the PMG page
FINE = 'big', 'slim', 'tiny', 'mark'
# who writes a line of text (the return address), from the left or in the middle of his 14-point cells
SAID = '', 'FM', 'AM', 'WFM', 'DW', 'DN', 'VW', 'DMR', 'VOLUME', 'PMG IS FULL. REPLACE?', 'REMOVE FROM PMG?', 'REPLACE', 'REMOVE', 'CANCEL', 'with '      # the PMG page and its questions
LEFT, MIDDLE, ROW_NAME = 1, 2, 3
MORE = 0xFFF4E04D, 0xFFF4E3C3, 0xFFF4E3E6, 0xFFF4E407, 0xFFF4E42A, 0xFFF4E44D, 0xFFF4E470                  # the pop-ups
LINES = {0xFFF4E4C9: MIDDLE, 0xFFF4E51A: MIDDLE, 0xFFF4E55A: MIDDLE} | {a + 4: MIDDLE for a in MORE} | {a: MIDDLE for a in (0xFFF684D0, 0xFFF685AF, 0xFFF6C8C3, 0xFFF4C9DE, 0xFFF6AE2F, 0xFFF6AE7C, 0xFFF6AEEB, 0xFFF6AF7B, 0xFFF6AFCE)} \
    | {0xFFF6B678: ROW_NAME} | {a: LEFT for a in (0xFFF4CB65, 0xFFF4CCF9)}
UPRIGHT = 18, 20, 21, 28, 29, 30, 31                     # Yaesu's large letters that become Roboto (and 33, 38-40, 54, 55); the slanted ones stay
PMG_ITEMS = 0xFFEF407C                                   # who draws which part of the PMG page: 5-17 the receiver, 18 the lower part
ROOM = 0xFFE3ADC2, 0xFFE574C2                            # the frames 0xFFF02394-0xFFF023DC
FIRST = 0xFFEFC900
rgb = lambda r, g, b: r >> 3 << 11 | g >> 2 << 5 | b >> 3
BAR, LINE, DIM = rgb(25, 28, 33), rgb(45, 48, 56), rgb(92, 95, 104)
DARK = rgb(16, 18, 22)
# Yaesu's blue and greys in the program (the two bytes themselves): title bars and panels, a panel's lower part, lines and the pop-ups' edges, words that are switched off
GREYS = {
    BAR: (
        0xFFF3EDC5, 0xFFF3F472, 0xFFF408CC, 0xFFF40F1E, 0xFFF41778, 0xFFF417A8, 0xFFF4246E, 0xFFF42F8D, 0xFFF4BFA1, 0xFFF4C95E, 0xFFF4CD74, 0xFFF52FA9, 0xFFF59884, 0xFFF5989C,
        0xFFF5D53D, 0xFFF5FB7A, 0xFFF60FF5, 0xFFF6252B, 0xFFF63798, 0xFFF64740, 0xFFF66282, 0xFFF66BA2, 0xFFF66FAD, 0xFFF67DC1, 0xFFF6845C, 0xFFF68685, 0xFFF6869D, 0xFFF68775,
        0xFFF68C64, 0xFFF69397, 0xFFF69A7F, 0xFFF6A38E, 0xFFF6B3A9, 0xFFF6B4CE, 0xFFF6B700, 0xFFF6C1C5, 0xFFF6C465, 0xFFF6CB24, 0xFFF6D2C8, 0xFFF6DA1D, 0xFFF6E2DD, 0xFFF6EAFB,
        0xFFF6F4AB, 0xFFF6FC06, 0xFFF704EE, 0xFFF70E23, 0xFFF713C4, 0xFFF71B7B, 0xFFF72344, 0xFFF761F2, 0xFFF76D88, 0xFFF778F4, 0xFFF784F6),
    DARK: (
        0xFFF3F48A, 0xFFF408F7, 0xFFF41790, 0xFFF42486, 0xFFF42FA5),
    LINE: (
        0xFFF401B9, 0xFFF40F60, 0xFFF43BD9, 0xFFF43C5A, 0xFFF4417C, 0xFFF455AB, 0xFFF455DF, 0xFFF45F31, 0xFFF4C618, 0xFFF4C63A, 0xFFF4C65C, 0xFFF4C67E, 0xFFF4C6A0, 0xFFF4C6C0,
        0xFFF4C6E3, 0xFFF4C8C7, 0xFFF4C8DF, 0xFFF4CA87, 0xFFF4CA9F, 0xFFF4E292, 0xFFF4E2B4, 0xFFF4E2D6, 0xFFF4E2F8, 0xFFF4E31A, 0xFFF4E33A, 0xFFF4E35D, 0xFFF5311C, 0xFFF537A7,
        0xFFF537BE, 0xFFF537EC, 0xFFF549F7, 0xFFF56D0E, 0xFFF59A2C, 0xFFF59A84, 0xFFF59AA8, 0xFFF59ACA, 0xFFF59AE6, 0xFFF5B0F1, 0xFFF674F8, 0xFFF67538, 0xFFF67CBD, 0xFFF68C92,
        0xFFF6919F, 0xFFF6928B, 0xFFF693F1, 0xFFF6A3E5, 0xFFF6B041, 0xFFF6BDA8, 0xFFF6BDD8, 0xFFF6BF44, 0xFFF6C090, 0xFFF6CB52, 0xFFF6D03E, 0xFFF6D112, 0xFFF6D31F, 0xFFF6DA4B,
        0xFFF6E30B, 0xFFF6EB29, 0xFFF6F4D9, 0xFFF70505, 0xFFF7141C, 0xFFF71433, 0xFFF71902, 0xFFF71BA9, 0xFFF72372, 0xFFF72B41, 0xFFF733A7, 0xFFF73F69, 0xFFF7484C, 0xFFF7505C,
        0xFFF75826),
    DIM: (
        0xFFF4AD78, 0xFFF5A90C, 0xFFF5DDBA, 0xFFF5F04C, 0xFFF684E9, 0xFFF6ADBB, 0xFFF6AF07, 0xFFF6DFE9, 0xFFF72DF1, 0xFFF732E7, 0xFFF74D73, 0xFFF75575, 0xFFF76CF4)}


def packed(name):
    mainscreen.SIZES[name] = SIZES[name]
    try: head, table, dots = mainscreen.packed(name)
    finally: del mainscreen.SIZES[name]
    if name in FINE:                                     # their steps in eighths of a point: rounded, a name would be a point wider for every other letter
        cap, weight, wide, _, chars = SIZES[name]; f = ImageFont.truetype(str(mainscreen.FONT), round(cap * 8 / .711)); f.set_variation_by_axes([weight, wide]); n = lambda c: round(f.getlength(c))
        table = b''.join(table[8 * i:8 * i + 3] + bytes([n(chr(33 + i)) if chr(33 + i) in chars else n(' ')]) + table[8 * i + 4:8 * i + 8] for i in range(96)); head = head[:1] + bytes([n(' ')]) + head[2:]
    return head, table, dots


def cells():
    """the letters for lines that keep Yaesu's 14-point cells: the same Roboto, each no wider than its cell, in the box of mods/sharp.py (rows 2-26)"""
    Z, out = 8, b''; f = ImageFont.truetype(str(mainscreen.FONT), round(18 * Z / .711)); f.set_variation_by_axes([700, 88]); top = f.getbbox('H')[1]
    for c in map(chr, range(33, 127)):
        im = Image.new('L', (40 * Z, 28 * Z)); ImageDraw.Draw(im).text((10 * Z, 5 * Z - top), c, font=f, fill=255); a, _, b, _ = im.getbbox(); w = min(b - a, 13 * Z); w = -(-w // Z) * Z
        cell = Image.new('L', (14 * Z, 28 * Z)); cell.paste(im.crop((a, 0, b, 28 * Z)).resize((min(b - a, w), 28 * Z), Image.LANCZOS), ((14 * Z - w) // 2 // Z * Z, 0))
        v = np.rint(np.asarray(cell.resize((14, 28), Image.BOX), float) / 17).astype(int)[2:27]
        if c == '0': v[10:14, 6:8] = 15                  # typed letters and calls: no O
        out += (v[:, ::2] | v[:, 1::2] << 4).astype('u1').tobytes()
    assert len(out) == 94 * 175; return out


def sub_runs(rom, words=False):
    """rom: with our other changes in it, mods/sharp.py and mods/mainscreen.py among them.  words: mods/menuwords.py is there: its names for the parts of the menu"""
    import cc, sharp
    own = (Path(__file__).resolve().parents[1] / 'firmware/sub.bin').read_bytes(); peek = lambda a, n: rom[a - BASE:a - BASE + n]; out, place, at = [], {}, [ROOM[0]]
    for p in find(own):
        size = p.w * p.h * (1 if p.format else 2)
        if p.data < ROOM[1] and p.data + size > ROOM[0]: assert p.addr - F in FRAMES[ROW], hex(p.addr)      # nothing else is kept there
    def put(n, d, k=4):
        a = -(-at[0] // k) * k; assert a + len(d) <= ROOM[1]; assert peek(a, len(d)) == own[a - BASE:a - BASE + len(d)]; at[0] = a + len(d); place[n] = a; out.append((a, peek(a, len(d)), d))
    for n in SIZES:
        head, table, two = packed(n)
        for i, d in enumerate(two): put(f'{n}{i}', d)
        put(n, head + struct.pack('<II', place[f'{n}0'], place[f'{n}1']) + table)
    names = __import__('menuwords').TITLES if words else {}; said = lambda w: SHORT.get(names.get(w, w), names.get(w, w)) if w in TILES else w.strip()
    parts = [(F + a, s, 0) for s, l in FRAMES.items() for a in l] + [(W + a, s, 0) for a, s in KEYS.items()] + [(W + a + 12 * i, s, k) for k, (a, *st) in enumerate(WORDS.values()) for i, s in enumerate(st)]
    done = {a for a, *_ in parts}; pics = {p.addr: p for p in find(own)}; grounds = [0]

    def ground(p):
        """the number of the colour most of a picture's edge has, black or one of Yaesu's greys"""
        v = pixels(own, p); w, h = p.w, p.h; edge = v[:w] + v[-w:] + v[::w] + v[w - 1::w]
        ok = [c for c in edge if c == 0 or 0x20 <= (c >> 11) * 8 <= 0x58 and abs((c >> 11) - (c & 31)) < 2 and abs((c >> 6 & 31) - (c & 31)) < 2]
        if len(ok) * 5 < len(edge) or ok.count(c := max(set(ok), key=ok.count)) * 6 < len(edge): return None
        if c not in grounds: grounds.append(c)
        return grounds.index(c)
    for p in pics.values():                              # small pictures with a grey ground: the ground goes
        if FIRST <= p.addr < F + 0x2600 and p.addr not in done and p.w < 220 and p.h < 60 and (g := ground(p)): parts.append((p.addr, GROUND, g))
    faces, of_font = 2**32 - 1096368, b''
    for f in range(12, 65):
        g = [ground(pics[h]) for h in struct.unpack('<95I', own[faces + 444 * (f - 12) + 8 - BASE:][:380]) if h in pics]; g = [x for x in g if x is not None]; of_font += bytes([max(set(g), key=g.count) if g else 0])
    put('grounds', struct.pack(f'<{len(grounds)}H', *grounds)); put('of_font', of_font)
    heads = {p.addr for p in find(own)}; assert all(a in heads for a, *_ in parts) and len({a for a, *_ in parts}) == len(parts)
    put('parts', b''.join(struct.pack('<HBB', (a - FIRST) >> 2, s, k) for a, s, k in sorted(parts))); put('words', b''.join(said(w).encode().ljust(16, b'\0') for w in WORDS))
    put('lines', b''.join(struct.pack('<IB3x', a, h) for a, h in LINES.items()) + bytes(8))
    put('said', b''.join(w.encode().ljust(24, b'\0') for w in SAID))
    hooks = {'str8': 0xFFF5166A, 'str16': 0xFFF51706, 'str16l': 0xFFF51799, 'cstr8': 0xFFF5198C, 'cstr16': 0xFFF51A34, 'remap8': 0xFFF51DEB, 'cremap8': 0xFFF51E77, 'blit': 0xFFF4F443}
    a = -(-at[0] // 8) * 8; names = {k: place[k] for k in (*SIZES, 'grounds', 'of_font', 'parts', 'words', 'lines', 'said')} | {f'{k}_on': v + 5 for k, v in hooks.items()} | {'large_on': 0xFFF51589, 'open': 0xFFF4EA17, 'flush': 0xFFF4F0D6, 'strip': 0xFFF55940, 'news_on': 0xFFF4EE97, 'asked_on': 0xFFF4E705, 'codes': 2**32 - 1395426, 'faces': 2**32 - 1096368 }
    led = struct.unpack('<HH', peek(meter.TABLE, 4))
    code, s = cc.build('skin', a, False, names, {'PARTS': len(parts), 'FIRST': hex(FIRST), 'TYPING': '0xFFF57000', 'TYPING_END': '0xFFF58000', 'LEDS': hex(meter.TABLE), 'LED_W': led[0], 'LED_H': led[1], 'UPRIGHT': sum(1 << f for f in UPRIGHT)} | ({'LOG': 1} if os.environ.get('SKIN_LOG') else {})); put('code', code, 8); assert place['code'] == a
    jump = lambda a, to: (a, peek(a, 5), b'\x04' + (to - a & 0xFFFFFF).to_bytes(3, 'little') + b'\x03')
    for k, v in hooks.items(): assert peek(v, 2) == b'\x71\x00' and peek(v + 2, 1)[0] == 256 - {'str8': 20, 'str16': 20, 'remap8': 20}.get(k, 24), k
    entries = lambda a, n, to: (a, peek(a, 4 * n), struct.pack('<I', s[to]) * n)
    def colours():                                       # one that another change has painted already stays
        for new, places in GREYS.items():
            for a in places:
                if (o := own[a - BASE:a - BASE + 2]) == peek(a, 2): yield a, o, struct.pack('<H', new)
    return out + [(sharp.ALPHABET, peek(sharp.ALPHABET, 94 * 175), cells()), jump(0xFFF6B1B9, s['tiles']), jump(0xFFF464A7, s['pmgs']), jump(0xFFF461AC, s['head']), jump(0xFFF461A6, s['heard']), jump(0xFFF4E6FF, s['asked']), entries(PMG_ITEMS + 20, 13, 'nothing'), entries(PMG_ITEMS + 72, 1, 'rows'), jump(0xFFF68645, s['edges']), jump(0xFFF51584, s['large_in'])] + [jump(v, s[k]) for k, v in hooks.items()] + list(colours())
