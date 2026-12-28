"""Shapes as outlines: closed lines of straight pieces and quadratic curves; mods/c/outline.h fills them on the radio at any size, with smooth edges.  One set serves every
size, so nothing is stored as points.  The edges are truer than those of pictures: what a point gets is the area the shape covers, not a count of samples.

The glyphs' numbers are fitted to the drawings (mods/glyph_art.py, at 64 samples a unit) once and kept in mods/glyph_outlines.py: at most 1.5 samples off, 0.14 points at the size
of the start-up screen.  Letters of a TrueType font are such curves already: encode() takes them as they are.

  python3 mods/outline.py        fits them again (about a minute, all processors)

A shape in bytes: how many parts; for each part how many pieces n, n bits (lowest first, 1 = curve), where it starts (x, y, two bytes each), then for each piece the steps to its control
(curves only) and to its end, x and y a signed byte each, or 128 and two bytes.  The last piece ends where the part started: not stored."""
import math, struct, sys
from pathlib import Path
import numpy as np
UNIT = 32                                                # steps of a glyph's numbers in one row of its 19


def trace(m):
    """The closed borders of a yes/no picture, as points on the middles of the cells' edges; the inside on the right hand side, holes the other way round."""
    m = np.pad(m.astype(bool), 1); H, W = m.shape; nxt = {}
    # directed cracks between corners (x, y); inside on the right when y points down
    for y, x in np.argwhere(m[:-1] != m[1:]):            # edge between row y and y + 1, from corner x to x + 1
        a, b = (x, y + 1), (x + 1, y + 1)
        if m[y + 1, x]: nxt.setdefault(a, []).append(b)
        else: nxt.setdefault(b, []).append(a)
    for y, x in np.argwhere(m[:, :-1] != m[:, 1:]):
        a, b = (x + 1, y), (x + 1, y + 1)
        if m[y, x + 1]: nxt.setdefault(b, []).append(a)
        else: nxt.setdefault(a, []).append(b)
    out = []
    while nxt:
        s = p = next(iter(nxt)); d = None; c = []
        while True:
            q = nxt[p]
            if len(q) > 1 and d is not None: q.sort(key=lambda b: -(d[0] * (b[1] - p[1]) - d[1] * (b[0] - p[0])))      # where two parts touch at a corner: keep them apart
            b = q.pop(0)
            if not nxt[p]: del nxt[p]
            d = b[0] - p[0], b[1] - p[1]; c.append(((p[0] + b[0]) / 2 - 1, (p[1] + b[1]) / 2 - 1)); p = b
            if p == s: break
        out.append(np.array(c))
    return out


def fit(c, tol, grid, line_cost=10, quad_cost=18, step=4, reach=110):
    """The cheapest closed chain of lines and quadratic curves that stays within tol of the points c; ends and controls on multiples of grid.  -> [(control or None, end)], in grid units"""
    n = len(c)
    # where to start: the sharpest corner
    k = 12; v = c - np.roll(c, k, 0); w = np.roll(c, -k, 0) - c; turn = np.abs(v[:, 0] * w[:, 1] - v[:, 1] * w[:, 0]); s = int(turn.argmax()); c = np.roll(c, -s, 0); turn = np.roll(turn, -s)
    # places where pieces may end: every step, and the local corners
    mid = sorted(set(range(0, n, step)) | {i for i in range(2, n - 2) if turn[i] > 40 and turn[i] == turn[max(0, i - 6):i + 7].max()} | {n}); P = np.vstack([c, c[:1]]); ends = np.rint(P / grid) * grid
    best, how = {0: 0}, {}
    for a, i in enumerate(mid[:-1]):
        if i not in best: continue
        miss = 0
        for j in mid[a + 1:a + 1 + reach * 4]:
            q = P[i:j + 1]; A, B = ends[i], ends[j]; d = B - A; l = np.hypot(*d); got = None
            if l:
                far = np.abs((q[:, 0] - A[0]) * d[1] - (q[:, 1] - A[1]) * d[0]) / l; t = ((q - A) @ d) / l
                if far.max() <= tol and t.min() > -tol - grid and t.max() < l + tol + grid: got = (line_cost, None)
            if got is None and l and j - i > 6:
                u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); u /= u[-1]
                for _ in range(4):                       # control by least squares, then the parameters once more
                    b1 = 2 * u * (1 - u); r = q - np.outer((1 - u) ** 2, A) - np.outer(u * u, B); C = (b1 @ r) / (b1 @ b1); C = np.rint(C / grid) * grid
                    tt = np.linspace(0, 1, 65); z = np.outer((1 - tt) ** 2, A) + np.outer(2 * tt * (1 - tt), C) + np.outer(tt * tt, B)
                    D = np.hypot(q[:, None, 0] - z[None, :, 0], q[:, None, 1] - z[None, :, 1]) if len(q) < 400 else None
                    if D is None: qq = q[::3]; D = np.hypot(qq[:, None, 0] - z[None, :, 0], qq[:, None, 1] - z[None, :, 1]); near = np.interp(np.arange(len(q)), np.arange(0, len(q), 3), tt[D.argmin(1)])
                    else: near = tt[D.argmin(1)]
                    e = D.min(1).max(); e2 = D.min(0).max()
                    if e <= tol and e2 <= tol * 1.5 + 1: got = (quad_cost, C); break
                    u = near
            if got:
                miss = 0
                if j not in best or best[i] + got[0] < best[j]: best[j] = best[i] + got[0]; how[j] = (i, got[1])
            else:
                miss += 1
                if miss > 10: break
    out, j = [], n
    while j: i, C = how[j]; out.append((None if C is None else tuple(int(v) for v in np.rint(C / grid)), tuple(int(v) for v in np.rint(ends[j] / grid)))); j = i
    return out[::-1]


def encode(parts):
    """parts: [[(control or None, end)]] in whole numbers, each closed"""
    out = bytearray([len(parts)]); d = lambda v: bytes([v & 255]) if -128 < v < 128 else b'\x80' + struct.pack('<h', v)
    for p in parts:
        n = len(p); assert 0 < n < 256; at = p[-1][1]; out.append(n); flags = sum((c is not None) << i for i, (c, _) in enumerate(p)); out += flags.to_bytes(n + 7 >> 3, 'little') + struct.pack('<hh', *at)
        for i, (c, e) in enumerate(p):
            for q in (c, e if i < n - 1 else None):
                if q is not None: out += d(q[0] - at[0]) + d(q[1] - at[1]); at = q
    return bytes(out)


def edges(s, sx, sy, dx=0, dy=0):
    """As outline() in mods/c/outline.h takes them apart: straight edges in 1/64 points"""
    o, out = 1, []

    def step(v):
        nonlocal o
        if s[o] == 128: v += struct.unpack_from('<h', s, o + 1)[0]; o += 3
        else: v += (s[o] ^ 128) - 128; o += 1
        return v
    X, Y = lambda v: (v * sx + 512 >> 10) + dx, lambda v: (v * sy + 512 >> 10) + dy
    for _ in range(s[0]):
        n = s[o]; bits = s[o + 1:]; o += 1 + (n + 7 >> 3); x, y = struct.unpack_from('<hh', s, o); o += 4; x0, y0 = ax, ay = X(x), Y(y)
        for i in range(n):
            curve = bits[i >> 3] >> (i & 7) & 1
            if curve: x = step(x); y = step(y); cx, cy = X(x), Y(y)
            if i < n - 1: x = step(x); y = step(y); bx, by = X(x), Y(y)
            else: bx, by = x0, y0
            m = 1
            if curve:
                far = max(abs(ax - 2 * cx + bx), abs(ay - 2 * cy + by))
                while 16 * m * m < far: m += 1
            px, py = ax, ay
            for t in range(1, m + 1):
                if t < m: a, b, c = (m - t) ** 2, 2 * t * (m - t), t * t; qx, qy = int((a * ax + b * cx + c * bx) / (m * m)), int((a * ay + b * cy + c * by) / (m * m))
                else: qx, qy = bx, by
                if py != qy: out.append((px, py, qx, qy))
                px, py = qx, qy
            ax, ay = bx, by
    return out


def fill(s, sx, sy, w, h, dx=0, dy=0):
    """What the radio makes of it, number for number: how much of each point is covered, 0-64.  sx, sy: 65536 = one point a step"""
    E = edges(s, sx, sy, dx, dy); assert len(E) <= 800, len(E); out = np.zeros((h, w), int)
    for y in range(h):
        top = 64 * y; sum_ = [0] * (w + 2)
        for x0, y0, x1, y1 in E:
            k = 16
            if y0 > y1: x0, y0, x1, y1, k = x1, y1, x0, y0, -16
            if y1 <= top or y0 >= top + 64: continue
            a, b = max(y0, top), min(y1, top + 64); xa, xb = x0 + int((x1 - x0) * (a - y0) / (y1 - y0)), x0 + int((x1 - x0) * (b - y0) / (y1 - y0)); d = (b - a) * k
            if xa > xb: xa, xb = xb, xa
            xa, xb = min(max(xa, 0), 64 * w), min(max(xb, 0), 64 * w); i, first, was = xa >> 6, xa, 0; wide = xb - xa
            while True:
                e = 64 * i + 64; e = min(e, xb); now = int((e - first) * d / wide) if e < xb else d; f = xa + e - 128 * i; g = now - was
                sum_[i] += g * (128 - f); sum_[i + 1] += g * f; was, xa = now, e; i += 1
                if e >= xb: break
        out[y] = [min(64, abs(v) + 1024 >> 11) for v in np.cumsum(sum_[:w]).tolist()]
    return out


def glyphs():
    from glyph_outlines import SHAPES
    return {n: (w, bytes.fromhex(s)) for n, (w, s) in SHAPES.items()}


def drawings(z=64):
    """mods/glyph_art.py's drawings with z samples a unit in place of 16"""
    p = Path(__file__).with_name('glyph_art.py'); s = p.read_text()
    for a, b, n in (('H, S = 19, 16', f'H, S = 19, {z}', 1), ('/16.', f'/{z}.', 2), ('x*16,y*16,o[i-1][0]*16,o[i-1][1]*16', f'x*{z},y*{z},o[i-1][0]*{z},o[i-1][1]*{z}', 1), ('int(r*32)', f'int(r*{2 * z})', 1)): assert s.count(a) == n, a; s = s.replace(a, b)
    g = {'__file__': str(p), '__name__': 'drawings'}; exec(s, g); return dict(g['GLYPHS'])


def fitted(name):
    m = np.asarray(drawings()[name]()) > 127; return name, (m.shape[1] // 64, encode([fit(c, 1.5, 64 / UNIT) for c in trace(m) if len(c) > 24]).hex())


if __name__ == '__main__':
    from multiprocessing import Pool
    with Pool() as p: r = p.map(fitted, drawings(), 1)
    Path(__file__).with_name('glyph_outlines.py').write_text('"""The 44 glyphs as outlines, made by mods/outline.py from mods/glyph_art.py: width in units (19 high), shape."""\nSHAPES = {\n' + ''.join(f'    {n!r}: ({w}, {s!r}),\n' for n, (w, s) in r) + '}\n')
    print(sum(len(s) // 2 for _, (_, s) in r), 'bytes')
