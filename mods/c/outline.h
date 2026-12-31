/* Fills a shape kept as an outline (mods/outline.py says how, and does the same sums), at any size.  Whole numbers: places in 1/64 points.  For each row every edge adds the area to its
   right, signed by its direction; summed along the row that is how much of each point is covered.  Needs 8 KB of RAM for the time of a call, which Yaesu neither uses nor clears. */
#ifndef OUTLINE_RAM
#define OUTLINE_RAM 0x7E000
#endif
#define OUTLINE_EDGES 800
struct outline_work { struct { short x0, y0, x1, y1; } e[OUTLINE_EDGES]; int sum[322]; };

static const unsigned char *outline_step(const unsigned char *s, int *v)
{
    int d = (signed char)*s++;
    if (d == -128) { d = (short)(s[0] | s[1] << 8); s += 2; }
    *v += d;
    return s;
}

/* sx, sy: 65536 = one point for a step of the shape's numbers; dx, dy: moved by, 1/64 points; w (up to 320), h: the box.  row() gets each row from the top: 0-64 for each of w points */
/* outer: without the holes, which run the other way round (mods/outline.py, trace) */
static __attribute__((optimize("O2"))) void outline_of(int outer, const unsigned char *s, int sx, int sy, int dx, int dy, int w, int h, void (*row)(void *own, int y, const unsigned char *cover), void *own)
{
    struct outline_work *o = (struct outline_work *)OUTLINE_RAM; int n = 0;
#define OUTLINE_X(v) ((((v) * sx + 512) >> 10) + dx)
#define OUTLINE_Y(v) ((((v) * sy + 512) >> 10) + dy)
    for (int parts = *s++; parts--; ) {
        int pieces = *s++, x, y, ax, ay, x0, y0, first = n, area = 0; const unsigned char *bits = s;
        s += (pieces + 7) >> 3; x = (short)(s[0] | s[1] << 8); y = (short)(s[2] | s[3] << 8); s += 4;
        x0 = ax = OUTLINE_X(x); y0 = ay = OUTLINE_Y(y);
        for (int i = 0; i < pieces; i++) {
            int curve = bits[i >> 3] >> (i & 7) & 1, cx = 0, cy = 0, bx = x0, by = y0, m = 1, px = ax, py = ay;
            if (curve) { s = outline_step(s, &x); s = outline_step(s, &y); cx = OUTLINE_X(x); cy = OUTLINE_Y(y); }
            if (i < pieces - 1) { s = outline_step(s, &x); s = outline_step(s, &y); bx = OUTLINE_X(x); by = OUTLINE_Y(y); }
            if (curve) {                                 /* straight edges, less than 1/16 point off */
                int a = ax - 2 * cx + bx, b = ay - 2 * cy + by;
                if (a < 0) a = -a;
                if (b < 0) b = -b;
                if (b > a) a = b;
                while (16 * m * m < a) m++;
            }
            for (int t = 1; t <= m; t++) {
                int qx = bx, qy = by;
                if (t < m) { int a = (m - t) * (m - t), b = 2 * t * (m - t), c = t * t, d = m * m; qx = (a * ax + b * cx + c * bx) / d; qy = (a * ay + b * cy + c * by) / d; }
                if (py != qy && n < OUTLINE_EDGES) { o->e[n].x0 = px; o->e[n].y0 = py; o->e[n].x1 = qx; o->e[n].y1 = qy; n++; }
                px = qx; py = qy;
            }
            area += ((ax - x0) >> 2) * ((by - y0) >> 2) - ((bx - x0) >> 2) * ((ay - y0) >> 2); ax = bx; ay = by;
        }
        if (outer && area < 0) n = first;
    }
    for (int y = 0; y < h; y++) {
        int top = 64 * y, *sum = o->sum; unsigned char *cover = (unsigned char *)sum;
        for (int i = 0; i < w + 2; i++) sum[i] = 0;
        for (int j = 0; j < n; j++) {
            int x0 = o->e[j].x0, y0 = o->e[j].y0, x1 = o->e[j].x1, y1 = o->e[j].y1, k = 16;
            if (y0 > y1) { int t = x0; x0 = x1; x1 = t; t = y0; y0 = y1; y1 = t; k = -16; }
            if (y1 <= top || y0 >= top + 64) continue;
            int a = y0 > top ? y0 : top, b = y1 < top + 64 ? y1 : top + 64;
            int xa = x0 + (x1 - x0) * (a - y0) / (y1 - y0), xb = x0 + (x1 - x0) * (b - y0) / (y1 - y0), d = (b - a) * k;
            if (xa > xb) { int t = xa; xa = xb; xb = t; }
            if (xa < 0) xa = 0;
            if (xb < 0) xb = 0;
            if (xa > 64 * w) xa = 64 * w;
            if (xb > 64 * w) xb = 64 * w;
            for (int i = xa >> 6, first = xa, was = 0, wide = xb - xa;; i++) {
                int e = 64 * i + 64, now = d, f, g;
                if (e < xb) now = (e - first) * d / wide; else e = xb;
                f = xa + e - 128 * i; g = now - was; sum[i] += g * (128 - f); sum[i + 1] += g * f; was = now; xa = e;
                if (e >= xb) break;
            }
        }
        for (int i = 0, all = 0; i < w; i++) { int v; all += sum[i]; v = ((all < 0 ? -all : all) + 1024) >> 11; cover[i] = v > 64 ? 64 : v; }      /* cover lies on sum, always behind */
        row(own, y, cover);
    }
}
#define outline(...) outline_of(0, __VA_ARGS__)
