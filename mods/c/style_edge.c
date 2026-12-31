/* Panel (SUB): the soft edge of a letter or a glyph in the look that is chosen, mixed from what its two sides become (mods/c/style_panel.c, which asks only for points that BESIDE finds) */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned u32;
#include "style_edge.h"
extern unsigned new(unsigned);

#define FAST __attribute__((optimize("O2")))
/* from a point l outwards, n points at most: how far the brightness keeps rising, or falling (no further than to a key's rows or the page) */
static inline __attribute__((always_inline)) int rising(const u8 *l, int step, int n) { int i = 0, b = *l; while (n-- && l[i + step] > b) i += step, b = l[i]; return i; }
static inline __attribute__((always_inline)) int falling(const u8 *l, int step, int n) { int i = 0, b = *l; while (n-- && b > 7 && l[i + step] < b) i += step, b = l[i]; return i; }

FAST unsigned edge(int x, int y, unsigned c)
{
    u8 column[2 * DOWN + 1]; const u8 *l = LIT(y) + x; int k = *l, most = STEP - 1, least = 0; unsigned lo = c, hi = c;
    for (int across = 1; across >= 0; across--) {
        int before = across ? x : y, behind = across ? 319 - x : 239 - y, far = across ? ACROSS : DOWN;
        if (!before || !behind) continue;
        if (before > far) before = far;
        if (behind > far) behind = far;
        if (!across) { column[DOWN - 1] = LIT(y - 1)[x]; column[DOWN + 1] = LIT(y + 1)[x]; }
        const u8 *at = across ? l : column + DOWN; int p = at[-1], q = at[1], thin, up, down, d;
        if (p == k || q == k || !BESIDE(p, q)) continue;
        if (!across) { column[DOWN] = k; if (before > 1) column[0] = LIT(y - 2)[x]; if (behind > 1) column[2 * DOWN] = LIT(y + 2)[x]; }
        thin = p > k && q > k;                           /* then dark to neither side: from the page to the less bright of the two */
        if (thin ? p < q : p > q) up = rising(at, -1, before), down = thin ? 0 : falling(at, 1, behind); else up = rising(at, 1, behind), down = thin ? 0 : falling(at, -1, before);
        d = thin ? 0 : at[down];
        if (at[up] - d > most) { most = at[up] - d; least = d; hi = across ? ROW(y)[x + up] : ROW(y + up)[x]; lo = thin ? 0 : across ? ROW(y)[x + down] : ROW(y + down)[x]; }
    }
    if (hi == c) return new(c);
    int o = new(lo), m = new(hi), r = o >> 11, g = o >> 5 & 63, u = o & 31; k = (k - least) * 256 / most;
    return (r + ((((m >> 11) - r) * k + 128) >> 8)) << 11 | (g + ((((m >> 5 & 63) - g) * k + 128) >> 8)) << 5 | (u + ((((m & 31) - u) * k + 128) >> 8));
}

/* row y of the picture at `row`, points `from` to `to`, both even; two at a time */
FAST void fetch(const u16 *row, int y, int from, int to)
{
    const u32 *p = (const u32 *)(row + from), *e = (const u32 *)(row + to); u32 *q = (u32 *)(ROW(y) + from), was = 0; u16 *l = (u16 *)(LIT(y) + from); unsigned lit = 0;
    while (p < e) { u32 c = *p++; *q++ = c; if (c != was) was = c, lit = BRIGHT(c & 0xFFFF) | BRIGHT(c >> 16) << 8; *l++ = lit; }
}
