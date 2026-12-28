"""The tone icons, as drawn for the FTX-1 (the FTX-1 project, tools/dev/make_icons.py and make_lock_icon.py, copied 2026-12-25)."""
import math
import numpy as np
from PIL import Image, ImageDraw
K, H = 16, 16


S = 18 / 16                                                # the 510D's letters are taller than the FTX-1's


class A:
    def __init__(s, w): s.w = w; s.im = Image.new('L', (w * K, H * K)); s.d = ImageDraw.Draw(s.im)
    def line(s, t, *p):
        q = [(x * K, y * K) for x, y in p]; s.d.line(q, fill=255, width=round(t * K), joint='curve')
        for x, y in (q[0], q[-1]): r = t * K / 2; s.d.ellipse((x - r, y - r, x + r, y + r), fill=255)
        return s
    def rect(s, x, y, X, Y, k=0): s.d.rounded_rectangle((x * K, y * K, X * K - 1, Y * K - 1), k * K, fill=255); return s
    def disc(s, cx, cy, r): s.d.ellipse(((cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K), fill=255); return s
    def arc(s, cx, cy, r, a, b, t): s.d.arc(((cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K), a, b, fill=255, width=round(t * K)); return s
    def poly(s, *p): s.d.polygon([(x * K, y * K) for x, y in p], fill=255); return s
    def out(s):
        if S == 1: return s.small(s.im)
        w, h = round(s.w * S), round(H * S); return s.small(s.im.resize((w * K, h * K), Image.LANCZOS), w, h)
    def small(s, im, w=0, h=0): w, h = w or s.w, h or H; return np.round(np.asarray(im, float).reshape(h, K, w, K).mean((1, 3)) / 17).astype(int)


def proc():                                               # a microphone, more of it
    return A(20).rect(2, 1, 7, 9, 2.5).arc(4.5, 6.5, 4.4, 0, 180, 1.5).rect(3.8, 10.5, 5.2, 13.5).rect(1.5, 13, 7.5, 14.5) \
        .rect(11.5, 6.9, 19.5, 9.1).rect(14.4, 4, 16.6, 12).out()
def keyer(): return A(25).rect(0, 6, 8, 10, 1).disc(12.5, 8, 2.1).rect(17, 6, 25, 10, 1).out()          # dash dot dash
def moni(): return A(17).arc(8.5, 8.5, 7, 180, 360, 1.7).rect(0.7, 8, 5, 14.5, 1.2).rect(12, 8, 16.3, 14.5, 1.2).out()      # headphones
def bkin():                                               # out and in
    return A(17).poly((4.5, 1), (9, 6), (0, 6)).rect(3.5, 5.5, 5.5, 14.5).poly((12.5, 15), (8, 10), (17, 10)).rect(11.5, 1.5, 13.5, 10.5).out()
def nb():                                                 # a crack of static, crossed off
    return A(20).poly((7.2, .8), (.6, 9), (4.6, 9), (3, 15.2), (10.4, 6.2), (6, 6.2)).line(1.8, (12.5, 5), (19, 11.5)).line(1.8, (19, 5), (12.5, 11.5)).out()
def dnr():                                                # rough on the left, smooth on the right
    return A(27).line(1.5, (0.8, 8), (2.2, 3), (4, 13), (5.8, 2), (7.6, 14), (9.4, 3.5), (11, 12), (12.4, 8)) \
        .line(1.8, *[(12.4 + t / 20 * 13.6, 8 - 4.6 * math.sin(t / 20 * 2 * math.pi)) for t in range(21)]).out()
# the tone modes (2026-12-24; the APRS modem keeps Yaesu's words A12 and A96)
def fork(a): return a.line(1.5, (1, 1.5), (1, 7)).line(1.5, (7, 1.5), (7, 7)).arc(4, 6.8, 3.75, 0, 180, 1.5).rect(3.2, 10, 4.8, 15, .5)      # a tuning fork: a tone
def lock(a, x): return a.rect(x, 7.5, x + 9, 15, 1.2).arc(x + 4.5, 5, 3.2, 180, 360, 1.5).rect(x + 1.3, 5, x + 2.8, 8).rect(x + 6.2, 5, x + 7.7, 8)
def enc(): return fork(A(18)).poly((14, 2), (17.5, 7), (10.5, 7)).rect(13.1, 6.5, 14.9, 14).out()        # the tone goes out
def tsq(): return lock(fork(A(20)), 10.5).out()                                                          # the tone opens it
def dcs(): return lock(A(27).line(1.6, (.8, 12.5), (.8, 3.5), (4, 3.5), (4, 12.5), (7, 12.5), (7, 3.5), (12, 3.5), (12, 12.5), (14.5, 12.5)), 17.5).out()     # the code opens it
def pr(): return A(20).rect(0, 5.5, 4, 10.5, .6).poly((2.5, 8), (8.5, 1.8), (8.5, 14.2)).line(1.7, (12.5, 5), (19, 11.5)).line(1.7, (19, 5), (12.5, 11.5)).out()      # muted while the idle tone is there
def rtn(): return fork(A(24)).rect(10.5, 7.5, 19.5, 15, 1.2).arc(20.2, 5.2, 2.9, 180, 360, 1.5).rect(16.55, 5, 18.05, 8).out()       # open when the tone stops
def beacon(auto):                                         # APRS beacon: AUTO two waves, SMART one (Yaesu's ring with and without a dot)
    a = A(19 if auto else 13); c = 9.5 if auto else 6.5; a.disc(c, 6, 2).rect(c - .8, 7, c + .8, 15)
    for r in (5, 8.2) if auto else (5,): a.arc(c, 6, r, 140, 220, 1.5).arc(c, 6, r, -40, 40, 1.5)
    return a.out()
def pm(): return A(8).rect(0, 4, 8, 6).rect(3, 1, 5, 9).rect(0, 11, 8, 13).out()


ICONS = [('IC_PROC', proc()), ('IC_KEYER', keyer()), ('IC_MONI', moni()), ('IC_BKIN', bkin()), ('IC_NB', nb()), ('IC_DNR', dnr()),
         ('IC_AUTO', beacon(True)), ('IC_SMART', beacon(False)), ('IC_PM', pm()),
         ('IC_ENC', enc()), ('IC_TSQ', tsq()), ('IC_DCS', dcs()), ('IC_PR', pr()), ('IC_RTN', rtn())]      # the last five in the tag byte's order


LOCK = np.array([[0,0,0,0,1,10,14,14,10,1,0,0,0,0], [0,0,0,1,12,15,15,15,15,12,1,0,0,0], [0,0,0,9,15,12,4,4,12,15,9,0,0,0], [0,0,1,14,15,3,0,0,3,15,14,1,0,0], [0,0,4,15,12,0,0,0,0,12,15,4,0,0], [0,0,6,15,12,0,0,0,0,12,15,6,0,0], [0,0,5,15,13,0,0,0,0,13,15,5,0,0], [0,0,6,15,13,1,1,1,1,13,15,6,0,0], [4,13,14,15,15,14,14,14,14,15,15,14,13,4], [14,15,15,15,15,15,15,15,15,15,15,15,15,14], [15,15,15,15,15,14,7,7,14,15,15,15,15,15], [15,15,15,15,15,6,0,0,6,15,15,15,15,15], [15,15,15,15,15,4,0,0,4,15,15,15,15,15], [15,15,15,15,15,13,1,1,13,15,15,15,15,15], [15,15,15,15,15,15,1,1,15,15,15,15,15,15], [15,15,15,15,15,15,5,5,15,15,15,15,15,15], [14,15,15,15,15,15,15,15,15,15,15,15,15,14], [5,13,15,15,15,15,15,15,15,15,15,15,13,5]])      # 14 x 18, coverage 0-15
