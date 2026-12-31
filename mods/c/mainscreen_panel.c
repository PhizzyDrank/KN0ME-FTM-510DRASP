/* Panel (SUB): the main screen with two receivers as one design, in the FTX-1's language (mods/mainscreen.py).  Takes the place of Yaesu's background, full paint and
   item routines of that page; the values are the ones the body sends him anyway. */
#include "outline.h"
typedef unsigned char u8; typedef signed char s8; typedef unsigned short u16; typedef unsigned u32;
#include "letters.h"
#define RGB(r, g, b) ((r) >> 3 << 11 | (g) >> 2 << 5 | (b) >> 3)
#define INK 0xFFFF
#define BAR RGB(25, 28, 33)                              /* the top bar */
#define GREY RGB(156, 154, 173)                          /* a label before its value */
#define OFF RGB(140, 142, 148)                           /* letters on the other receiver's keys */
#define DARK RGB(84, 87, 94)                             /* RX with nothing to hear */
#define AMBER RGB(255, 150, 32)
#include "style.h"
#define RED RGB(255, 40, 24)
#define HIGH RGB(112, 170, 255)
#define UNLIT RGB(32, 40, 48)
#define UNLIT_HIGH RGB(24, 32, 49)
#define TRACK RGB(52, 52, 60)
#define LINE RGB(45, 48, 56)
#define WINDOW 0x5BFAC
#define B ((const volatile u8 *)0x5BFFF)                 /* the body's message, as Yaesu's page keeps it; pairs are receiver 1, 2 */
#define SEEN(r) ((volatile u8 *)0xE36C + 9 * ((r) - 1))  /* Yaesu's list of digits drawn; he empties it at each call and never fills it.  Here: the last frequency, for calls */
#define MIXED (*(volatile u8 *)0xE168)                   /* the first of them, and two bits of mods/c/style.h */
#define COLOUR(up) (*(volatile u8 *)((up) ? 0xE168 : 0xE16B) & 63)      /* frequency colours, mods/freqmenu.py */
#define GLYPH (*(const volatile u8 *)0xE169 >> 1)        /* mods/glyphmenu.py */
#define BIG (HAS_NAMES && (GLYPHS ? *(const volatile u8 *)0xE169 & 1 : *(const volatile u8 *)0xE169 == 1))      /* MEMORY LIST MODE (menu 21), mods/bigname.py: names large, frequency small; or the other way round */
#define BLANK 0x64
#define RIGHT 314
#define SHADES 0x10000                                   /* + number: a frequency colour, top to foot */
#define DIMMED 0x100                                     /* + this: the lower receiver's */
extern const struct font letters, label;
struct size { u16 across, down; u8 capital, space, apart, z; };      /* the large ones are outlines (mods/letters.py): points a step, 1/65536 */
extern const struct size sizes[3];
#define CALL sizes
#define NAME (sizes + 1)
#define LONGNAME (sizes + 2)
extern const struct { u16 at; u8 step, z; short top, foot; } outlines[94];
extern const u8 shapes[];
extern const u8 digits_a[6][29][14], digits_b[5][29][14];                      /* the lower frequency: 0-9 and the dash, 28 wide */
extern const char words[][8];                            /* mods/mainscreen.py WORDS */
extern const u8 text_code[256], ctcss[50][5], dcs[104][3], stops[][4][3], colours;
extern const struct art { const u8 *shape; u16 wide, spare; } arts[];      /* the glyphs, mods/shapes.py: 32 steps a unit, 19 units high */
extern int open(int window, int x, int y, int w, int h);
extern void flush(void), tiles(void), band(int), big_digits(int x, int y, int style);

static void fill(int x, int y, int w, int h, unsigned c)
{
    for (u16 *p = SCREEN + 320 * y + x; h--; p += 320) for (int i = 0; i < w; i++) p[i] = c;
}

static unsigned shade(unsigned c, int j, int rows)       /* row j of a letter; four colours top to foot, as mods/c/tint.h */
{
    if (c < SHADES) return c;
    int v = j < 0 ? 0 : j < rows ? j * 41 / (rows - 1) : 41, k = 0, m = c & DIMMED ? 13 : 20, q[3]; c &= 255;
    if (v >= 21) { v -= 21; k = 2; }
    for (int i = 0; i < 3; i++) q[i] = m * (stops[c][k][i] * (20 - v) + stops[c][k + 1][i] * v) / 400;
    return RGB(q[0], q[1], q[2]);
}

static unsigned ink(int r, int up)                       /* of what stands in the frequency's place */
{
    unsigned n = COLOUR(up);
    if ((B[1 + r] & 15) == 2) return RED;
    return HAS_COLOURS && n && n < colours ? SHADES + n + (up ? 0 : DIMMED) : up ? INK : RGB(150, 154, 162);
}

static int letter(const struct font *f, int x, int y, int c, unsigned colour, int draw)       /* the next x */
{
    if (c <= ' ' || c > 128) return x + f->space;
    c -= 33;
    int w = f->c[c].w, at = x + f->c[c].x; const u8 *d = f->dots[c >= 48] + f->c[c].at;
    if (draw && at >= 0 && at + w <= 320) for (int j = f->c[c].y, e = j + f->c[c].h; j < e; j++) {
        u16 *p = SCREEN + 320 * (y + j) + at; unsigned k = shade(colour, j, f->capital);
        for (int i = 0; i < w; i++) half(p, d, i, k);
        d += (w + 1) >> 1;
    }
    return x + f->c[c].step;
}

static int text(const struct font *f, int x, int y, const char *s, int n, unsigned colour, int draw)      /* y: the capitals' top */
{
    while (n-- && *s) x = letter(f, x, y, (u8)*s++, colour, draw);
    return x;
}
struct place { u16 *to; int w, first, rows; unsigned c; };      /* first, rows: what of the colour's height row 0 is */
static void fall(void *own, int y, const u8 *cover)
{
    struct place *p = own; u16 *t = p->to + 320 * y; unsigned k = shade(p->c, y + p->first, p->rows);
    for (int i = 0; i < p->w; i++) dot(t + i, cover[i], k);
}

static int big(const struct size *f, int x, int y, const char *s, int n, unsigned colour, int draw)
{
    while (n--) {
        int c = *s++ - 33;
        if (c < 0 || c >= 94) { x += f->space; continue; }
        int w = (outlines[c].step * f->across + 0x8000) >> 16, a = (outlines[c].top * f->down >> 16) - 1, h = (outlines[c].foot * f->down >> 16) + 2 - a;
        if (draw && x > 0 && x + w + 1 <= 320) { struct place p = {SCREEN + 320 * (y + a) + x - 1, w + 2, a, f->capital, colour}; outline(shapes + outlines[c].at, f->across, f->down, 64, -64 * a, w + 2, h, fall, &p); }
        x += w + f->apart;
    }
    return x;
}

static int wide(const char *s, int n) { return text(&letters, 0, 0, s, n, 0, 0) - 1; }
static void right(int x, int y, const char *s, int n, unsigned c) { text(&letters, x - wide(s, n), y, s, n, c, 1); }

/* the FTX-1's key (chaotic_rd_face): lit from above, corners cut; red: transmitting */
static void key(int x, int y, int w, int h, int red, const char *s, int n, unsigned c)
{
    for (int i = 0; i < h; i++) {
        int k = i * 256 / (h - 1), in = i == 0 || i == h - 1 ? 2 : i == 1 || i == h - 2 ? 1 : 0, r = 56 - (38 * k >> 8), g = 58 - (39 * k >> 8), b = 65 - (43 * k >> 8);
        if (i == 1) { r = 92; g = 96; b = 106; }
        if (STYLE && !red) { fill(x + in, y + i, w - 2 * in, 1, face(i, h)); continue; }
        if (red && LIGHT) { fill(x + in, y + i, w - 2 * in, 1, RED); continue; }
        if (red) { r = r / 2 + 128; g = g / 2 + 12; b = b / 2 + 8; }
        fill(x + in, y + i, w - 2 * in, 1, RGB(r, g, b));
    }
    if (red && LIGHT) c = 0;                             /* there black becomes the page */
    text(&letters, x + (w - wide(s, n)) / 2, y + (h - 12) / 2, s, n, c, 1);
}

static int is_call(int r) { return B[3 + r] & 1; }
static const volatile u8 *codes(int r) { return B + 80 + 12 * r; }
static const volatile u8 *title(int r) { return B - 4 + 32 * r; }
static int length(int r)                                 /* of the memory name, 0: none to show */
{
    int n = B[3 + r] & 2 ? 16 : 0;
    while (n && (title(r)[2 * n - 1] == ' ' || !title(r)[2 * n - 1])) n--;
    return n;
}
static int large(int r) { return BIG ? length(r) : 0; }
static int spell(int r, char *s, int n)                  /* n letters of the name */
{
    for (int i = 0; i < n; i++) { int q = title(r)[2 * i + 1]; s[i] = title(r)[2 * i] || q > 126 ? '?' : q; }
    return n;
}
static int top(void) { return B[1] & 2 ? 1 : 2; }
static int split(void) { return B[126] && B[126] <= 4; } /* Yaesu's function tiles stand below */

/* 144.000 in small letters: up to 9 */
static int frequency(char *s, const volatile u8 *d)
{
    int n = 0;
    for (int i = 0; i < 8; i++) {
        if (i == 3 && n) s[n++] = '.';
        if (i == 7 && !d[i]) break;                      /* 144.0375 */
        if (d[i] < 10) s[n++] = '0' + d[i]; else if (d[i] == 202) s[n++] = '-';
    }
    return n;
}

struct line { int x, y, end; unsigned c; };
/* a grey label and its value; what does not fit is left out whole */
static void pair(struct line *l, const char *a, int na, const char *s, int n)
{
    int w = (na ? wide(a, na) + (n ? 3 : 0) : 0) + (n ? wide(s, n) : 0);
    if (l->x + w > l->end) return;
    int x = l->x; l->x += w + 8;
    if (na) x = text(&letters, x, l->y, a, na, GREY, 1) + 2;
    if (n) text(&letters, x, l->y, s, n, l->c, 1);
}
static void word(struct line *l, int w) { pair(l, 0, 0, words[w], 8); }

/* the row of keys: what is tuned, RX or TX, then squelch, shift and the rest; the mode at the right */
static void keys(int r, int up, int y, int end)
{
    int k = B[3 + r], m = B[5 + r], s = B[7 + r], t = B[21 + r], type = B[22 + 2 * r], v = B[23 + 2 * r], lamp = B[1 + r] & 15, n = 0, h = up ? 20 : 18, x = 4;
    char w[12]; const volatile u8 *num = B + 13 + 3 * r; unsigned c = up ? INK : OFF;
    if (k & 8) n = W_VFO; else if (k & 16) n = W_WX; else if (k & 32) n = W_HOME;
    else if (k & 64) { n = B[123 + r] & 63; n = n > 9 || n == 6 ? 0 : W_GROUP + n; }
    if (n) {
        int i = 0, d = 0; while (words[n][i]) w[i] = words[n][i], i++;
        for (int j = 0; j < 3; j++) { int q = num[j]; if (q == BLANK) continue; if (!d++ && i > 1 && i < 9) w[i++] = ' '; if (i < 12) w[i++] = text_code[q]; }
        int q = wide(w, i) + 12; key(x, y, q, h, 0, w, i, c); x += q + 3;
    }
    key(x, y, 33, h, lamp == 2, words[lamp == 2 ? W_TX : W_RX], 8, lamp == 2 ? INK : lamp == 8 ? HIGH : lamp ? c : DARK); x += 41;
    if (m & 7) { key(270, y, 46, h, 0, words[W_MODE + (m & 7)], 8, c); if (m & 8) fill(278, y + h - 2, 30, 1, up ? AMBER : OFF); }      /* the bar: mode chosen by the radio */
    struct line l = {x, y + (h - 12) / 2, end, c};
    if (m & 0x60) { word(&l, m & 0x40 ? W_P : W_X); if (m & 16) word(&l, W_R); } else if (m & 16) word(&l, W_GM);
    if (t & 4) {
        n = 0; if (type == 1 || type == 2) w[n++] = 126 + type;
        if (v < 2) { w[n++] = 'A'; w[n++] = v ? '9' : '1'; w[n++] = v ? '6' : '2'; }
        if (n) pair(&l, 0, 0, w, n);
        if (t & 8) word(&l, W_MAIL);
    } else if (t & 2) {
        if (type && type <= 10) {
            const u8 *p = 0; int q = 0; n = 0;
            if (type == 4 || type == 7 || type == 9) { if (v < 104) p = dcs[v], q = 3; } else if (type <= 3 || type == 8) { if (v < 50) p = ctcss[v], q = 5; }
            if (p) while (q--) { if (*p != ' ') w[n++] = *p; p++; }
            if (n) pair(&l, words[W_TONE + type], 8, w, n); else word(&l, W_TONE + type);
        }
        if (t & 16) word(&l, W_BELL);
    } else if (t & 0x41) { w[0] = '0' + v / 10 % 10; w[1] = '0' + v % 10; pair(&l, words[W_DG + (t >> 6 & 1)], 8, w, 2); }
    if (B[123 + r] & 64 && k & 64) word(&l, W_R); else if (s & 0x60) word(&l, W_SHIFT + (s >> 5 & 3));
    if (k & 4) word(&l, W_X);
}

extern void lined(const u8 *, int, int, int, u16 *, int, int, unsigned, void (*)(void *, int, const u8 *), void *);      /* mods/c/glyph_panel.c: on a light look */
/* the glyph, 38 rows high */
static int art(int g, int x, int y, unsigned c)
{
    const struct art *a = arts + g - 1; int w = 2 * a->wide;
    if (w > 108) return x;
    struct place p = {SCREEN + 320 * y + x, w, 0, 38, c};
    if (LIGHT) { p.to -= 321; p.w += 2; p.rows = 40; lined(a->shape, 4096, 4096, 1, p.to, p.w, 40, 0, fall, &p); return x + w; }
    outline(a->shape, 4096, 4096, 0, 0, w, 38, fall, &p);
    return x + w;
}

static int glyph_of(int c)                               /* the codes of mods/c4fm.py */
{
    if (c == 145) return GLYPHS - 2;
    if (c == 178) return GLYPHS - 1;
    if (c < 192 || c > 239 || (c >= 202 && c <= 205) || c == 211 || c == 212) return 0;
    return c - 191 - (c > 205 ? 4 : 0) - (c > 212 ? 2 : 0);
}

static int fits(const struct size *f, int x, const char *s, int n) { return big(f, x, 0, s, n, 0, 0) <= RIGHT + 2; }

/* the lower receiver's frequency, right-aligned like the upper one */
static void small_digits(int r)
{
    const volatile u8 *d = codes(r); unsigned c = ink(r, 0); int x = 150, n = 0; char s[2];
    for (int i = 6; i < 8; i++) if (d[i] < 10) s[n++] = '0' + d[i];
    if (n) text(&letters, x + 146, 183, s, n, c < SHADES ? c : shade(c, 28, 29), 1);
    for (int i = 0; i < 6; i++) {
        if (i == 3) { if (B[7 + r] & 2) fill(x + 2, 191, 4, 4, shade(c, 28, 29)); x += 8; }
        int q = d[i] == 202 ? 10 : d[i];
        if (q <= 10) for (int j = 0; j < 29; j++) {
            u16 *p = SCREEN + 320 * (166 + j) + x; unsigned k = shade(c, j, 29);
            for (int i = 0; i < 28; i++) half(p, q < 6 ? digits_a[q][j] : digits_b[q - 6][j], i, k);
        }
        x += 22;
    }
}

static void large_digits(int r)                          /* Yaesu's, red on the air */
{
    u8 kept[18]; int red = (B[1 + r] & 15) == 2, was = MIXED, x = 74;      /* always with room for the two small ones, which come and go while tuning */
   
    for (int i = 0; i < 18; i++) kept[i] = SEEN(1)[i];
    if (red) MIXED = was & 0xC0;                              /* white: a colour that fades to black would lose its shape */
    band(r); big_digits(x, 52, 0); band(255);
    for (int i = 0; i < 18; i++) SEEN(1)[i] = kept[i];
    if (!red) return;
    MIXED = was;
    for (u16 *p = SCREEN + 320 * 50, *e = p + 320 * 48; p < e; p++) if (*p) {
        int o = *p, v = o >> 5 & 63, a = (o >> 11) * 2, b = (o & 31) * 2;
        if (a > v) v = a;
        if (b > v) v = b;
        *p = 0; dot(p, v > 60 ? 64 : v, RED);
    }
}

static void middle(int r, int up)                        /* the frequency, a call or a name */
{
    char s[17]; int n = 0, x = 8; unsigned c = ink(r, up);
    if (is_call(r)) {
        const volatile u8 *q = codes(r); int i = 0, e = 12, g;
        while (i < e && q[i] == BLANK) i++;
        while (e > i && (q[e - 1] == BLANK || text_code[q[e - 1]] <= ' ')) e--;
        if (i < e && q[i] == 0x51) i++;
        else if (i < e && (g = glyph_of(q[i])) > 0 && g < GLYPHS) { i++; if (up) x = art(g, 8, 53, c) + 10; }
        while (i < e) s[n++] = text_code[q[i++]];
        if (up) { if (fits(CALL, x, s, n)) big(CALL, x, 53, s, n, c, 1); else if (fits(NAME, x, s, n)) big(NAME, x, 56, s, n, c, 1); else big(LONGNAME, x, 60, s, n, c, 1); }
        else big(LONGNAME, 8, 169, s, n, c, 1);
        return;
    }
    n = spell(r, s, large(r));
    if (n) {
        if (up && fits(NAME, 8, s, n)) big(NAME, 8, 56, s, n, c, 1); else big(LONGNAME, 8, up ? 60 : 169, s, n, c, 1);
        return;
    }
    if (up) large_digits(r); else small_digits(r);
}

static void remember(int r) { if (!is_call(r)) for (int i = 0; i < 8; i++) SEEN(r)[i] = codes(r)[i]; }

/* ten segments, as many as the body tells apart; the volume, or the squelch while it is being turned */
static void meter(int r, int up)
{
    int y = up ? 103 : 206, h = up ? 14 : 11, n = B[11 + r], squelch = B[7 + r] & 1, v = squelch ? B[9 + r] : B[13 + r], full = squelch ? 32 : 127, k = COLOUR(up), step = 18; char s[16];
    unsigned c = up ? INK : OFF, high = HAS_COLOURS && k && k < colours ? shade(SHADES + k + (up ? 0 : DIMMED), 0, 14) : HIGH;
    text(&letters, 6, y + (h - 12) / 2, words[(B[1 + r] & 15) == 2 ? W_PO : W_S], 8, c, 1);
    int small = is_call(r) || large(r) ? 0 : length(r);  /* the name beside the meter, which makes room for it */
    if (small) { spell(r, s, small); step = wide(s, small) <= RIGHT - 150 ? 11 : 6; right(RIGHT, y + (h - 12) / 2, s, small, c); }
    for (int i = 0; i < 10; i++) fill(32 + step * i, y, step - (step > 12 ? 3 : 2), h, i < n ? i < 7 ? INK : high : i < 7 ? UNLIT : UNLIT_HIGH);
    if (is_call(r) || large(r)) { n = frequency(s, is_call(r) ? SEEN(r) : codes(r)); right(RIGHT, y + (h - 12) / 2, s, n, GREY); }
    y += h + 6;
    text(&label, 6, y, words[squelch ? W_SQL : W_VOL], 8, squelch ? AMBER : GREY, 1);
    fill(32, y + 3, RIGHT - 32, 2, TRACK); v = v >= full ? RIGHT - 32 : v * (RIGHT - 32) / full;
    if (v) for (int j = 0; j < 4; j++) fill(32, y + 2 + j, v, 1, squelch ? AMBER : shade(ink(r, up), j, 4));      /* the volume in the frequency's colour */
}

static void compact(int r)                               /* the lower receiver above Yaesu's tiles */
{
    char s[16]; int n = 0;
    if (is_call(r)) { for (int i = 0; i < 12; i++) { int c = text_code[codes(r)[i]]; if (codes(r)[i] != 0x51 && (c > ' ' || n)) s[n++] = c; } }
    else { n = spell(r, s, large(r)); if (!n) n = frequency(s, codes(r)); }
    while (n && s[n - 1] <= ' ') n--;
    keys(r, 0, 150, 254 - wide(s, n)); right(262, 153, s, n, OFF);
}

void strip(void)                                         /* on every page that has one */
{
    int x = 6, n = 0, g = GLYPH; char s[8]; unsigned c = INK;
    fill(0, 0, 320, 22, BAR);
    if (g && g < GLYPHS) {
        const struct art *a = arts + g - 1; struct place p = {SCREEN + 320 + 6, a->wide, 0, 19, INK};
        if (LIGHT) { p.to -= 321; p.w += 2; lined(a->shape, 2048, 2048, 1, p.to, p.w, 21, BAR, fall, &p); }
        else outline(a->shape, 2048, 2048, 0, 0, a->wide, 19, fall, &p);
        x += a->wide + 8;
    }
    for (int i = 0; i < 8; i++) { int q = text_code[B[116 + i]]; if (q > ' ' && q < 127) s[n++] = q; else if (n) s[n++] = ' '; }
    while (n && s[n - 1] == ' ') n--;
    if (n && s[n - 1] == 'V') { int v = 0; for (int i = 0; i < n; i++) if (s[i] >= '0' && s[i] <= '9') v = 10 * v + s[i] - '0'; if (v < 108) c = RED; else if (v < 115) c = AMBER; }      /* tenths of a volt, the FTX-1's limits */
    int end = RIGHT - wide(s, n); right(RIGHT, 5, s, n, c);
    int a = B[0], b = B[1];                              /* the most important first: what does not fit is left out */
    unsigned f = (a & 1 && !(b & 16)) | (b >> 4 & 1) << 1 | (a >> 5 & 1) << 2 | (a >> 6 & 1) << 3 | (b >> 5 & 1) << 4 | (a >> 2 & 1) << 5 | (b >> 3 & 1) << 6 | (a >> 4 & 1) << 7 | (a >> 3 & 1) << 8 | (a >> 1 & 1) << 9;
    for (int i = 0; i < 10; i++) if (f >> i & 1) {
        int w = wide(words[W_ICON + i], 8);
        if (x + w + 13 > end) continue;                  /* a shorter one after it may still fit */
        if (x > 6) { fill(x, 5, 1, 12, RGB(80, 84, 92)); x += 7; }
        text(&letters, x, 5, words[W_ICON + i], 8, i == 0 || i == 2 ? RED : INK, 1); x += w + 6;
    }
}

static void receiver(int r)
{
    int up = r == top();
    if (!up && split()) { compact(r); return; }
    keys(r, up, up ? 26 : 141, 266); middle(r, up); meter(r, up);
}

void ground(void) { fill(0, 0, 320, 240, 0); }

void page(void)
{
    *(volatile u8 *)0xDFF0 = 0;
    fill(0, 0, 320, 240, 0); strip(); fill(0, 135, 320, 1, LINE);
    remember(1); remember(2); receiver(1); receiver(2);
    if (split()) tiles();
}

static void change(int r, int up, int k)                 /* k: what is new, in the order of Yaesu's items */
{
    int all = k == 0 || k == 13, mid = k == 4 || k == 11, bars = k >= 6 && k <= 8;      /* 0: RX or TX, which colours everything */
    int y = bars ? up ? 99 : 200 : mid ? up ? 50 : 162 : up ? 23 : 137, e = all || mid || bars ? up ? 134 : 240 : up ? 49 : 161;
    remember(r);
    if (!(open(WINDOW, 0, y, 320, e - y) & 255)) return;
    fill(0, y, 320, e - y, 0);
    if (!mid && !bars) keys(r, up, up ? 26 : 141, 266);
    if (all || mid) middle(r, up);
    if (all || mid || bars) meter(r, up);
    flush();
}

void item(int n)                                         /* the page with two receivers */
{
    n &= 255;
    if (n == 3) { if (open(WINDOW, 0, 0, 320, 22) & 255) { strip(); flush(); } return; }
    int r = n < 18 ? 1 : 2, up = r == top();
    if (up || !split()) { change(r, up, n - (r == 1 ? 4 : 18)); return; }
    remember(r);
    if (open(WINDOW, 0, 136, 320, 48) & 255) { fill(0, 136, 320, 48, 0); compact(r); flush(); }
}

/* the three pages with one receiver above something else (band scope, sound pictures, text lines): their upper 149 rows */
void single(int n) { change(top(), 1, (n & 255) - 5); }

int upper(int alone)                                     /* alone: opens its own window; the caller shows it if we say 1 */
{
    if ((alone & 255) == 1 && !(open(WINDOW, 0, 0, 320, 149) & 255)) return 0;
    fill(0, 0, 320, 149, 0); strip(); remember(1); remember(2); receiver(top());
    return 1;
}

/* The start-up screen's callsign, in the place of Yaesu's painter of its three lines of letters (only the first is ever used): as large as there is room below the red line, 64 rows at most.
   A zero gets its stroke, as in the other callsigns */
#define SIGN ((const volatile u8 *)0x5C07F)              /* ten letters in his code */
void boot(void)
{
    char s[10]; int n = 0, x; struct size f; f.z = 0;
    for (int i = 0; i < 10; i++) { int q = text_code[SIGN[i]]; if (q > ' ' && q < 127) s[n++] = q; }
    fill(0, 135, 320, 105, 0);
    for (f.capital = 64; ; f.capital -= 2) {
        f.across = sizes[0].across * f.capital / 38; f.down = sizes[0].down * f.capital / 38; f.space = f.capital / 3; f.apart = f.capital / 16;
        x = big(&f, 0, 0, s, n, INK, 0) - f.apart;
        if (x <= 304) break;
    }
    x = (320 - x) / 2;
    for (int i = 0; i < n; i++) {
        int y = 136 + (100 - f.capital) / 2, to = big(&f, x, y, s + i, 1, INK, 1);
        if (s[i] == '0') {
            int k = '/' - 33, w = f.across * 46 >> 16, h = f.down * 88 >> 16; struct place p = {SCREEN + 320 * (y + (f.capital - h) / 2) + x + (to - f.apart - x - w) / 2, w + 2, 0, f.capital, INK};
            outline(shapes + outlines[k].at, f.across * 46 / 76, f.down * 88 / 174, 64, 0, w + 2, h + 1, fall, &p);
        }
        x = to;
    }
}
