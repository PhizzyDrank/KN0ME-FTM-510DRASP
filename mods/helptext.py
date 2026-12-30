"""The setup menu in plain words: three lines, and below them what the chosen item, or the choice being made, does.

The words: mods/menuwords.py.  The body goes on sending four lines and the value; the panel (mods/c/help_panel.c) shows three of them, puts clearer names for the choices over Yaesu's, and
finds the explanation by the item's number and the value's letters.  So Yaesu's shared texts (one OFF for a dozen items) stay as they are, and so does the function list.
Our own settings that stood inside an item of Yaesu's now have a line of their own: FREQ COLOR B (behind 3), SCOPE COLOR and SCOPE SPEED (4), ACTIVITY VIEW (5), seven for the light above the dial (6), MY GLYPH (8), BIG CHANNEL NAME (21), BUSY CH LOCKOUT (47).  They share the place of
their parent in the body, which only remembers which of the lines is meant (mods/c/lines_body.c); the settings themselves are kept where they were (mods/c/own.h).  The numbers
from 4 on are therefore 1 to 14 higher than in Yaesu's manual.
The pages behind the items with '>' work the same way: three rows and the explanation of the chosen one (mods/pagewords.py, mods/c/page_panel.c).
Everything lies in pictures that Yaesu never shows (mods/room.py), none in the flash gap."""
import struct
import cc, menuwords, pagewords, room
from c4fm import MAIN, turned
SUB = 0xFFC00000
SPACE, HIGH = 5, 17
SAMPLED = {3: 224, 'A4': 224, 'A1': 224, 'A7': 224, 'A17': 224} | {f'A{n}': 240 for n in range(8, 15)}                 # their explanations leave room for a picture
CODE, PAGE_CODE = room.HELP_CODE, room.PAGE_CODE
PAINTERS = 0xFFF02E5C                                    # Yaesu's list of what repaints a part of this page: 0 the value, 1 all lines, 2-5 one line
VALUE_BOX, LINES, HEIGHT, RULE, HEADING = 0xFFF6AD81, 0xFFF6B12A, 0xFFF2C7A8, 0xFFF6B043, 0xFFF68500
TITLES, TITLE_COUNT = 0xFFF02CB4, 24
NAMES_LONG, STEP = 0xFFE8A4CF, 0x44
# the pages whose rows are explained: page, a row's length in the message, its flags, name, letters, value, letters, two bytes a letter; its list of painters, what draws all rows, and one
FORMS = ((34, 19, 2, 3, 16, 0, 0, 0, 0xFFF02F24, 0xFFF6D054, 0xFFF6D099), (35, 36, 2, 0, 0, 0, 0, 0, 0xFFF02F5C, 0xFFF6D824, 0xFFF6D869), (36, 34, 0, 1, 9, 13, 12, 0, 0xFFF02F94, 0xFFF6DF5A, 0xFFF6DF9F),
         (46, 38, 0, 2, 9, 20, 9, 1, 0xFFF02FCC, 0xFFF6E850, 0xFFF6E895), (47, 22, 0, 1, 12, 13, 9, 0, 0xFFF03144, 0xFFF720A2, 0xFFF720E7))
TURN, TOUCH, SEEN, BODY = 0xFFF28033, 0xFFF27804, 0xFFECF198, 0xFFF6C000


def alphabet():
    """94 letters of Roboto (mods/fonts, as on the main screen), capitals 12 rows high: {letter: (step, first column, 17 rows of levels 0-15)}"""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from mainscreen import FONT
    Z, out = 8, {}; f = ImageFont.truetype(str(FONT), round(12 * Z / .711)); f.set_variation_by_axes([560, 90]); top = f.getbbox('H')[1]
    for c in map(chr, range(33, 127)):
        n = f.getlength(c); im = Image.new('L', ((int(n / Z) + 8) * Z, 18 * Z)); ImageDraw.Draw(im).text((4 * Z, Z - top), c, font=f, fill=255)
        v = np.rint(np.asarray(im.resize((im.width // Z, 18), Image.BOX), float) / 17).astype(int); assert not v[HIGH:].any(), c
        x = np.flatnonzero(v.max(0)); out[c] = round(n / Z + .4), x[0] - 4, v[:HIGH, x[0]:x[-1] + 1]
    return out


def width(s, letters): return sum(letters[c][0] if c != ' ' else SPACE for c in s)


def wrapped(s, letters, most=314):
    """one line, or two: between two sentences if that fits, or else about equally long"""
    w = s.split(); long_ = lambda t: width(' '.join(t), letters)
    if long_(w) <= most: return s
    cuts = [i for i in range(1, len(w)) if max(long_(w[:i]), long_(w[i:])) <= most]; assert cuts, s
    i = min(cuts, key=lambda i: (not w[i - 1].endswith('.'), max(long_(w[:i]), long_(w[i:])))); return ' '.join(w[:i]) + '\n' + ' '.join(w[i:])


def packed(texts):
    """the commonest pairs of letters become one byte, 128-255, over and over"""
    t = [list(x.encode('ascii')) for x in texts]; pairs = []
    while len(pairs) < 128:
        n = {}
        for x in t:
            for p in zip(x, x[1:]): n[p] = n.get(p, 0) + 1
        best = max(n, key=lambda p: (n[p], p)); c = 128 + len(pairs)
        if n[best] < 3: break
        pairs.append(best)
        for x in t:
            i = 0
            while i < len(x) - 1:
                if (x[i], x[i + 1]) == best: x[i:i + 2] = [c]
                i += 1
    return bytes(b for p in pairs for b in p), [bytes(x) + b'\0' for x in t]


# where Yaesu makes the middle digit of a number over 99 from its tens: minus 10, and only two bits of it, so that 140 became 100; ours go to 143 and get three bits.  The list's lines, the headings
TENS = 0xFFF68539, 0xFFF692D5, 0xFFF6B5A4, 0xFFF6BF84, 0xFFF6C0D0, 0xFFF6D928, 0xFFF6F9C8, 0xFFF71A08


def records(activity=False, leveler=False):
    """{item, our own lines from OWN on}: name if ours, explanation, then value, what is shown, explanation ...; the same for the pages, {items}: mods/c/page_panel.c; and the table of pairs"""
    t, own = menuwords.table(), 131; ours = [k for v in menuwords.own(activity, leveler).values() for k in v]; keys = [*range(1, 129), *ours]; flat, shape = [], []
    letters = alphabet(); lines = lambda s, k=None: wrapped(s, letters, SAMPLED.get(k, 314))
    def add(k, part, blank=False):
        nonlocal flat
        for x in part: assert x.count('\n') < 2 and len(x) < 80 and (x or blank), x
        flat += part; shape.append((k, len(part)))
    for k in keys:
        name, about, choices = t[k]; part = ([name] if isinstance(k, str) else []) + [lines(about, k)]
        for v, s, h in choices: part += [v, s or v, lines(h, k)]
        add(own + ours.index(k) if isinstance(k, str) else k, part)
    for items, rows in pagewords.table(): add(items, [x for n, h, c in rows for x in (n, lines(h), *(y for v, h in c for y in (v, lines(h))), '')], True)
    pairs, coded = packed(flat); out, i = {}, 0
    for k, n in shape: out[k] = b''.join(coded[i:i + n]) + b'\0'; i += n
    return {k: d for k, d in out.items() if isinstance(k, int)}, {k: d for k, d in out.items() if isinstance(k, tuple)}, pairs, own


def build(rom, activity=False, white=None, colours=False, scope=False, leveler=False):
    """[(address, bytes)] of data and code, and the code's symbols.  rom: Yaesu's.  colours, scope: with samples of the frequency's and the band scope's colours"""
    rec, pages, pairs, own = records(activity, leveler); free, out, place = [list(r) for r in room.HELP], [], {}

    def put(n, d, align=1):
        a = next((r for r in free if r[1] - (r[0] + align - 1 & -align) >= len(d)), None); assert a, f'no room for {n}: {len(d)}'
        place[n] = a[0] + align - 1 & -align; a[0] = place[n] + len(d); out.append((place[n], d))
    small, table = list(alphabet().values()), b''            # three pieces of points, and by letter: where, how wide, step, first column
    for i in range(3):
        d = b''
        for step, x, v in small[32 * i:32 * i + 32]:
            h, w = v.shape; table += struct.pack('<HBb', len(d), w | step << 4, x); assert w < 16 > step; v = [[*r, 0][:w + 1 & ~1] for r in v.tolist()]; d += bytes(a | b << 4 for r in v for a, b in zip(r[::2], r[1::2]))
        put(f'part{i}', d)
    for n, d in sorted(rec.items(), key=lambda p: -len(p[1])): put(n, d)
    put('pairs', pairs); most = max(rec) + 1; put('sizes', table, 4); put('items', b''.join(struct.pack('<I', place.get(n, 0)) for n in range(most)), 4); put('parts', struct.pack('<3I', *(place[f'part{i}'] for i in range(3))), 4)
    for k, v in menuwords.TITLES.items(): put(k, v.encode())
    for n, d in sorted(pages.items(), key=lambda p: -len(p[1])): put(n, d)
    put('pages', b''.join(struct.pack('<2I', i, place[n]) for i, n in sorted((i, n) for n in pages for i in n)) + bytes(8), 4); put('forms', b''.join(bytes(f[1:8]) for f in FORMS)); put('one', struct.pack(f'<{len(FORMS)}I', *(f[10] for f in FORMS)), 4)
    put('all', b''.join(rom[f[8] + 20 - SUB:f[8] + 24 - SUB] for f in FORMS), 4)
    import shapes, glyphmenu
    more, defs = {}, {}
    if colours: import mainscreen, freqmenu; more |= {'digits_a': mainscreen.data(rom)[1]['digits_a'], 'stops': freqmenu.STOPS}; defs |= {'COLOURS': 1}
    if scope: import scopemenu, visual; more['shades'] = scopemenu.SHADES; defs |= {'SAMPLE_AT': f'{visual.SAMPLE:#x}'} if activity and leveler else {}; defs |= {'SCOPE_BLUE': scopemenu.NAMES.index('BLUE'), 'TALL': scopemenu.TALL}
    code, s = cc.build('help_panel', CODE[0] + 7 & ~7, False, {'preview': shapes.build(white)[1]['preview'], 'items': place['items'], 'parts': place['parts'], 'sizes': place['sizes'], 'pairs': place['pairs'], 'old_line': 0xFFF6B191, 'fill': 0xFFF4F36D, 'mark': 0xFFF4EE97, 'unmark': 0xFFF4EF9C, 'box_on': VALUE_BOX + 5, 'heading_on': HEADING + 4,
                                                          'old_lines': 0xFFF6A4CF, 'old_value': 0xFFF6A467, 'old_row_a': 0xFFF6A546, 'old_row_b': 0xFFF6A5C0, 'old_row_c': 0xFFF6A63C, 'old_row_d': 0xFFF6A6B8} | more,
                       menuwords.parents(activity, leveler) | {'OWN': own, 'ITEMS': most, 'TEXT_MOST': 88, 'SPACE': SPACE, 'DEAD': 222, 'GLYPHS': len(glyphmenu.CHOICES)} | defs)
    assert CODE[0] + 7 + len(code) <= CODE[1], len(code); out.append((CODE[0] + 7 & ~7, code)); at = PAGE_CODE[0] + 7 & ~7
    code, t = cc.build('page_panel', at, False, {n: place[n] for n in ('pages', 'forms', 'one', 'all')} | {n: s[n] for n in ('unpack', 'say')} | {'fill': 0xFFF4F36D, 'unmark': 0xFFF4EF9C}, {'TEXT_MOST': 88})
    assert at + len(code) <= PAGE_CODE[1], len(code); out.append((at, code)); return out, s | {n: a for n, a in t.items() if n.startswith(('rows_', 'row_')) and n not in s}, place


def sub_runs(rom, activity=False, white=None, colours=False, scope=False, leveler=False):
    """white: as in mods/shapes.py, whose code draws the glyph beside MY GLYPH's explanation"""
    at = lambda a, n: rom[a - SUB:a - SUB + n]; parts, s, place = build(rom, activity, white, colours, scope, leveler); out = []
    for a, d in parts: room.check(rom, a, len(d)); out.append((a, at(a, len(d)), d))
    jump = lambda a, to, n=5: (a, at(a, n), b'\x04' + (to - a & 0xFFFFFF).to_bytes(3, 'little') + b'\x03' * (n - 4))
    want = [0xFFF6A467, 0xFFF6A4CF, 0xFFF6A546, 0xFFF6A5C0, 0xFFF6A63C, 0xFFF6A6B8]; assert at(PAINTERS, 24) == struct.pack('<6I', *want)
    out.append((PAINTERS, at(PAINTERS, 4), struct.pack('<I', s['value']))); out.append((PAINTERS + 8, at(PAINTERS + 8, 16), struct.pack('<4I', *(s[f'row_{c}'] for c in 'abcd'))))
    assert at(HEADING, 4) == bytes.fromhex('60c0a081'); assert at(VALUE_BOX, 5) == bytes.fromhex('7100e4a181'), at(VALUE_BOX, 5).hex(); assert at(RULE, 3) == bytes.fromhex('7544a7')
    out += [jump(VALUE_BOX, s['box']), jump(LINES, s['instead'], 4), jump(HEIGHT, s['height'], 4), jump(HEADING, s['heading'], 4), (RULE, at(RULE, 3), at(RULE, 2) + bytes([126]))]
    for a in TENS: assert at(a, 4) == bytes.fromhex('60a16431'), hex(a); out.append((a + 3, b'\x31', b'\x71'))
    for i, (_, _, _, _, _, _, _, _, t, every, single) in enumerate(FORMS):
        old = struct.unpack('<10I', at(t, 40)); assert old[0] == 0xFFF55660 and at(every, 10) == bytes.fromhex('608090899082900bb80b') and at(single, 10) == bytes.fromhex('608090899082900b800c'), hex(t)
        out += [jump(every, s[f'rows_{i}'], 4), (t + 24, at(t + 24, 16), struct.pack('<I', s[f'row_{i}']) * 4)]
    for i in range(TITLE_COUNT):
        a = TITLES + 8 * i; n, _, _, _, p = struct.unpack('<4BI', at(a, 8))
        if not 1 <= i <= 23: continue
        t = at(p, n).decode()
        if t in menuwords.TITLES: w = menuwords.TITLES[t]; out.append((a, at(a, 8), bytes([len(w)]) + at(a + 1, 3) + struct.pack('<I', place[t])))
    a, *said = menuwords.ADD; old, new = (t.encode('utf-16-le') for t in said); assert at(a, 44) == old and len(new) == 44; out.append((a, old, new))
    assert len(out) >= len(parts) + 6 + len(menuwords.TITLES); return out


def names(rom):
    """the long names, over what mods/names.py has made of them.  [(address, old, new)] with that already in rom"""
    out = []                                             # by place: Yaesu's hidden LANGUAGE has the 127th, and no number
    for n, (name, _, _) in menuwords.table().items():
        if isinstance(n, int) and name: a = NAMES_LONG + STEP * (n - 1 + (n > 126)); out.append((a, rom[a - MAIN:a - MAIN + 33], name.ljust(16).encode('utf-16-be') + bytes([len(name)])))
    return out


def main_runs(rom, activity=False, leveler=False):
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n))
    code, s = cc.build('lines_body', BODY, True, {'turn_on': TURN + 4, 'touch_on': TOUCH + 4}, menuwords.parents(activity, leveler))
    assert set(rom[BODY - MAIN:BODY + 512 - MAIN]) == {255} and len(code) <= 512; assert peek(TURN, 4) == peek(TOUCH, 4) == bytes.fromhex('7ea66080'), (peek(TURN, 4).hex(), peek(TOUCH, 4).hex())
    go = lambda a, f, op=b'\x04': turned(rom, a, op + (s[f] - a & 0xFFFFFF).to_bytes(3, 'little'))
    return [turned(rom, BODY, code), go(TURN, 'turn'), go(TOUCH, 'touch'), go(SEEN, 'seen', b'\x05')]
