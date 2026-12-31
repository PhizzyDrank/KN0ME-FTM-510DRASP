"""Room for our own things in the panel's flash outside the gap (mods/release.py): pictures in Yaesu's program that nothing shows, most of them from its sister models.
His update file names every one of these bytes, so any update writes them and a file for the radio may hold what we like there.

Why they are unused.  A picture is reached only through its 12-byte header.  The program always names a header whole, in an instruction or in a table of addresses: of the 1,400 places that
load an address in the headers' area none steps on to a neighbour.  So a header whose address stands nowhere in the file is never drawn.  areas() looks for those
again at every build, and leaves out a picture whose points another one shares.

  python3 mods/room.py        lists what is free"""
import struct, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'rxvm'))
from pictures import BASE, find
# first address, end, what for
SHAPES = (0xFFCE4053, 0xFFCE60D3), (0xFFCA753B, 0xFFCA8BDE)                    # the glyphs' outlines (mods/shapes.py)
CODE = 0xFFCB393E, 0xFFCB54E7                                                 # what draws them; the panel's text table; large names, when the glyph is a menu
SCREEN = tuple((a, a + 4161) for a in (0xFFC6F5EB, 0xFFC86760, 0xFFCA9C1F, 0xFFCAED64, 0xFFCB9435))      # the main screen's lettering, words and lower digits (mods/mainscreen.py)
SCREEN_CODE = 0xFFE5CF98, 0xFFE5EEBE                      # and its code
HELP_CODE = 0xFFCD3347, 0xFFCD3F0F                       # the setup menu's three lines and explanations (mods/helptext.py), and their letters and words
HELP = (0xFFCCBFFC, 0xFFCCCBD8), (0xFFC84C49, 0xFFC8571F), (0xFFDFA8F0, 0xFFDFB214), (0xFFCB60E1, 0xFFCB6C00), (0xFFC43228, 0xFFC43BF4), (0xFFDF84CF, 0xFFDF8CDB), (0xFFCFEE16, 0xFFCFF4A3),\
    (0xFFC411A6, 0xFFC41711), (0xFFC4415F, 0xFFC446CA), (0xFFC55DFC, 0xFFC56367), (0xFFC74DA4, 0xFFC7530F), (0xFFC7F997, 0xFFC7FF02), (0xFFC95AE5, 0xFFC96050)
STYLE = (0xFFC8EE89, 0xFFC8F3F4), (0xFFC91F4C, 0xFFC924B7), (0xFFCA0646, 0xFFCA0BB1), (0xFFCBA90B, 0xFFCBADA0)      # the looks of the screen (mods/style.py)
VISUAL = 0xFFC99BE9, 0xFFC9A154                           # a table for the pictures of the sound (mods/visual.py)
PAGE_CODE = 0xFFECE274, 0xFFECE97C                       # and of the pages behind its items (mods/c/page_panel.c)
ACTIVITY = 0xFFCA5836, 0xFFCA5DA1                         # the activity view (mods/activity.py)
SMALL = (0xFFDC15F3, 0xFFDC2207), (0xFFDC3573, 0xFFDC3B1F)     # until 2026-12-26 in the gap: the bar's segments (mods/meter.py), the frequency's colours and what puts them on (mods/freqmenu.py)
TAKEN = {'looks of the screen': STYLE, 'activity view': (ACTIVITY,), 'pictures of the sound': (VISUAL,), 'bar and frequency colours': SMALL, 'menu words': HELP + (HELP_CODE, PAGE_CODE), 'main screen': SCREEN + (SCREEN_CODE,), 'glyph outlines': SHAPES, 'glyph code': (CODE,), 'sharp text': ((0xFFDCB2A4, 0xFFDCF474), (0xFFE57960, 0xFFE59886)), 'sound pictures and leveler': ((0xFFE83200, 0xFFE858E0),),
         'keys (mods/tags.py) and accent paint over these': ((0xFFDB052D, 0xFFDB4181), (0xFFEDBE84, 0xFFEDCA34), (0xFFEDF8F4, 0xFFEE04A4)),
         'left out: the code holds numbers that would be addresses in there': ((0xFFC40165, 0xFFC406D0), (0xFFDAF7C5, 0xFFDB052D))}
# Not in areas(), because Yaesu's program does name them: the frames of rows, 0xFFE3ADC2-0xFFE574C2 (116,480 bytes).  mods/skin.py draws those itself and so may use their place; only with it.
KEPT = {}


def areas(rom):
    """[[first address, end]], longest first"""
    if (key := hash(rom)) in KEPT: return KEPT[key]
    size = lambda p: p.w * p.h * (1 if p.format else 2); all_ = find(rom); b = np.frombuffer(rom, 'u1').astype('u4'); v = b[:-3] | b[1:-2] << 8 | b[2:-1] << 16 | b[3:] << 24
    named = set(v[(v >= all_[0].addr) & (v <= all_[-1].addr)].tolist()); used = np.zeros(len(rom), bool); out = []
    for p in all_:
        if p.addr in named: used[p.data - BASE:p.data - BASE + size(p)] = True
    for p in sorted((p for p in all_ if p.addr not in named), key=lambda p: p.data):
        a, e = p.data, p.data + size(p)
        if used[a - BASE:e - BASE].any(): continue
        if out and a <= out[-1][1] + 3: out[-1][1] = max(e, out[-1][1])
        else: out.append([a, e])
    KEPT[key] = sorted(out, key=lambda r: r[0] - r[1]); return KEPT[key]


def check(rom, at, n):
    """rom: Yaesu's.  n bytes at `at` are in one of the areas"""
    assert any(a <= at and at + n <= e for a, e in areas(rom)), f'{at:08X}: {n} bytes do not fit an unused picture'


if __name__ == '__main__':
    rom = (Path(__file__).resolve().parents[1] / 'firmware/sub.bin').read_bytes(); free = 0
    for a, e in areas(rom):
        who = [k for k, r in TAKEN.items() for x, y in r if x < e and a < y]; free += 0 if who else e - a
        if e - a >= 1000 or who: print(f'{a:08X}-{e:08X} {e - a:6d}', *who)
    print('free', free, 'bytes')
