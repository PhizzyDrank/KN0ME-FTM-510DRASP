"""The radio's small letters at the screen's full resolution: 14 x 28 pixels, the box of Yaesu's 7 x 14 ones drawn double.  Our own drawing.

Capitals and digits fill x 0-12, y 2-24, small letters start at y 8, tails end at 27, as Yaesu's do; so every layout stays.  Stems are three pixels wide and stand on whole pixels: sharp.
Curves and slopes have grey edges.  0 has a dot and 1 a foot, so that callsigns cannot be misread.

Yaesu's arrows and other signs too: signs(), and wide() for those with a box of 28 x 28.

  python3 mods/font_art.py OUT.png      all of them, four times their size"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
W, H, Z = 14, 28, 16
S = 3


class Pen:
    def __init__(s, w=W): s.w = w; s.im = Image.new('L', (w * Z, H * Z), 0); s.d = ImageDraw.Draw(s.im)

    def box(s, x0, y0, x1, y1, v=255): s.d.rectangle((round(x0 * Z), round(y0 * Z), round(x1 * Z) - 1, round(y1 * Z) - 1), fill=v); return s

    def cut(s, x0, y0, x1, y1): return s.box(x0, y0, x1, y1, 0)

    def round(s, x0, y0, x1, y1, r, v=255):
        s.d.rounded_rectangle((round(x0 * Z), round(y0 * Z), round(x1 * Z) - 1, round(y1 * Z) - 1), round(r * Z), fill=v); return s

    def ring(s, x0, y0, x1, y1, r=4.5, w=S, h=S): return s.round(x0, y0, x1, y1, r).round(x0 + w, y0 + h, x1 - w, y1 - h, max(r - w, .9), 0)

    def poly(s, *p, v=255): s.d.polygon([(x * Z, y * Z) for x, y in p], fill=v); return s

    def slope(s, x0, y0, x1, y1, w=S, v=255):
        """from (x0, y0) to (x1, y1), both ends cut level; w: how wide the ends are"""
        return s.poly((x0, y0), (x0 + w, y0), (x1 + w, y1), (x1, y1), v=v)

    def dot(s, x, y, w=3.4): return s.round(x - w / 2, y - w / 2, x + w / 2, y + w / 2, .8)

    def add(s, o, x0=0, y0=0, x1=W, y1=H):
        """the part of another drawing inside the box"""
        b = [round(v * Z) for v in (x0, y0, x1, y1)]; part = o.im.crop(b); s.im.paste(255, tuple(b), part); return s

    def cover(s): return np.asarray(s.im.resize((s.w, H), Image.BOX), float) / 255


P = Pen
bowl = lambda: P().ring(0, 8, 11, 24)                    # small letters' round body
O = lambda: P().ring(0, 2, 12, 24)


def arch(x0, x1, y0, y1, w=S):                           # n's roof and its legs
    return P().ring(x0, y0, x1, y1 + 8, 4.2, w).cut(0, y1, W, H)


def letters():
    G = {}
    G['A'] = P().poly((4, 2), (8, 2), (12, 24), (0, 24)).poly((3.1, 24), (5.98, 5), (6.02, 5), (8.9, 24), v=0).poly((2.6, 15.5), (9.4, 15.5), (9.9, 18.3), (2.1, 18.3))
    G['B'] = P().ring(-4, 2, 11.5, 14.3, 4).ring(-4, 11.3, 12, 24, 4).box(0, 2, 3, 24)
    G['C'] = O().cut(8, 9.5, 14, 16.5); G['D'] = P().ring(-5, 2, 12, 24, 5).box(0, 2, 3, 24)
    G['E'] = P().box(0, 2, 3, 24).box(0, 2, 11.5, 5).box(0, 11, 10, 14).box(0, 21, 11.5, 24)
    G['F'] = P().box(0, 2, 3, 24).box(0, 2, 11.5, 5).box(0, 11.5, 10, 14.5)
    G['G'] = O().cut(8, 9, 14, 13).box(6.5, 13, 12, 16).box(9, 13, 12, 20)
    G['H'] = P().box(0, 2, 3, 24).box(9, 2, 12, 24).box(0, 11.5, 12, 14.5)
    G['I'] = P().box(4.5, 2, 7.5, 24).box(2, 2, 10, 4.7).box(2, 21.3, 10, 24)
    G['J'] = P().add(O(), 0, 16, 14, 28).box(9, 2, 12, 18).cut(0, 0, 8, 16)
    G['K'] = P().slope(8.6, 2, 2.2, 14, 3.6).poly((4.2, 11.5), (6.9, 8.6), (12.4, 24), (8.8, 24)).box(0, 2, 3, 24)
    G['L'] = P().box(0, 2, 3, 24).box(0, 21, 11.5, 24)
    G['M'] = P().poly((0, 2), (3.4, 2), (6, 10.5), (8.6, 2), (12, 2), (7.3, 17), (4.7, 17)).box(0, 2, 2.7, 24).box(9.3, 2, 12, 24)
    G['N'] = P().poly((0, 2), (3.4, 2), (12, 24), (8.6, 24)).box(0, 2, 2.8, 24).box(9.2, 2, 12, 24)
    G['O'] = O(); G['P'] = P().ring(-4, 2, 12, 15, 4.5).box(0, 2, 3, 24); G['Q'] = O().slope(5.5, 17, 9.5, 25.5, 3.4)
    G['R'] = P().ring(-4, 2, 12, 14.5, 4.5).slope(5, 13.5, 8.8, 24, 3.4).box(0, 2, 3, 24)
    top, low = P().ring(0, 2, 12, 14.5).cut(7, 8.2, 14, 11.5), P().ring(0, 11.5, 12, 24).cut(-1, 14.5, 5, 17.8)
    G['S'] = P().add(top, 0, 0, 14, 13).add(low, 0, 13, 14, 28)
    G['T'] = P().box(0, 2, 12, 5).box(4.5, 2, 7.5, 24); G['U'] = P().add(O(), 0, 12, 14, 28).box(0, 2, 3, 14).box(9, 2, 12, 14)
    G['V'] = P().poly((0, 2), (3.2, 2), (6, 18.5), (8.8, 2), (12, 2), (7.7, 24), (4.3, 24))
    G['W'] = P().poly((0, 2), (2.6, 2), (3.7, 15.5), (5, 7), (7, 7), (8.3, 15.5), (9.4, 2), (12, 2), (10.1, 24), (7.5, 24), (6, 14), (4.5, 24), (1.9, 24))
    G['X'] = P().slope(0, 2, 8.6, 24, 3.4).slope(8.6, 2, 0, 24, 3.4); G['Y'] = P().poly((0, 2), (3.3, 2), (6, 10.6), (8.7, 2), (12, 2), (7.5, 14.5), (7.5, 24), (4.5, 24), (4.5, 14.5))
    G['Z'] = P().box(0.3, 2, 11.7, 5).box(0.3, 21, 11.7, 24).slope(8.2, 4.5, .3, 21.5, 3.5)
    G['0'] = O().round(4.7, 10.7, 7.3, 15.3, .9)
    G['1'] = P().box(4.5, 2, 7.5, 24).poly((4.5, 2), (5.5, 2), (5.5, 6.5), (1.3, 8.8), (1.3, 5.6)).box(1.5, 21.3, 10.5, 24)
    G['2'] = P().add(O().cut(-1, 8.5, 6, 20), 0, 0, 14, 10).poly((9, 9.5), (12, 9.5), (11.6, 12), (3.9, 21.5), (0, 21.5), (0, 21), (8.6, 11.4)).box(0, 21, 12, 24)
    G['3'] = P().add(P().ring(0, 2, 11.7, 14.4).cut(-1, 8, 5, 11.6), 0, 0, 14, 13).add(P().ring(0, 11.4, 12, 24).cut(-1, 14.2, 5, 18), 0, 12.9, 14, 28).cut(-1, 11, 4, 15)
    G['4'] = P().poly((6, 2), (9.2, 2), (3.1, 15.8), (0, 15.8)).box(0, 15.6, 12, 18.5).box(7, 9, 10, 24)
    G['5'] = P().add(P().ring(0, 9.6, 12, 24).cut(-1, 13, 5, 18), 0, 9, 14, 28).box(.5, 2, 11.3, 5).box(.5, 2, 3.4, 13)
    G['6'] = O().cut(8, 8.2, 14, 12).add(P().ring(0, 10.6, 12, 24), 0, 10.6, 14, 28); G['7'] = P().box(0, 2, 12, 5).poly((8.8, 4.8), (12, 4.8), (12, 5.6), (6.4, 24), (3, 24))
    G['8'] = P().ring(.4, 2, 11.6, 14.2, 4.3).add(P().ring(0, 11.4, 12, 24)); G['9'] = P().add(P(), 0, 0, 1, 1); G['9'].im = G['6'].im.crop((0, 2 * Z, 12 * Z, 24 * Z)).rotate(180)
    n = P(); n.im.paste(G['9'].im, (0, 2 * Z)); G['9'] = n
    # small letters
    G['a'] = P().add(P().ring(0, 8, 11, 24).cut(-1, 11.5, 7, 15), 0, 8, 14, 13).box(8, 12, 11, 24).add(P().ring(0, 14, 11, 24, 3.8, 3, 2.7), 0, 14, 8.5, 28)
    G['b'] = bowl().box(0, 2, 3, 24); G['c'] = bowl().cut(7.5, 13.2, 14, 18.8); G['d'] = bowl().box(8, 2, 11, 24)
    G['e'] = P().add(bowl().cut(7.5, 17.2, 14, 19.4)).box(1, 14.6, 11, 17.2)
    G['f'] = P().add(P().ring(3, 2, 14, 20, 4.2), 0, 0, 10.5, 8).box(3, 6, 6, 24).box(0, 8, 9.8, 10.7)
    G['g'] = bowl().box(8, 8, 11, 23); t = P().ring(0, 14, 11, 27, 4.2, 3, 2.6).cut(0, 0, 14, 21); G['g'] = P().add(P().ring(0, 8, 11, 21.8, 4.2, 3, 2.7)).box(8, 8, 11, 23).add(P().ring(0, 15, 11, 27, 4.2, 3, 2.6).cut(0, 0, 14, 22.6).cut(-1, 0, 1, 24.6), 0, 22.6, 14, 28)
    G['h'] = arch(0, 11, 8, 24).box(0, 2, 3, 24); G['i'] = P().box(4.5, 8, 7.5, 24).box(4.5, 2, 7.5, 5.2).box(2, 8, 5, 10.6)
    G['j'] = P().box(6, 8, 9, 23).box(3.5, 8, 7, 10.6).box(6, 2, 9, 5.2).add(P().ring(-2, 14, 9, 27, 4.2, 3, 2.7).cut(-3, 0, 1, 28), 0, 21, 14, 28)
    G['k'] = P().slope(7.6, 8, 1.6, 17, 3.7).poly((3.8, 15.4), (6.3, 13), (11.6, 24), (8, 24)).box(0, 2, 3, 24)
    G['l'] = P().box(4, 2, 7, 21).box(1.8, 2, 5, 4.6).add(P().ring(4, 12, 15, 24, 4), 0, 18, 10, 28)
    G['m'] = P().add(arch(0, 7.3, 8, 24, 2.6)).add(arch(4.7, 12, 8, 24, 2.6)).box(0, 8, 2.6, 24); G['n'] = arch(0, 11, 8, 24).box(0, 8, 3, 24)
    G['o'] = bowl(); G['p'] = P().ring(0, 8, 11, 23).box(0, 8, 3, 27); G['q'] = P().ring(0, 8, 11, 23).box(8, 8, 11, 27)
    G['r'] = P().add(P().ring(1.5, 8, 14, 30, 4.4), 0, 0, 10.6, 12.6).cut(0, 11, 14, 28).box(1.5, 8, 4.5, 24)
    G['s'] = P().add(P().ring(.3, 8, 10.8, 17.4, 3.8, 3, 2.7).cut(6, 12, 14, 14.7).cut(8, 11.7, 14, 13), 0, 0, 14, 16).add(P().ring(0, 14.7, 11, 24, 3.8, 3, 2.7).cut(-1, 17.4, 5, 19.3), 0, 16, 14, 28)
    G['t'] = P().box(3, 3.5, 6, 20).box(0, 8, 9.8, 10.7).add(P().ring(3, 10, 14, 24, 4.2), 0, 17, 10.2, 28)
    G['u'] = P().add(bowl(), 0, 15, 14, 28).box(0, 8, 3, 18).box(8, 8, 11, 24)
    G['v'] = P().poly((0, 8), (3.2, 8), (5.75, 19.5), (8.3, 8), (11.5, 8), (7.4, 24), (4.1, 24))
    G['w'] = P().poly((0, 8), (2.6, 8), (3.7, 18), (5, 11.5), (7, 11.5), (8.3, 18), (9.4, 8), (12, 8), (10, 24), (7.4, 24), (6, 16.5), (4.6, 24), (2, 24))
    G['x'] = P().slope(0, 8, 7.8, 24, 3.6).slope(7.8, 8, 0, 24, 3.6); G['y'] = P().poly((0, 8), (3.2, 8), (5.9, 18.6), (8.3, 8), (11.5, 8), (6.4, 27), (3.1, 27), (4.2, 22.8))
    G['z'] = P().box(.4, 8, 11, 10.7).box(.4, 21.3, 11, 24).slope(7.3, 10.2, .4, 21.7, 3.7)
    # signs
    G['!'] = P().poly((4.3, 2), (7.7, 2), (7.2, 17), (4.8, 17)).box(4.4, 20.6, 7.6, 24); G['"'] = P().box(2, 2, 4.8, 8).box(7, 2, 9.8, 8)
    G['#'] = P().box(2.2, 3, 4.6, 23).box(7.4, 3, 9.8, 23).box(0, 8, 12, 10.4).box(0, 15.6, 12, 18)
    G['$'] = P().add(P().ring(.3, 4.5, 11.7, 14.4, 4, 3, 2.7).cut(7, 9.5, 14, 11.7), 0, 0, 14, 13).add(P().ring(.3, 11.7, 11.7, 21.8, 4, 3, 2.7).cut(-1, 14.4, 5, 16.6), 0, 13, 14, 28).box(4.8, 2, 7.2, 24)
    G['%'] = P().ring(0, 2, 6, 11, 2.6, 2, 2).ring(6, 15, 12, 24, 2.6, 2, 2).slope(8.8, 2, .8, 24, 2.4)
    G['&'] = P().ring(1.2, 2, 9.4, 12.6, 3.8, 2.8, 2.6).cut(0, 11.2, 14, 14).poly((1.6, 9.4), (4.9, 9.4), (12.4, 24), (8.8, 24)).add(P().ring(0, 11.2, 10.2, 24, 4.2, 2.9, 2.7).cut(6.2, 10, 14, 18.6)).poly((9.4, 15), (12, 15), (11.4, 19), (8.4, 22.4), (7.2, 20.4))
    G["'"] = P().box(4.6, 2, 7.4, 8); G['('] = P().add(P().ring(3.5, 2, 18, 26, 8), 0, 0, 9, 28); G[')'] = P().add(P().ring(-6, 2, 8.5, 26, 8), 3, 0, 14, 28)
    st = P().box(4.8, 6, 7.2, 20)
    for a in (60, -60):
        dx, dy = 7 * math.sin(math.radians(a)), 7 * math.cos(math.radians(a)); nx, ny = 1.2 * math.cos(math.radians(a)), -1.2 * math.sin(math.radians(a))
        st.poly((6 + dx + nx, 13 - dy - ny * -1), (6 + dx - nx, 13 - dy - ny), (6 - dx - nx, 13 + dy - ny), (6 - dx + nx, 13 + dy + ny))
    G['*'] = st; G['+'] = P().box(4.5, 7, 7.5, 19).box(0, 11.5, 12, 14.5)
    G[','] = P().poly((4.2, 20.4), (7.8, 20.4), (7.8, 23), (5.6, 27), (3, 27), (4.4, 23.8)); G['-'] = P().box(1, 12, 11, 15); G['.'] = P().box(3, 19, 8, 24); G['/'] = P().slope(8.8, 2, 0, 24, 3.2)
    G[':'] = P().box(4, 8, 8, 12).box(4, 17, 8, 21); G[';'] = P().box(4.3, 8.4, 7.7, 11.8).poly((4.2, 17.6), (7.8, 17.6), (7.8, 20.4), (5.6, 24.6), (3, 24.6), (4.4, 21))
    G['<'] = P().poly((10.6, 4), (10.6, 7.8), (4.6, 13), (10.6, 18.2), (10.6, 22), (.9, 13.9), (.9, 12.1)); G['='] = P().box(.5, 8.2, 11.5, 11).box(.5, 15, 11.5, 17.8)
    G['>'] = P().poly((1.4, 4), (1.4, 7.8), (7.4, 13), (1.4, 18.2), (1.4, 22), (11.1, 13.9), (11.1, 12.1))
    G['?'] = P().add(O().cut(-1, 8.5, 6, 20), 0, 0, 14, 10).poly((9, 9.5), (12, 9.5), (11.4, 12), (7.5, 15.6), (7.5, 17.6), (4.5, 17.6), (4.5, 14.4), (8.6, 11)).box(4.4, 20.6, 7.6, 24)
    G['@'] = P().ring(0, 2, 12, 24, 4.5, 2.2, 2.2).cut(8.6, 16.8, 14, 19.6).ring(4, 7.6, 11, 16.8, 2.6, 2, 2).box(9.8, 6, 12, 16.8)
    G['['] = P().box(4, 2, 6.7, 26).box(4, 2, 9.5, 4).box(4, 23.5, 9.5, 26); G['\\'] = P().slope(0, 2, 8.8, 24, 3.2); G[']'] = P().box(5.3, 2, 8, 26).box(2.5, 2, 8, 4).box(2.5, 23.5, 8, 26)
    G['^'] = P().poly((4.8, 2), (7.2, 2), (11, 8.4), (7.8, 8.4), (6, 5.2), (4.2, 8.4), (1, 8.4)); G['_'] = P().box(0, 24.4, 14, 27); G['`'] = P().poly((3, 2), (6.4, 2), (8.4, 6.4), (6, 6.4))
    G['{'] = P().add(P().ring(4.4, 2, 14, 15, 3.4, 2.7, 2.5), 0, 0, 9.6, 11).add(P().ring(4.4, 12, 14, 26, 3.4, 2.7, 2.5), 0, 16.5, 9.6, 28).box(4.4, 6, 7.1, 21.5).poly((1.6, 13), (4.4, 11.2), (6, 11.2), (6, 16.4), (4.4, 16.4), (1.6, 14.6))
    n = P(); n.im = G['{'].im.transpose(Image.FLIP_LEFT_RIGHT); m = P(); m.im.paste(n.im, (-2 * Z, 0)); G['}'] = m; G['|'] = P().box(4.7, 2, 7.3, 26)
    G['~'] = P().poly((.6, 7), (.6, 5), (2.4, 2.6), (4.8, 2.6), (7.6, 4.6), (9, 4.6), (9.6, 2.8), (11.6, 2.8), (11.6, 4.6), (9.8, 7.2), (7.2, 7.2), (4.4, 5.2), (3.2, 5.2), (2.6, 7))
    return {c: p.cover() for c, p in G.items()}


def signs():
    """Yaesu's own signs, 0xF0-0xFD of his font 10, each 14 x 28.  The bar (F9) and the double line (FB) run to the edges, so that they join."""
    G = {}; right = lambda: P().box(0, 14, 11.5, 17).poly((7, 9.2), (9, 9.2), (14, 15.5), (9, 21.8), (7, 21.8), (7, 20), (10, 15.5), (7, 11))
    up = lambda: P().box(4.5, 10, 7.5, 22).poly((6, 7.5), (12, 14), (12, 17), (10.2, 17), (6, 12), (1.8, 17), (0, 17), (0, 14))
    flip = lambda p, how: (setattr(p, 'im', p.im.transpose(how)), p)[1]
    G[0xF0] = P().slope(0, 0, 9.4, 24, 3); G[0xF1] = up(); n = P(); n.im.paste(flip(up(), Image.FLIP_TOP_BOTTOM).im, (0, 2 * Z)); G[0xF2] = n; G[0xF3] = right(); G[0xF4] = flip(right(), Image.FLIP_LEFT_RIGHT)
    G[0xF5] = P().box(4.5, 4, 7.5, 18).box(0, 9.5, 12, 12.5).box(0, 20.5, 12, 23.5); G[0xF6] = P().round(0, 17, 7, 23.5, 3).box(4.3, 4, 7, 20.5).poly((7, 4), (11, 8.4), (11, 13.6), (9, 13.6), (9, 10.8), (7, 8.8))
    G[0xF7] = O().slope(6.6, 7, 2.6, 19, 2.8); G[0xF8] = P().round(4.2, 8, 7.8, 18, 1); G[0xF9] = P().box(2, 0, 6, 28)
    dots = lambda y: P().box(2, y, 4, y + 3).box(6, y, 8, y + 3).box(10, y, 12, y + 3)
    G[0xFA] = dots(24); G[0xFB] = P().box(0, 8, 14, 12).box(0, 16, 14, 20); G[0xFC] = P().ring(0, 0, 8, 8, 3.8, 2, 2); G[0xFD] = dots(12)
    return {c: p.cover() for c, p in G.items()}


def wide():
    """Signs of the Japanese set (JIS numbers) that stand in the radio's English texts too, each 28 x 28; rows 0, 1 and 27 stay empty."""
    Q = lambda: Pen(28); G = {}; turn = lambda p, how: (setattr(p, 'im', p.im.transpose(how)), p)[1]
    G[0x213D] = Q().box(0, 10, 28, 14); G[0x213E] = Q().round(6, 10, 20, 13.6, 1)
    G[0x214A] = Q().add(Q().ring(14, 2, 40, 26, 10), 0, 0, 23, 28); G[0x214B] = turn(Q().add(Q().ring(14, 2, 40, 26, 10), 0, 0, 23, 28), Image.FLIP_LEFT_RIGHT)
    G[0x215C] = Q().box(2, 11.5, 22, 14.5).box(10.5, 4, 13.5, 22); G[0x215D] = Q().box(2, 11.5, 22, 14.5)
    right = lambda: Q().box(0, 10.5, 23, 13.5).poly((17, 5), (20, 5), (27, 12), (20, 19), (17, 19), (17, 18), (22.8, 12), (17, 6))
    up = lambda: Q().box(10.5, 5, 13.5, 26).poly((12, 2), (19, 9), (19, 12), (18, 12), (12, 6.2), (6, 12), (5, 12), (5, 9))
    G[0x222A] = right(); G[0x222B] = turn(right(), Image.FLIP_LEFT_RIGHT); G[0x222C] = up(); G[0x222D] = turn(up(), Image.FLIP_TOP_BOTTOM)
    return {c: p.cover() for c, p in G.items()}


if __name__ == '__main__':
    G = letters(); assert len(G) == 94; im = np.zeros((8 * 30, 16 * 18))
    for i, c in enumerate(sorted(G)): y, x = i // 16 * 30, i % 16 * 18; im[y:y + 28, x:x + 14] = G[c]
    for i, k in enumerate(signs().values()): im[180:208, i * 18:i * 18 + 14] = k
    for i, k in enumerate(wide().values()): im[211:239, i * 29:i * 29 + 28] = k[:, :288 - i * 29]
    im = Image.fromarray((im * 255).astype('uint8')); im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(sys.argv[1])
