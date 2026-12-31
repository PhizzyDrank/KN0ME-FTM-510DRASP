"""The main screen as one design, in the FTX-1's language (the FTX-1 project: docs/redesign.md, rd_grid.c, rd_status.c, icom_meters.c), drawn for 320 x 240.

  Bar      dark (0x18E4), plain white words packed from the left, thin dividers, red only for REC and MUTE
  Keys     VFO or memory, RX/TX and mode on the FTX-1's machined key; white letters on the selected receiver, grey on the other
  Pairs    a grey label and its white value: TSQ 88.5
  Meter    LED segments, white, light blue at the top end; volume a block in the frequency's colour on a thin track, the squelch while it is turned an amber one
  Transmit the frequency and the TX key turn red, nothing else

The letters are Roboto Bold, as there (mods/fonts, SIL Open Font License): the large ones as outlines (mods/letters.py), the small ones, drawn most often, as 4-bit coverage at the size
they are shown.  Nothing is enlarged on the radio.  All of it lies in pictures that Yaesu never shows (mods/room.py), none in the flash gap."""
import struct
from pathlib import Path
import room
import numpy as np
from PIL import Image, ImageDraw, ImageFont
FONT = Path(__file__).resolve().parent / 'fonts/Roboto-VF.ttf'
RINGS = '\x7f\x80'                                       # APRS: a ring with a dot, a ring
ALL = ''.join(map(chr, range(33, 127)))
#        capitals' height, weight, width, tracking, characters
SIZES = {'word': (12, 700, 82, 1, ALL + RINGS), 'label': (8, 700, 95, 1, 'VOLSQP')}
LARGE = (38, 82, 2), (32, 78, 1), (23, 76, 1)             # calls, names, long names: capitals' height, width, tracking
BAR, GREY, OFF_KEY, AMBER, RED = (25, 28, 33), (156, 154, 173), (140, 142, 148), (255, 150, 32), (255, 40, 24)
LIT, HIGH, UNLIT, UNLIT_HIGH, TRACK, LINE = (255, 255, 255), (112, 170, 255), (32, 40, 48), (24, 32, 49), (52, 52, 60), (45, 48, 56)


def face(w, h):
    """chaotic_rd_face: lit from above, corners cut"""
    k = (np.arange(h) / (h - 1))[:, None]; f = np.array([56, 58, 65]) - np.array([38, 39, 43]) * k; f[1] = 92, 96, 106; f = np.repeat(f[:, None], w, 1)
    for i, n in ((0, 2), (h - 1, 2), (1, 1), (h - 2, 1)): f[i, :n] = f[i, w - n:] = 0
    return f


def letters(name):
    """{character: (levels 0-15, first column, step)}, the first row, the width of a space.  Row 0 is the capitals' top."""
    cap, weight, wide, track, chars = SIZES[name]; Z = 8; f = ImageFont.truetype(str(FONT), round(cap * Z / .711)); f.set_variation_by_axes([weight, wide]); top = f.getbbox('H')[1]; raw = {}
    for c in chars:
        n = f.getlength(c) if c not in RINGS else cap * Z; w = int(np.ceil(n / Z)) + 6; im = Image.new('L', (w * Z, (cap * 2) * Z)); d = ImageDraw.Draw(im)
        if c in RINGS:
            d.ellipse((3 * Z, Z, (cap + 1) * Z, (cap - 1) * Z), outline=255, width=round(1.6 * Z))
            if c == RINGS[0]: m = (cap + 4) * Z / 2; d.ellipse((m - 2 * Z, cap * Z / 2 - 2 * Z, m + 2 * Z, cap * Z / 2 + 2 * Z), fill=255)
        else: d.text((3 * Z, cap // 2 * Z - top), c, font=f, fill=255); 
        if c in RINGS: im = im.transform(im.size, Image.AFFINE, (1, 0, 0, 0, 1, -(cap // 2) * Z))
        raw[c] = np.rint(np.asarray(im.resize((w, cap * 2), Image.BOX), float) / 17).astype(int), round(n / Z) + track
    rows = np.flatnonzero(sum(v.max(1) for v, _ in raw.values())); a, b = rows[0], rows[-1] + 1; out = {}
    for c, (v, step) in raw.items(): x = np.flatnonzero(v.max(0)); out[c] = v[a:b, x[0]:x[-1] + 1], x[0] - 3, step
    return out, a - cap // 2, round(f.getlength(' ') / Z) + track


def packed(name):
    """a stored font of mods/c/mainscreen_panel.c: header, table, and the points of its two halves; each letter with its own rows only"""
    g, first, space = letters(name); table, dots = b'', [b'', b'']
    for i in range(96):
        c, half = chr(33 + i), i >= 48
        if c not in g: table += struct.pack('<HBBbbBB', 0, 0, space, 0, 0, 0, 0); continue
        v, x, step = g[c]; rows = np.flatnonzero(v.max(1)); y = rows[0]; v = v[y:rows[-1] + 1]; h, w = v.shape; v = np.pad(v, ((0, 0), (0, w & 1)))
        table += struct.pack('<HBBbbBB', len(dots[half]), w, step, x, first + y, h, 0); dots[half] += (v[:, ::2] | v[:, 1::2] << 4).astype('u1').tobytes()
    return struct.pack('<BBH', SIZES[name][0], space, 0), table, dots


def large():
    """the outlines: sizes, table, shapes"""
    import letters as L
    from letter_outlines import SHAPES, SPACE
    sizes = table = shapes = b''
    for cap, wide, apart in LARGE: down = round(cap * 65536 / L.CAPITAL); across = round(down * L.advance(wide)); sizes += struct.pack('<HHBBBB', across, down, cap, round(SPACE * across / 65536) + apart, apart, 0)
    for step, top, foot, s in SHAPES.values(): table += struct.pack('<HBBhh', len(shapes), step, 0, top, foot); shapes += bytes.fromhex(s)
    return sizes, table, shapes


GROUPS = ('M-ALL', 'M-AIR', 'M-VHF', 'M-UHF', 'M-OTH', 'PMG', '', 'PMG', 'M-RPT', 'M-GRP')
WORDS = {'NONE': '', 'VFO': 'VFO', 'WX': 'WX', 'HOME': 'HOME', 'GROUP': GROUPS, 'P': 'P', 'X': 'X', 'R': 'R', 'GM': 'GM', 'MODE': ('', 'FM', 'AM', 'WFM', 'DW', 'DN', 'VW', 'DMR'), 'MAIL': 'MSG', 'BELL': 'BELL',
         'TONE': ('', 'TN', 'TSQ', 'RTN', 'DCS', 'PR', 'PAG', 'DC', 'T-D', 'D-T', 'JR'), 'SHIFT': ('', '-', '+', '+-'), 'TX': 'TX', 'RX': 'RX', 'DG': ('DG', 'DG TX'), 'S': 'S', 'PO': 'PO', 'VOL': 'VOL', 'SQL': 'SQL',
         'ICON': ('REC', 'PAUSE', 'MUTE', 'LOCK', 'BT', 'GPS', 'VOX', 'APO', 'DTMF', 'LOG')}
SUB = 0xFFC00000
ROOMS = room.SCREEN
CODE = room.SCREEN_CODE
GROUND, PAGE, ITEMS = 0xFFF4A99F, 0xFFF4A879, 0xFFEF4154  # Yaesu's background and full paint of the page; its 32 item routines
BOOT, BOOT_AT = 0xFFF58AEB, 0xFFF58741                    # the start-up screen's letters: painter, and where its window is set
STRIP = 0xFFF55940                                       # Yaesu's painter of the top bar, for all pages
UPPER = 0xFFF457C6, 0xFFF461AC, 0xFFF44DC2               # the pages with one receiver: band scope, sound pictures, text lines; the painter of their upper part,
SINGLE = 0xFFEF4020, 0xFFEF407C, 0xFFEF3FC4              # and their item routines, of which 5-17 are the receiver's
GRID, WHITE_LINE = (0xFFF455A9, 0xFFF455DD, 0xFFF45F2F), (0xFFF45F09, 0xFFF44C9C)      # where the colours of grid and dividing line are
FACES = 0xFFF006C0                                       # headers of the big white digits: the dash, then 0-9


def words():
    out, at = b'', {}
    for k, v in WORDS.items():
        at[k] = len(out) // 8
        for t in (v,) if isinstance(v, str) else v: assert len(t) < 8; out += t.encode().ljust(8, b'\0')
    return out, at


def lower_digits(rom):
    """Yaesu's own big digits at 0.68 of their size, from their own pixels: 26 x 29 in rows of 28, 4 bits a point"""
    from pictures import find, pixels
    big = [p for p in sorted(find(rom), key=lambda p: p.addr) if FACES <= p.addr < FACES + 0x8A and p.w > 20][:11]; big = big[1:] + big[:1]; assert len(big) == 11, [(hex(p.addr), p.w, p.h) for p in big]; out = b''
    for p in big:
        m = Image.fromarray(np.array([(v >> 5 & 63) * 255 // 63 for v in pixels(rom, p)], 'u1').reshape(p.h, p.w)); v = np.rint(np.asarray(m.resize((26, 29), Image.LANCZOS), float) / 17).astype('u1'); v = np.pad(v, ((0, 0), (0, 2)))
        out += (v[:, ::2] | v[:, 1::2] << 4).tobytes()
    assert len(out) == 11 * 29 * 14; return out


def data(rom):
    """lettering, words and lower digits where they go: [(address, old, new)], {name: address}.  The places are the same whatever else is in rom"""
    text, _ = words(); peek = lambda a, n: rom[a - SUB:a - SUB + n]; out, place, free = [], {}, [list(r) for r in ROOMS]

    def put(n, d):
        a = next((r for r in free if r[1] - (r[0] + 3 & ~3) >= len(d)), None); assert a, f'no room for {n}: {len(d)}'
        place[n] = a[0] + 3 & ~3; a[0] = place[n] + len(d); out.append((place[n], peek(place[n], len(d)), d))
    sizes, table, shapes = large(); low = lower_digits(rom); fonts = {k: packed(k) for k in SIZES}; cut = 6 * 29 * 14
    parts = {'shapes': shapes, 'outlines': table, 'sizes': sizes, 'digits_a': low[:cut], 'digits_b': low[cut:], 'words': text} | {f'{k}{i}': d for k, (_, _, two) in fonts.items() for i, d in enumerate(two)}
    for n, d in sorted(parts.items(), key=lambda p: -len(p[1])): put(n, d)
    for k, (head, tab, _) in fonts.items(): put({'word': 'letters'}.get(k, k), head + struct.pack('<II', place[f'{k}0'], place[f'{k}1']) + tab)
    return out, place


def sub_runs(rom, colours, menu, names, white=None):
    """rom: with our other changes in it.  colours: mods/freqmenu.py is there; menu: mods/glyphmenu.py is; names: mods/bigname.py is; white: as for mods/shapes.py."""
    import cc, freqmenu, glyphmenu, shapes as shapes_
    _, at = words(); own = (Path(__file__).resolve().parents[1] / 'firmware/sub.bin').read_bytes(); peek = lambda a, n: rom[a - SUB:a - SUB + n]; fonts = SIZES; out, place = data(rom)
    names = {k: v for k, v in place.items() if k not in {f'{f}{i}' for f in SIZES for i in (0, 1)}}
    defs = {f'W_{k}': v for k, v in at.items()} | {'HAS_COLOURS': int(bool(colours)), 'HAS_NAMES': int(bool(names)), 'GLYPHS': len(glyphmenu.CHOICES) if menu else 0}
    code, s = cc.build('mainscreen_panel', CODE[0], False, names | {'text_code': 0xFFC0190B, 'ctcss': 0xFFC01A5B, 'dcs': 0xFFC01B55, 'stops': freqmenu.STOPS, 'colours': freqmenu.STOPS - 1, **({'arts': shapes_.place()[1], 'lined': shapes_.build(white)[1]['lined']} if menu else {'arts': 0, 'lined': 0}),
                                                                    'open': 0xFFF4EA17, 'flush': 0xFFF4F0D6, 'tiles': 0xFFF4AF90, 'band': 0xFFF4B0E1, 'big_digits': 0xFFF55AC8}, defs)
    assert CODE[0] + len(code) <= CODE[1], len(code); out.append((CODE[0], peek(CODE[0], len(code)), code))
    for a, old, d in out: room.check(own, a, len(d)); assert old == own[a - SUB:a - SUB + len(d)], hex(a)     # and nothing else of ours is there
    jump = lambda a, to: (a, peek(a, 5), b'\x04' + (to - a & 0xFFFFFF).to_bytes(3, 'little') + b'\x03')
    entries = lambda a, n, to: (a, peek(a, 4 * n), struct.pack('<I', s[to]) * n)
    for a, first in zip(SINGLE, (0xFFF45173, 0xFFF45B07, 0xFFF44909)): assert peek(a + 20, 4) == struct.pack('<I', first), hex(a)
    colour = lambda a, old, c: (a + 2, old, struct.pack('<H', c[0] >> 3 << 11 | c[1] >> 2 << 5 | c[2] >> 3))
    for a in GRID: assert peek(a, 4) == bytes.fromhex('f8092c63'), hex(a)
    for a in WHITE_LINE: assert peek(a, 4) == bytes.fromhex('f809ffff'), (hex(a), peek(a, 4).hex())
    assert peek(BOOT, 5) == bytes.fromhex('60409009d3') and peek(BOOT_AT, 6) == bytes.fromhex('3d045a3d0396')      # the start-up screen's window for the callsign: from 90, 150; now the whole width, from 135
    out += [(BOOT, peek(BOOT, 4), b'\x04' + (s['boot'] - BOOT & 0xFFFFFF).to_bytes(3, 'little')), (BOOT_AT, peek(BOOT_AT, 6), bytes.fromhex('3d04003d0387'))]
    return out + [jump(GROUND, s['ground']), jump(PAGE, s['page']), jump(STRIP, s['strip']), entries(ITEMS + 12, 29, 'item')] + [jump(a, s['upper']) for a in UPPER] \
        + [entries(a + 20, 13, 'single') for a in SINGLE] + [colour(a, b'\x2c\x63', (52, 54, 60)) for a in GRID] + [colour(a, b'\xff\xff', LINE) for a in WHITE_LINE]
