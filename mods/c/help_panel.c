/* Panel (SUB): the setup menu's list as three lines with an explanation below, in place of four lines (mods/helptext.py).
   The body still sends four lines, the chosen one and the value.  Some of its items hold settings of ours too, up to seven; each gets a line of its own here, behind its parent.  The body says
   that it is on such a line with its number, 1 to 7, as a character at the value's end, and learns from the height of a touch which one was meant (mods/c/lines_body.c). */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned u32;
#include "visual.h"
struct line { u8 tens, units, flags, spare; u16 text[16]; };      /* flags, bit 6: not shown; Yaesu leaves the words of the group before in it */
struct value { u8 flags, length; u16 text[16]; };        /* flags, bit 1: being changed; bit 5: it opens a page */
#define PAGE ((volatile u8 *)0x5BFBC)                    /* the painter's copy of the body's message */
#define KIND PAGE[199]                                   /* 1-18, 20-23 = a category; 19 = the function list, which stays as it is */
#define CHOSEN PAGE[200]
#define VALUE ((const volatile struct value *)(PAGE + 202))
#define LINES ((const volatile struct line *)(PAGE + 236))
#define SHOWN (*(volatile u8 *)0xDFE8)                   /* which page is on the screen; 31 = this one */
#define LAST (*(volatile u32 *)0x7DFF8)                  /* the explanation drawn last; bits 29 to 31 turned by which line of ours it was */
#define HELD (*(volatile u32 *)0x7DFF4)                  /* what a finger that is down has touched */
#define TOP (*(volatile u32 *)0x7DFF0)                   /* the number of the line shown first */
#define SCREEN (*(u16 *volatile *)(*(u32 *)0x5C210 + 12))
#define HIGH 17
extern void old_line(int x, int x_text, int y, const struct line *, int place), fill(int x, int y, int w, int h, int colour), mark(u32 bits), unmark(int bit);
extern void preview(int glyph);                          /* mods/c/glyph_panel.c */
extern void old_lines(void), old_value(void), old_box(const struct value *);
extern const u8 *const items[], *const parts[];          /* by item number: its record; the three parts of the alphabet */
extern const u8 pairs[][2];
extern const struct { u16 at; u8 w; signed char x; } sizes[];      /* w: 0-3 how wide, 4-7 the step */

__asm__(".global _old_box\n_old_box: add #-28, r0, r0\n mov.l r1, 24[r0]\n bra.a _box_on\n");

static int number(int k)
{
    int t = LINES[k].tens, u = LINES[k].units;
    return LINES[k].flags & 64 || LINES[k].text[0] <= ' ' || u > 9 ? 0 : (t == 100 ? 0 : t * 10) + u;
}
static int moved(int n) { return n + BEFORE(n); }         /* the number it has with ours in between (mods/menuwords.py, OWN) */
static int behind(int n) { return BEHIND(n); }           /* how many of ours */
static int which(void) { int c = VALUE->text[15]; return c && c < 8 && c <= behind(number(CHOSEN & 3)) ? c : 0; }
static int record(int n, int ours) { return OWN - 1 + FIRST(n) + ours; }      /* where the words of a line of ours are */

/* the lines there would be, 16 x the body's line, + 1 to 7 for one of ours; the first one to show is the result.  They stay where they are as long as the chosen one is among the three, and else
   move no further than it takes: a line that can be seen never moves away from under the finger that touches it (until 2026-12-26 the chosen one went to the middle, and a finger that
   bounced on MY GLYPH met FACTORY RESET) */
static int line_number(int k) { int m = number(k >> 4); return moved(m) + (k & 15); }
static int plan(u8 *list, int *count, int *chosen)
{
    int n = 0, at = 0, ours = which(), first = 0;
    for (int k = 0; k < 4; k++) {
        int m = number(k); if (!m) continue;
        if (k == CHOSEN) at = n + ours;
        for (int i = 0; i <= behind(m); i++) list[n++] = 16 * k + i;
    }
    *count = n; *chosen = at;
    while (first < n - 3 && line_number(list[first]) < TOP) first++;
    if (first > at) first = at;
    if (first < at - 2) first = at - 2;
    return first;
}

/* pairs of letters stand as one byte from 128 on; returns where the next text begins */
const u8 *unpack(const u8 *p, u8 *to)
{
    u8 wait[24]; int n = 0;
    for (;;) {
        int c = n ? wait[--n] : *p++;
        if (c >= 128) { wait[n++] = pairs[c - 128][1]; wait[n++] = pairs[c - 128][0]; continue; }
        *to++ = c; if (!c) return p;
    }
}

/* the explanation for what is chosen now, and the clearer name of the value (0: as it is).  A record: name (ours only), explanation, then value, clearer name, explanation ..., 0 */
static const u8 *words(const u8 **shown)
{
    u8 text[TEXT_MOST]; int n = number(CHOSEN & 3), ours = which(), long_ = VALUE->length; const u8 *p, *about;
    if (shown) *shown = 0;
    if (ours) n = record(n, ours);
    if (!n || n >= ITEMS || !(p = items[n])) return 0;
    if (ours) p = unpack(p, text);
    about = p; p = unpack(p, text);
    if (long_ > 16) long_ = 16;
    while (long_ && VALUE->text[long_ - 1] <= ' ') long_--;
    while (long_ && !(VALUE->flags & 32) && *p) {
        int i = 0; const u8 *name = unpack(p, text), *more;
        while (i < long_ && text[i] == (VALUE->text[i] > 126 ? 1 + (VALUE->text[i] & 1) : VALUE->text[i])) i++;      /* U+215D and U+215C, his minus and plus: 2 and 1 */
        more = unpack(name, text + 40);
        if (i == long_ && !text[i]) { if (shown) *shown = name; if (VALUE->flags & 2) about = more; break; }
        p = unpack(more, text);
    }
    return about;
}
/* MY GLYPH: the number of the one chosen stands behind its name, as U+E001 up (mods/glyphmenu.py); 0 on every other item and for OFF */
static int glyph(void) { int g = VALUE->text[14] - 0xE000; return which() && g > 0 && g < GLYPHS ? g : 0; }
/* a colour's number + 1, from U+E100 up at the fifteenth place of its name (mods/freqmenu.py, mods/scopemenu.py); 0 on every other line */
static int colour(void) { int c = VALUE->text[14] - 0xE100; return KIND != 19 && c >= 0 && c < 64 ? c + 1 : 0; }
/* the light above the dial (mods/ledmenu.py): its colour's number from U+E200 up, a bit each for green, blue and red */
static int led(void) { int c = VALUE->text[14] - 0xE200; return which() && c > 0 && c < 8 ? c : 0; }
#ifdef SAMPLE_AT
/* VISUALIZER (mods/visual.py): the picture's number from U+E300 up, + 1 */
static int seen(void) { int c = VALUE->text[14] - 0xE300; return which() && c >= 0 && c < 8 ? c + 1 : 0; }
#else
#define seen() 0
#endif
static u32 now(void) { return (u32)words(0) ^ (u32)(glyph() + colour() + led() + seen()) << 23 ^ (u32)which() << 29; }

static int small(int x, int y, int c)                    /* returns the step */
{
    int w = sizes[c -= 33].w & 15; const u8 *p = parts[c >> 5] + sizes[c].at; u16 *to = SCREEN + 320 * y + x + sizes[c].x;
    for (int j = 0; j < HIGH; j++, to += 320, p += (w + 1) >> 1)
        for (int k = 0; k < w; k++) {
            int v = k & 1 ? p[k >> 1] >> 4 : p[k >> 1] & 15;
            if (v) to[k] = (v * 28 / 15) << 11 | (v * 56 / 15) << 5 | v * 28 / 15;
        }
    return sizes[c].w >> 4;
}

/* a packed text, two lines at most; mods/c/page_panel.c uses it too */
void say(const u8 *p, int y)
{
    u8 text[TEXT_MOST]; int x = 4;
    unpack(p, text);
    for (u8 *t = text; *t; t++) {
        if (*t == 10) { x = 4; y += 19; continue; }
        x += *t > ' ' ? small(x, y, *t) : SPACE;
    }
}

#ifdef COLOURS
/* beside the explanation of a frequency's colour: 145 in it, with the digits of the lower receiver (mods/mainscreen.py) in the four colours, top to foot, of mods/c/tint.h */
extern const u8 digits_a[][29][14], stops[][4][3];
static void digits(int n)
{
    for (int y = 0; y < 29; y++) {
        int v = y * 41 / 28, k = 0, c[3]; u16 *to = SCREEN + 320 * (y + 167) + 233;
        if (v >= 21) { v -= 21; k = 2; }
        for (int i = 0; i < 3; i++) c[i] = (stops[n][k][i] * (20 - v) + stops[n][k + 1][i] * v) / 20;
        for (int x = 0; x < 84; x++) {
            int d = x < 28 ? 1 : x < 56 ? 4 : 5, i = x % 28, g = digits_a[d][y][i >> 1] >> 4 * (i & 1) & 15;
            if (g) to[x] = (c[0] * g / 15 >> 3) << 11 | (c[1] * g / 15 >> 2) << 5 | c[2] * g / 15 >> 3;
        }
    }
}
#endif
#ifdef SCOPE_BLUE
/* beside that of the band scope's: 21 bars, a shade for each height as on the scope; BLUE from Yaesu's own bar of 54 points (0xFFF01F44) */
extern const u16 shades[][TALL + 1];
static void bars(int n)
{
    const u16 *his = *(const u16 **)0xFFF01F48;
    for (int i = 0; i < 21; i++) {
        u32 w = i < 8 ? 0x64385243 : i < 16 ? 0x437DFB64 : 0x34263; int h = 3 + (w >> 4 * (i & 7) & 15) * 34 / 15;
        for (int up = 0; up < h; up++) {
            int c = n == SCOPE_BLUE ? his[53 - up * 53 / (h - 1)] : shades[n - (n > SCOPE_BLUE)][up * TALL / 36]; u16 *to = SCREEN + 320 * (200 - up) + 233 + 4 * i;
            to[0] = to[1] = to[2] = c;
        }
    }
}
#endif

static void explain(void)
{
    const u8 *p = words(0);
    LAST = now();
    fill(0, 160, 320, 43, 0);
    if (p) say(p, 163);
    if (glyph()) preview(glyph());
    if (led()) for (int c = led(), y = -14, w; y <= 14; y++) {      /* a lamp of that colour; ORANGE is green and red */
        for (w = 14; w * w + y * y > 205; w--);
        fill(275 - w, 181 + y, 2 * w + 1, 1, c == 5 ? 0xFC60 : (c & 4 ? 31 << 11 : 0) | (c & 1 ? 56 << 5 : 0) | (c & 2 ? 31 : 0) | (c == 2 ? 20 << 5 : 0));
    }
#ifdef COLOURS
    if (colour() && number(CHOSEN & 3) != SCOPE_ITEM) digits(colour() - 1);
#endif
#ifdef SCOPE_BLUE
    if (colour() && number(CHOSEN & 3) == SCOPE_ITEM) bars(colour() - 1);
#ifdef SAMPLE_AT
    int v = seen(), c = SCOPE_SHADE;
    if (v == 1) bars(c < 2 ? SCOPE_BLUE : c - 2 + (c - 2 >= SCOPE_BLUE)); else if (v) (*(void (**)(int))SAMPLE_AT)(v - 1);
#endif
#endif
}

void lines(void)
{
    u8 list[32], text[TEXT_MOST]; int n, at, first = plan(list, &n, &at), was = CHOSEN;
    for (int j = 0; j < 3; j++) {
        struct line l; int k = j + first < n ? list[j + first] : -1, i;
        for (i = 0; i < 16; i++) l.text[i] = ' ';
        l.tens = l.units = 100; l.flags = 64; l.spare = 0;
        if (k >= 0) {
            const volatile struct line *f = &LINES[k >> 4]; int m = number(k >> 4);
            for (i = 0; i < 16; i++) l.text[i] = f->text[i];
            l.flags = f->flags;
            if (k & 15) {
                unpack(items[record(m, k & 15)], text);
                for (i = 0; text[i]; i++) l.text[i] = text[i];
                for (; i < 16; i++) l.text[i] = ' ';
                l.flags = f->flags & ~0x23;
            }
            m = line_number(k); l.tens = m < 10 ? 100 : m / 10; l.units = m % 10;
        }
        CHOSEN = k >= 0 && first + j == at ? j : 100;
        old_line(6, 62, 42 + 42 * j, &l, j);
    }
    CHOSEN = was; if (n) TOP = line_number(list[first]);
    explain();
    if (*(volatile u16 *)0xE67E >= 240) HELD = 0;
}
/* Yaesu's painter of all lines, from where he has seen that it is not the function list */
__asm__(".global _instead\n_instead: bsr.a _lines\n rtsd #8\n");

/* Yaesu repaints one line at a time; ours move, so all of them, and the value, whose name depends on the item */
void rows(void) { for (int i = 6; i < 10; i++) unmark(i); mark(16); old_lines(); }
#define ROW(n) __asm__(".global _row_" #n "\n_row_" #n ": mov.l #0x5C083, r14\n movu.b [r14], r14\n cmp #19, r14\n beq 1f\n bra.a _rows\n1: bra.a _old_row_" #n "\n");
ROW(a) ROW(b) ROW(c) ROW(d)

void value(void) { old_value(); if (KIND != 19 && now() != LAST) mark(32); }

/* number and name above the lines of an item with several settings: the same number as in the list */
__asm__(".global _old_heading\n_old_heading: sub #12, r0\n mov.l r1, 8[r0]\n bra.a _heading_on\n");
struct head { u8 flags, tens, units, length; u16 text[16]; };
extern void old_heading(const struct head *);
void heading(const struct head *h)
{
    struct head w; int n = moved((h->tens == 100 ? 0 : h->tens * 10) + h->units);
    w.flags = h->flags; w.tens = h->tens; w.units = h->units; w.length = h->length;
    for (int i = 0; i < 16; i++) w.text[i] = h->text[i];
    if (h->units < 10) { w.tens = n < 10 ? 100 : n / 10; w.units = n % 10; }
    old_heading(&w);
}

/* the box with the value: with our name for it */
void box(const struct value *v)
{
    struct value w; const u8 *name; u8 text[TEXT_MOST]; int i;
    if (KIND == 19) { old_box(v); return; }
    words(&name); w.flags = v->flags; w.length = v->length;
    for (i = 0; i < 16; i++) w.text[i] = v->text[i];
    if (name) { unpack(name, text); for (i = 0; text[i]; i++) w.text[i] = text[i]; w.length = i; for (; i < 16; i++) w.text[i] = ' '; }
    old_box(&w);
}

/* the height of a touch, as the body's four lines would have it: the first four points = Yaesu's setting, the next ones = ours.  Asked for several times while a finger is down, never when it
   is lifted.  What it meant is settled the first time, because the lines may move under it; it holds for that place until the lines are drawn with no finger there (lines()) */
int height(void)
{
    int y = *(volatile u16 *)0xE67E, n = 0, at, j, k; u8 list[32];
    j = y - (int)(HELD >> 12 & 0xFFF);
    if (HELD >> 24 == 0xC3 && j > -12 && j < 12) return HELD & 0xFFF;
    if (SHOWN == 31 && KIND != 19 && y >= 34 && y < 202) {
        j = y < 160 ? plan(list, &n, &at) + (y - 34) / 42 : 99;
        if (j >= n) y = DEAD;                            /* the explanation */
        else { k = list[j]; y = 34 + 42 * (k >> 4) + 5 + 4 * (k & 15); }
        HELD = 0xC3000000 | *(volatile u16 *)0xE67E << 12 | y;
    }
    return y;
}
