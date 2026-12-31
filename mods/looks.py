"""Colours for the 510D's panel, carried over from the FTX-1 project (the FTX-1 project: FREQ and TEXT on its CUSTOM page).

  DIGITS  the selected band's frequency: 15 plain colours and 20 gradients, one shade a row.  They replace WHITE of the radio's own
          FREQUENCY COLOR menu; the 510D's digits do not turn red on transmit, Yaesu's neither.
  ACCENT  Yaesu's orange-red (0xF980: volume bar, chosen menu lines, buttons): 15 colours.

No code changes: the 510D keeps its digits as pictures, so new ones go to blank flash and the picture headers point there; the accent is
changed in the palettes and in the drawing calls that name the colour.  For the emulator: the file check of a real radio is unsolved.

  python3 mods/looks.py                       lists the choices
  python3 mods/looks.py EMBER AMBER           writes mods/build/EMBER-AMBER.json: [address, old bytes, new bytes], as in the FTX-1 project"""
import json, re, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'rxvm'))
from pictures import BASE, PALETTES, find, pixels
MAIN = 0xFFE80000
BLANK, BLANK_END = 0xFFF84000, 0xFFFD7C00                # erased flash above the program
DIGITS = range(0xFFF006C0, 0xFFF0074A)                   # headers of the white 38x42 digits, point and dash
SMALL = range(0xFFEFF400, 0xFFEFF448)                    # the white 17x20 ones: 0 2 3 5 6 7, for steps under 1 kHz
YAESU = 0xF980
# name: solid, gradient's name, its top and bottom (freq/digits.c)
C = [('BLUE', 0x633F, 'CYAN-VIOLET', (70, 215, 255), (110, 70, 255)), ('WHITE', 0xFFFF, 'ICE', (255, 255, 255), (110, 170, 255)),
     ('ORANGE', 0xFC00, 'FLAME', (255, 225, 60), (255, 105, 0)), ('TEAL', 0x05F6, 'SEA', (150, 255, 130), (0, 160, 200)),
     ('GREY', 0x9D98, 'STEEL', (225, 232, 240), (90, 120, 170)), ('YELLOW', 0xFEE0, 'SPRING', (255, 240, 80), (50, 200, 80)),
     ('GREEN', 0x06A8, 'FOREST', (200, 255, 90), (0, 150, 95)), ('SKY', 0x05FF, 'DEEP', (170, 250, 255), (0, 105, 255)),
     ('VIOLET', 0xAAFF, 'LAVENDER', (228, 205, 255), (125, 50, 255)), ('RUBY', 0xD809, 'RED FADE', (255, 45, 35), (48, 0, 0)),
     ('PINK', 0xF985, None, 0, 0), ('CORAL', 0xFBEC, None, 0, 0), ('LIME', 0xAFE5, 'LIME FADE', (170, 255, 60), (17, 26, 6)),
     ('SLATE', 0x8C72, 'DARK', (140, 142, 148), (14, 14, 15)), ('CYAN', 0x07FF, 'CYAN FADE', (0, 255, 255), (0, 26, 26))]
SOLID = {n: v for n, v, *_ in C}
GRADIENT = {g: (a, a, b, b) for _, _, g, a, b in C if g}
GRADIENT = {g: (a, tuple((x + y) // 2 for x, y in zip(a, b)), tuple((x + y) // 2 for x, y in zip(a, b)), b) for g, (a, _, _, b) in GRADIENT.items()}
GRADIENT |= {'SUNSET': ((255, 225, 40), (255, 70, 130), (255, 70, 130), (120, 60, 255)), 'CANDY': ((255, 80, 190), (255, 235, 70), (255, 235, 70), (0, 225, 255)),
             'AURORA': ((170, 255, 60), (0, 210, 190), (0, 210, 190), (190, 70, 255)), 'CHROME': ((250, 253, 255), (60, 130, 235), (150, 85, 35), (255, 240, 200)),
             'NEON': ((0, 255, 255), (90, 110, 255), (90, 110, 255), (255, 40, 220)), 'PLASMA': ((255, 60, 235), (130, 40, 255), (130, 40, 255), (28, 8, 70)),
             'EMBER': ((255, 235, 60), (255, 115, 0), (255, 115, 0), (46, 14, 0))}
ACCENT = SOLID | {'AMBER': 0xFE00}
# instructions that load the accent (mov #0xF980): bars, frames, the volume line
CALLS = (0xFFF3ED2A, 0xFFF3ED46, 0xFFF3ED62, 0xFFF3ED7E, 0xFFF54909, 0xFFF5494C, 0xFFF56CB5, 0xFFF57D3F, 0xFFF59945, 0xFFF60235, 0xFFF684ED,
         0xFFF6B23F, 0xFFF6B3C9, 0xFFF732EF)
rgb = lambda v: ((v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31)
pack = lambda c: int(c[0]) >> 3 << 11 | int(c[1]) >> 2 << 5 | int(c[2]) >> 3


def shade(style, y, h):
    """The colour of row y of h."""
    if style in SOLID: return rgb(SOLID[style])
    a, b, c, d = GRADIENT[style]; up = h // 2
    if y >= up: a, b, y, h = c, d, y - up, h - up
    else: h = up
    return tuple((p * (h - 1 - y) + q * y) // (h - 1) for p, q in zip(a, b))


def digits(rom, style):
    runs, at = [], BLANK
    for s in find(rom):
        if s.addr not in DIGITS and s.addr not in SMALL: continue
        rows, px = [], pixels(rom, s)
        first = 0 if s.h == 42 else 42 - s.h             # the point and the small digits stand at the digits' foot
        for y in range(s.h):
            col = shade(style, min(41, y + first), 42)
            rows += [pack([v * k / 255 for v in col]) for k in (rgb(p)[1] for p in px[y * s.w:(y + 1) * s.w])]
        data = struct.pack(f'<{len(rows)}H', *rows); o = s.addr - BASE
        assert at + len(data) < BLANK_END and set(rom[at - BASE:at - BASE + len(data)]) == {255}
        runs += [(at, b'\xff' * len(data), data), (s.addr + 4, rom[o + 4:o + 9], struct.pack('<IB', at, 0))]
        at += (len(data) + 3) & ~3
    return runs


def accented(v, new):
    """v is Yaesu's accent mixed with black or white?  Then the same mix of the new one."""
    r, g, b = rgb(v); y = rgb(YAESU); k = (r - b) / y[0]
    if r - b < 40 or abs((g - b) - k * y[1]) > 7: return v
    return pack([min(255, b + k * n) for n in rgb(new)])


def accent(rom, name):
    new, runs, o = ACCENT[name], [], PALETTES - BASE
    old = struct.unpack_from('<6144H', rom, o); now = [accented(v, new) for v in old]
    for i, (a, b) in enumerate(zip(old, now)):
        if a != b: runs.append((PALETTES + 2 * i, struct.pack('<H', a), struct.pack('<H', b)))
    for a in CALLS:
        k = rom.index(b'\x80\xf9', a - BASE, a - BASE + 8); runs.append((BASE + k, b'\x80\xf9', struct.pack('<H', new)))
    raw = {}
    for s in find(rom):                                  # pictures with their colours in the pixels
        if s.format == 0 and s.data not in raw:
            raw[s.data] = 1; px = pixels(rom, s); n = [accented(v, new) for v in px]
            if n != list(px): runs.append((s.data, struct.pack(f'<{len(px)}H', *px), struct.pack(f'<{len(n)}H', *n)))
    return runs


def levels(look):
    """LEVEL, the 20th."""
    f = look.split(',') + [''] * 20
    if f[19] and not f[17]: raise ValueError('LEVEL needs GLYPHMENU')
    return bool(f[19])


def screens(look): return bool((look.split(',') + [''] * 22)[21])


def plain(look):
    """WORDS, the 21st: the setup menu in plain words, with explanations"""
    w = (look.split(',') + [''] * 21)[:21]
    if w[20] and not all(w[i] for i in (7, 11, 12, 13, 15, 16, 17)): raise ValueError('WORDS needs NAMES, FREQMENU, BIGNAME, BCLO, SCOPEMENU, SHARP and GLYPHMENU')
    return bool(w[20])


def active(look):
    """ACTIVITY, the 24th: who was heard on this frequency"""
    f = (look.split(',') + [''] * 24)[:24]
    if f[23] and not all(f[i] for i in (15, 18, 20)): raise ValueError('ACTIVITY needs SCOPEMENU, MAINSCREEN and WORDS')
    return bool(f[23])


def visuals(look): """VISUALIZER: where both the activity view and the leveler are"""; return active(look) and levels(look)


def runs(look):
    """look: 'DIGITS,ACCENT,GLYPH,ICONS,CALLS,METER,STRIP,NAMES,DIMMER,VOLTS,SCOPE,FREQMENU,BIGNAME,BCLO,TAGS,SCOPEMENU,SHARP,GLYPHMENU,MAINSCREEN,LEVEL,WORDS,SCREENS,TXRANGE,ACTIVITY,RXRANGE' by name; ICONS, CALLS, NAMES, DIMMER, VOLTS, FREQMENU, BIGNAME, BCLO, SCOPEMENU (SCOPE is then what it starts with), SHARP, GLYPHMENU, MAINSCREEN, LEVEL (which needs GLYPHMENU) WORDS (plain) and ACTIVITY (active) '1' or empty, TAGS KEYS or COLOR; each may be empty or left out (Yaesu's own)."""
    rom = (ROOT / 'firmware/sub.bin').read_bytes(); d, a, g, i, c, m, t, *_, o, f, k, _, b, w, x, y, z = (look.split(',') + [''] * 19)[:19]; words = plain(look); skinned = bool((look.split(',') + [''] * 22)[21]); view = active(look)
    out = (digits(rom, d) if d else []) + (accent(rom, a) if a else [])
    if t: import strip; s = strip.runs(rom, t); out += s
    if g or i: import glyphs; out += (glyphs.glyph(apply(rom, s) if t else rom, g) if g and not y else []) + (glyphs.icons(apply(rom, s) if t else rom) if i else [])
    if x: import sharp
    white = sharp.white(rom, words or skinned) if x and c else None        # who gets the characters that are no glyph
    if y or c: import shapes; out += shapes.runs(rom, white)
    if y: import glyphmenu; out += glyphmenu.sub_runs(rom, white)
    if c: import c4fm; out += c4fm.sub_runs(rom, white)
    if m: import meter; out += meter.runs(rom, m)
    if o and not w: import scope; out += scope.runs(rom, o)
    if f: import freqmenu; out += freqmenu.sub_runs(rom)
    if k: import bigname; out += bigname.sub_runs(rom, f, bool(y))
    if b: import tags; out += tags.runs(rom, b)
    if w: import scopemenu; out += scopemenu.sub_runs(rom)
    if view: import activity, mainscreen; out += activity.sub_runs(rom, mainscreen.data(rom)[1]['letters'])
    if x: out += sharp.runs(rom, not c, words or skinned)
    if words: import helptext; out += helptext.sub_runs(rom, view, white, bool(f and z), bool(w), bool(levels(look)))
    if words and a == 'AMBER': import darkkeys; out += darkkeys.runs(apply(rom, out), rom)
    if levels(look): import level; out += level.sub_runs(apply(rom, out))
    if visuals(look): import visual; out += visual.sub_runs(apply(rom, out), rom)
    if z: import mainscreen; out += mainscreen.sub_runs(apply(rom, out), f, y, k, white)      # last: it takes over places the others use
    if skinned:
        if not (x and z): raise ValueError('SCREENS needs SHARP and MAINSCREEN')
        import skin; out += skin.sub_runs(apply(rom, out), words)      # last: it stands before what the others left
    if words: import style; out += style.sub_runs(rom)
    return out


def main_runs(look):
    """the body's part: CALLS shows callers' glyphs and sends GLYPH with your own call; NAMES: clearer menu names; DIMMER: brightness in 14 steps; VOLTS: supply voltage in the strip; FREQMENU: 36 choices in FREQUENCY COLOR; BIGNAME: large memory names; BCLO: no transmitting on a busy channel; LEVEL: every voice equally loud"""
    g, _, c, _, _, n, b, v, _, f, k, l = (look.split(',') + [''] * 14)[2:14]; rom, out = (ROOT / 'firmware/main.bin').read_bytes(), []; words, view = plain(look), active(look)
    if f: import freqmenu; out += freqmenu.main_runs(rom, words)
    if k: import bigname; out += bigname.main_runs(rom, words)
    if l: import bclo; out += bclo.main_runs(rom, words)
    w, _, y = (look.split(',') + [''] * 18)[15:18]
    if f or k or w or y: import freqmenu; out += freqmenu.send_runs(rom, look.split(',')[10] if w else None, bool(f), g if y else None, levels(look), words, view)
    if w: import scopemenu, scopewindow; out += scopemenu.main_runs(rom, look.split(',')[10], words, visuals(look)) + scopewindow.main_runs(rom)
    if y: import glyphmenu; out += glyphmenu.main_runs(rom, g, bool(c), words)
    if v: import volts; out += volts.runs(rom)
    if b: import dimmer; out += dimmer.runs(rom)
    if n: import names; out += names.runs(rom)
    if c: import c4fm, callhold; out += c4fm.main_runs(rom, c4fm.NAMES.index(g) + 1 if g and not y else 0) + callhold.main_runs(rom)
    if (look.split(',') + [''] * 23)[22]: import txrange; out += txrange.main_runs(rom)
    if (look.split(',') + [''] * 25)[24]: import rxrange; out += rxrange.main_runs(rom)
    if words: import ledmenu, style; out += ledmenu.main_runs(rom) + style.main_runs(apply(rom, out, MAIN))
    if words: import helptext, plainwords; out += helptext.main_runs(rom, view, bool(levels(look))); new = apply(rom, out, MAIN); out += helptext.names(new) + plainwords.runs(new)
    if view: import activity; out += activity.main_runs(rom)
    if levels(look): import level; out += level.main_runs(apply(rom, out, MAIN), words)
    if screens(look): import pmg; out += pmg.main_runs(apply(rom, out, MAIN))
    return out


def apply(rom, rs, base=BASE):
    b = bytearray(rom)
    for at, old, new in rs:
        o = at - base; assert b[o:o + len(old)] == old, hex(at); b[o:o + len(new)] = new
    assert len(b) == len(rom); return bytes(b)


if __name__ == '__main__':
    if len(sys.argv) < 2: print('digits:', *SOLID, *GRADIENT, sep='  '); print('accent:', *ACCENT, sep='  '); sys.exit()
    look = ','.join((sys.argv[1:] + [''])[:2]); out = ROOT / 'mods/build' / (look.replace(',', '-').strip('-') + '.json'); out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({'name': f'Colours: {look}', 'cpu': 'SUB V01.10', 'runs': [[f'0x{a:08X}', o.hex(), n.hex()] for a, o, n in runs(look)]}))
    print(out.relative_to(ROOT), sum(len(n) for _, _, n in runs(look)), 'bytes')
