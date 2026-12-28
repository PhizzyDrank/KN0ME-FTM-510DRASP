/* Panel (SUB): the small letters at the screen's own resolution.  Yaesu keeps them as 7x14 and 14x14 dots and draws every dot as a 2x2 or 3x3 block.
   Stands before Yaesu's two routines for one letter (white; any colour).  Latin letters, arrows and other signs come from our own drawings at 14x28 and 28x28 (mods/font_art.py), the others
   (Japanese) from Yaesu's dots with the corners rounded.  Edges are mixed with what is on the screen.  Letters drawn at their own size, and the larger fonts, go on to Yaesu's code. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned u32; typedef unsigned long long u64;
struct small { u16 w, h; const u8 *dots; };
extern void lookup(int font, int c, struct small *);
extern const u8 alphabet[94][25][7];                    /* rows 2-26, two pixels a byte, 0-15 */
extern const struct { u16 wide[10]; u8 narrow[14][28 * 7], big[10][25 * 14]; } signs;      /* 0xF0-0xFD, all 28 rows; Japanese set, rows 2-26 */
#define SCREEN (*(u16 *volatile *)(*(u32 *)0x5C210 + 12))

__asm__(".global _white\n_white:\n movu.b 4[r0], r5\n mov.l #0xFFFF, r14\n cmp #10, r3\n bgtu 1f\n cmp #0, r5\n beq 1f\n bra 2f\n"
        "1: add #-60, r0, r0\n mov.w r1, 58[r0]\n bra.a _white_on\n"
        ".global _coloured\n_coloured:\n movu.b 4[r0], r5\n movu.w 6[r0], r14\n cmp #10, r3\n bgtu 1f\n cmp #0, r5\n beq 1f\n"
        "2: shll #8, r5\n or r5, r3\n shll #16, r14\n or r14, r4\n bra.a _sharp\n"
        "1: add #-60, r0, r0\n mov.w r1, 58[r0]\n bra.a _coloured_on\n");

static void dot(u16 *to, int v, unsigned c)
{
    if (v == 15) { *to = c; return; }
    unsigned o = *to; int r = o >> 11, g = o >> 5 & 63, b = o & 31;
    r += ((int)(c >> 11) - r) * v / 15; g += ((int)(c >> 5 & 63) - g) * v / 15; b += ((int)(c & 31) - b) * v / 15;
    *to = r << 11 | g << 5 | b;
}

/* the picture at twice its size, corners rounded (Scale2x), rows of up to 56 dots, the left one lowest */
static void twice(const u64 *from, u64 *to, int n, int w)
{
    for (int y = 0; y < n; y++) {
        u64 p = from[y], a = y ? from[y - 1] : 0, d = y < n - 1 ? from[y + 1] : 0, up = 0, low = 0;
        for (int x = 0; x < w; x++) {
            int P = p >> x & 1, A = a >> x & 1, D = d >> x & 1, L = x ? p >> (x - 1) & 1 : 0, R = p >> (x + 1) & 1, e = P * 3, f = P * 3;
            if (A != D && L != R) {
                if (L == A) e = (e & 2) | A; else e = (e & 1) | A << 1;
                if (L == D) f = (f & 2) | D; else f = (f & 1) | D << 1;
            }
            up |= (u64)e << 2 * x; low |= (u64)f << 2 * x;
        }
        to[2 * y] = up; to[2 * y + 1] = low;
    }
}

/* w x n pixels, two a byte */
static void draw(int x, int y, const u8 *p, int w, int n, unsigned colour)
{
    u16 *to = SCREEN + 320 * y + x;
    for (int j = 0; j < n && y + j < 240; j++, p += w >> 1, to += 320)
        for (int i = 0; i < w && x + i < 320; i++) {
            int v = i & 1 ? p[i >> 1] >> 4 : p[i >> 1] & 15;
            if (v) dot(to + i, v, colour);
        }
}

#ifdef DARK                                              /* light letters on a bright yellow or orange ground (our amber) become black, grey and coloured ones dark brown */
static unsigned readable(int x, int y, unsigned colour)
{
    unsigned g = SCREEN[320 * y + x];
    if (g >> 11 < 24 || (g >> 5 & 63) < 32 || (g & 31) > 12) return colour;
    return (colour >> 5 & 63) > 48 ? 0 : colour == 0x7BEF ? 0x5260 : (colour >> 5 & 63) > 20 ? 0 : colour;
}
#endif

void sharp(int x, int y, int how, u32 what)
{
    struct small s; int font = how & 255, k = how >> 8 == 1 ? 2 : 3, c = what & 0xFFFF; unsigned colour = what >> 16;
    x &= 0xFFFF; y &= 0xFFFF;
    if (c <= ' ' || x >= 320 || y >= 240) return;
#ifdef DARK
    colour = readable(x, y, colour);
#endif
    if (k == 2) {
        if (c <= '~' && (font <= 7 || font == 9)) { draw(x, y + 2, alphabet[c - 33][0], 14, 25, colour); return; }
        if (font == 10 && c >= 0xF0 && c <= 0xFD) { draw(x, y, signs.narrow[c - 0xF0], 14, 28, colour); return; }
        if (font <= 7) for (int i = 0; i < 10; i++) if (signs.wide[i] == c) { draw(x, y + 2, signs.big[i], 28, 25, colour); return; }
    }
    u16 *to = SCREEN + 320 * y + x;
    s.dots = 0; lookup(font, c, &s);
    if (!s.dots || s.w > 14 || s.h > 14) return;
    u64 one[14], two[28], four[56]; int b = (s.w + 7) >> 3;
    for (int j = 0; j < s.h; j++) {
        u64 v = 0;
        for (int i = 0; i < s.w; i++) v |= (u64)(s.dots[j * b + (i >> 3)] >> (7 - (i & 7)) & 1) << i;
        one[j] = v;
    }
    twice(one, two, s.h, s.w); twice(two, four, 2 * s.h, 2 * s.w);
    for (int j = 0; j < k * s.h && y + j < 240; j++, to += 320) {
        u64 u = four[(4 * j + 1) / k], l = four[(4 * j + (k == 2 ? 2 : 3)) / k];
        for (int i = 0; i < k * s.w && x + i < 320; i++) {
            int m = (4 * i + 1) / k, n = (4 * i + (k == 2 ? 2 : 3)) / k, v = (u >> m & 1) + (u >> n & 1) + (l >> m & 1) + (l >> n & 1);
            if (v) dot(to + i, v == 4 ? 15 : v * 4 - 1, colour);
        }
    }
}
