/* Panel (SUB): the lists, keypads and setting pages in the FTX-1's language (mods/skin.py).  Yaesu's pages stay as they are; what they are put together from is drawn here instead:
   his frames, keys and key words (pictures), his lines of text, and the tiles of the function list. */
typedef unsigned char u8; typedef signed char s8; typedef unsigned short u16; typedef unsigned u32;
#define RGB(r, g, b) ((r) >> 3 << 11 | (g) >> 2 << 5 | (b) >> 3)
#define INK 0xFFFF
#define ACCENT 0xFE00                                    /* what is chosen: flat, with black letters */
#define GREY RGB(156, 154, 173)                          /* a label before its value */
#define DIM RGB(92, 95, 104)                             /* switched off */
#define LINE RGB(45, 48, 56)
#define FADED RGB(120, 92, 0)                             /* switched off, on the accent */
#define UNLIT RGB(32, 40, 48)
#define HIGH RGB(112, 170, 255)
#define HELD RGB(84, 87, 94)
#define RED RGB(255, 40, 24)
#define BOX RGB(32, 34, 40)
#define AMBER RGB(255, 150, 32)                          /* the volume */
#include "style.h"
#define ON_RED (LIGHT ? 0 : INK)                         /* a light look turns black into its page, white into its letters */
#define SCREEN (*(u16 *volatile *)(*(u32 *)0x5C210 + 12))
struct picture { u16 w, h; const u8 *data; u8 format; };
struct font { u8 capital, space; u16 z; const u8 *dots[2]; struct { u16 at; u8 w, step; s8 x, y; u8 h, z; } c[96]; };      /* as in mainscreen_panel.c */
extern const struct font text, narrow, small, digit;
extern const struct picture *const faces[][111];         /* Yaesu's large letters, from number 12 on: a word each, then ' ' to 127 and 240 to 253 */
#define PALETTE(n) ((const u16 *)0xFFEC41F4 + 256 * ((n) - 1))
#define M ((const volatile u8 *)0x5BFBC)                 /* the body's message */
extern const struct { u16 at; u8 style, word; } parts[];      /* Yaesu's pictures by address, in order */
extern const char words[][16];
extern const u16 grounds[];                              /* the colours pictures stand on */
extern const u8 of_font[53];
extern const struct { u16 set, c; } codes[256];           /* Yaesu's own numbers for characters */
extern const struct { u32 from; u8 how; u8 z[3]; } lines[];   /* who writes the line, and how */
enum { LEFT = 1, MIDDLE, ROW_NAME, FIGURES };
enum { KEY, KEY_LIT, ROW, ROW_LIT, FIELD, FIELD_LIT, FLAT_LIT, WORD, WORD_DIM, WORD_LIT, TILE, TILE_LIT, TILE_DIM, MODE, MODE_DIM, METER, GROUND };

static void fill(int x, int y, int w, int h, unsigned c)
{
    if (y + h > 240) h = 240 - y;
    if (x + w > 320) w = 320 - x;
    for (u16 *p = SCREEN + 320 * y + x; h-- > 0; p += 320) for (int i = 0; i < w; i++) p[i] = c;
}

static void dot(u16 *p, int v, unsigned c)               /* v 0-15 over what is there */
{
    if (!v) return;
    if (v == 15) { *p = c; return; }
    unsigned o = *p; int r = o >> 11, g = o >> 5 & 63, b = o & 31;
    r += ((int)(c >> 11) - r) * v / 15; g += ((int)(c >> 5 & 63) - g) * v / 15; b += ((int)(c & 31) - b) * v / 15;
    *p = r << 11 | g << 5 | b;
}

static int letter(const struct font *f, int x, int y, int c, unsigned ink)      /* y: the capitals' top.  Returns the step */
{
    c -= 33;
    if ((unsigned)c >= 96) return f->space;
    int w = f->c[c].w, wide = (w + 1) >> 1; const u8 *d = f->dots[c >= 48] + f->c[c].at;
    x += f->c[c].x; y += f->c[c].y;
    for (int j = 0; j < f->c[c].h; j++, y++, d += wide)
        if (y >= 0 && y < 240) for (int i = 0; i < w; i++) if (x + i >= 0 && x + i < 320) dot(SCREEN + 320 * y + x + i, i & 1 ? d[i >> 1] >> 4 : d[i >> 1] & 15, ink);
    return f->c[c].step;
}

static int step(const struct font *f, int c) { return (unsigned)(c - 33) < 96 ? f->c[c - 33].step : f->space; }

static void key(int x, int y, int w, int h, int style)
{
    int lit = style == KEY_LIT || style == FIELD_LIT;
    for (int j = 0; j < h && y + j < 240; j++) {
        int cut = j == 0 || j == h - 1 ? 2 : j == 1 || j == h - 2 ? 1 : 0, k = 38 * j / (h - 1); unsigned c = RGB(56 - k, 58 - k, 65 - k);
        if (j == 1) c = RGB(92, 96, 106);
        if (STYLE) c = face(j, h);
        if (style == FIELD) c = BOX;
        if (lit) c = ACCENT;
        fill(x + cut, y + j, w - 2 * cut, 1, c);
    }
}

static int width(const struct font *f, const char *s) { int n = 0; while (*s) n += step(f, *s++); return n; }

static void middle(const struct font *f, int x, int y, int w, int h, const char *s, unsigned ink)
{
    if (f == &text && width(f, s) > w - 6) f = &narrow;
    if (f == &narrow && width(f, s) > w + 8) f = &small;      /* a key is a little wider than its word */
    x += (w - width(f, s) + 1) >> 1; y += (h - f->capital) >> 1;
    while (*s) x += letter(f, x, y, *s++, ink);
}

/* the name on a tile of the menu's parts, never wider than the tile: in two lines if it is long */
static void name(int x, int y, int w, int h, const char *s, unsigned ink)
{
    int cut = 0, n = 0; char a[16];
    if (width(&narrow, s) <= w - 4) { middle(&text, x, y, w, h, s, ink); return; }
    for (; s[n]; n++) if (s[n] == ' ') cut = n;
    if (!cut) { middle(&small, x, y, w, h, s, ink); return; }
    for (int i = 0; i < cut; i++) a[i] = s[i];
    a[cut] = 0; middle(&small, x, y + 4, w, 14, a, ink); middle(&small, x, y + h - 18, w, 14, s + cut + 1, ink);
}

/* A picture with a ground of its own colour, put on what is there: the more a point differs from that (g), the more of it is drawn */
static void on_ground(int x, int y, const struct picture *p, unsigned g)
{
    const u16 *pal = p->format ? PALETTE(p->format) : 0; int n = 0;
#define POINT(i) (pal ? pal[p->data[i]] : ((const u16 *)p->data)[i])
    int a[3] = { g >> 11, g >> 6 & 31, g & 31 };
    for (int j = 0; j < p->h; j++) for (int i = 0; i < p->w; i++, n++) {
        unsigned c = POINT(n);
        if (c == g || y + j >= 240 || x + i >= 320) continue;
        u16 *to = SCREEN + 320 * (y + j) + x + i; int q[3] = { c >> 11, c >> 6 & 31, c & 31 }, u[3] = { *to >> 11, *to >> 6 & 31, *to & 31 }, most = 0;
        for (int k = 0; k < 3; k++) { int d = q[k] > a[k] ? (q[k] - a[k]) * 32 / (31 - a[k]) : a[k] ? (a[k] - q[k]) * 32 / a[k] : 0; if (d > most) most = d; }
        for (int k = 0; k < 3; k++) { q[k] += (u[k] - a[k]) * (32 - most) / 32; q[k] = q[k] < 0 ? 0 : q[k] > 31 ? 31 : q[k]; }
        *to = q[0] << 11 | q[1] << 6 | q[2];
    }
}

int part(int x, int y, const struct picture *p)          /* one of Yaesu's pictures; 0: not ours */
{
    int a = 0, b = PARTS - 1, k = ((u32)p - FIRST) >> 2;
    if ((u32)p < FIRST) return 0;
    if ((u32)p >= LEDS && (u32)p < LEDS + 150) { fill(x & 0xFFFF, y & 0xFFFF, p->w, p->h, (u32)p - LEDS >= 105 ? HIGH : INK); return 1; }
    if (k > 0xFFFF) return 0;
    while (a < b) { int m = (a + b) >> 1; if (parts[m].at < k) a = m + 1; else b = m; }
    x &= 0xFFFF; y &= 0xFFFF;
    if (parts[a].at != k) {                              /* the small frequency at the screen's edge: three rows down.  Those pages paint their whole head each time */
        if (p->w == 32 && p->h == 31 && !y) fill(x, 3, 32, 31, 0); else if (p->w != 6 || p->h != 6 || y < 25 || y > 26) return 0;
        on_ground(x, y + 3, p, 0); return 1;
    }
    int w = p->w, h = p->h, style = parts[a].style;
    if (style <= KEY_LIT || style == FIELD || style == FIELD_LIT) { key(x, y, w, h, style); return 1; }
    if (style == ROW) { fill(x, y, w, h, 0); fill(x, y + h - 1, w, 1, LINE); return 1; }
    if (style <= FLAT_LIT) { fill(x, y, w, style == ROW_LIT ? h - 1 : h, ACCENT); return 1; }
    if (style == METER) { fill(x, y, w, h, 0); for (int i = 0; i < 10; i++) fill(x + 7 + 15 * i, y + 8, LED_W, LED_H, UNLIT); return 1; }
    if (style == GROUND) { on_ground(x, y, p, grounds[parts[a].word]); return 1; }
    const char *s = words[parts[a].word];
    if (style >= TILE && style <= TILE_DIM) { fill(x, y, w, h, 0); key(x + 1, y + 1, w - 2, h - 2, style == TILE_LIT ? KEY_LIT : KEY); name(x + 1, y + 1, w - 2, h - 2, s, style == TILE ? INK : style == TILE_LIT ? 0 : DIM); return 1; }
    if (style >= MODE) { fill(x, y, w, h, 0); key(x, y + ((h - 19) >> 1), w - 2, 19, KEY); middle(&small, x, y + ((h - 19) >> 1), w - 2, 19, s, style == MODE ? INK : DIM); return 1; }
    middle(s[1] ? &text : &digit, x, y, w, h, s, style == WORD ? INK : style == WORD_LIT ? 0 : DIM);
    return 1;
}

/* r: the caller's r1-r4, his return address, what he put on the stack.  kind 0 bytes, 1 u16; coloured: +2 */
#define AT(i) (kind & 4 ? codes[s[i]].c : kind & 1 ? ((const u16 *)s)[i] : s[i])
int line(int kind, const u32 *r)
{
    u32 from = r[4]; int how = 0, x = r[0] & 0xFFFF, y = (r[1] & 0xFFFF) + 5, n = r[5] & 255; const u8 *s = (const u8 *)r[6];
    u32 how_big = r[7];
    if (kind == 6) { n = r[3] & 255; s = (const u8 *)r[5]; how_big = r[6]; }       /* his own numbers in a colour: the count is in r4 */
    if ((how_big & 255) != 1 || (r[2] & 255) > 9 || x >= 320) return 0;
    for (int i = 0; lines[i].from; i++) if (lines[i].from == from) how = lines[i].how;
    if (!how && (from < TYPING || from >= TYPING_END)) {      /* any other line with a word in it, but not where a cursor walks over the cells */
        int k = 0; how = FIGURES;
        for (int i = 0; i < n && AT(i); i++) { int c = AT(i); if ((c | 32) >= 'a' && (c | 32) <= 'z') how = n > 2 ? LEFT : 0; else if (c >= '0' && c <= '9') k++; if (!how) break; }
        if (how == FIGURES && !k) how = 0;
    }
    if (!how) {
#ifdef LOG
        u32 *l = (u32 *)0x0B000010 + 20 * *(u32 *)0x0B000000; *(u32 *)0x0B000000 += 1; l[0] = kind; l[1] = from; l[2] = x; l[3] = y; l[4] = r[2]; l[5] = n; l[6] = r[7];
        for (int i = 0; i < 24; i++) ((u16 *)(l + 7))[i] = i < n ? kind & 4 ? codes[s[i]].c : kind & 1 ? ((const u16 *)s)[i] : s[i] : 0;
#endif
        return 0;
    }
    int last = 0, w = 0, first = -1, wide = 1, named = 0;
    for (int i = 0; i < n; i++) {
        int c = AT(i);
        if (!c) break;
        if (c == 255) c = ' ';
        if (c > '~' || c < ' ') return 0;
        if (c != ' ') { last = i + 1; if (first < 0) first = i; }
    }
    if (!last) return 1;
    unsigned ink = kind & 2 ? how_big >> 16 : INK; const struct font *f = &text;
    if (SCREEN[320 * (y - 4) + x] == ACCENT) ink = ink == DIM ? FADED : 0;
    for (int i = first; i < last; i++) w += step(f, AT(i));
    if (how == FIGURES) wide = 0;                        /* each in the middle of his cell */
    else if (how == LEFT ? w > (last - first) * 14 + (n > 3 ? 8 : 2) : x + first * 14 + w > (how == ROW_NAME ? 294 : 312)) { f = &narrow; w = 0; for (int i = first; i < last; i++) w += step(f, AT(i)); }      /* no wider than Yaesu's, or than the row up to its > */
    x += how == MIDDLE ? ((first + last) * 14 - w) >> 1 : first * 14;
    for (int i = first; i < last; i++) {
        int c = AT(i), own = step(f, c), at = wide ? x : x + ((14 - own + 1) >> 1);
        letter(f, at, y, c, ink);
        if (c == '0' && named) fill(at + (own >> 1) - 1, y + 7, 2, 4, ink);      /* a call's zero is no O */
        named = (c | 32) >= 'a' && (c | 32) <= 'z' ? 1 : c >= '0' && c <= '9' ? named : 0;
        x += wide ? own : 14;
    }
    return 1;
}

/* one of Yaesu's large letters, 12 and up; 0: his own way */
int large(int x, int y, int f, int c)
{
    if (f < 12 || f > 64 || c < 33 || (c > 126 && c < 240) || c > 253) return 0;
    const struct picture *p = faces[f - 12][c < 240 ? c - 31 : c - 240 + 97];
    if (!p) return 0;
    u32 bit = f < 32 ? 1u << f : 0; const struct font *t = &text; int w = p->w, h = p->h; char s[2] = { c, 0 }; unsigned ink = INK;
    if (c < 240 && (bit & UPRIGHT || f == 33 || f == 38 || f == 39 || f == 40 || f == 54 || f == 55)) {
        if (h == 20) t = &narrow; else if (h < 20) t = &small;
        else if ((f == 38 || f == 39) && digit.c[c - 33].w) t = &digit;
        if (f == 21 || f == 31 || f == 38) ink = DIM;
        if (SCREEN[320 * (y + 1) + x + 1] == ACCENT) ink = 0;
        if (t->c[c - 33].w > w) t = t == &text ? &narrow : t;
        letter(t, x + ((w - t->c[c - 33].w + 1) >> 1) - t->c[c - 33].x, y + (t == &digit ? 2 : h <= 20 ? 1 : (h >> 1) - 10), *s, ink);
        return 1;
    }
    on_ground(x, y, p, grounds[of_font[f - 12]]);
    return 1;
}

/* Yaesu's raised edge, 3 points wide; inside: he fills it too */
void edge(int x, int y, int w, int h, int inside)
{
    x &= 0xFFFF; y &= 0xFFFF; w &= 0xFFFF; h &= 0xFFFF;
    if (inside & 255) { key(x, y, w, h, KEY); return; }
    fill(x, y, w, 1, LINE); fill(x, y + h - 1, w, 1, LINE); fill(x, y, 1, h, LINE); fill(x + w - 1, y, 1, h, LINE);
}

/* The PMG page: five rows under the strip, a channel each, with TX beside the one PTT sends on and RX beside every one that is heard.
   M: 194 how many, 195 the chosen one, 197 it transmits, 198.. level now, 203.. held for the menu's KEEP BAR FOR, 208.. eight digits each (10: a point, 100: none).  MORE: what mods/pmg.py sends besides, from the body's byte 0x103 on:
   five names of 16, five modes, 0x5A, the volume | 128 just after it was turned, the transmitter's power, the channel he has stopped on or 0 */
#define WINDOW 0x5BFAC
#define MORE ((struct more *)0x7BE00)                    /* RAM that Yaesu neither uses nor clears */
struct more { u8 name[5][16], mode[5], mark, volume, power, open; u32 seen[5]; };
#define SENT ((const volatile u8 *)0xE1EC)
extern int open(int window, int x, int y, int w, int h);
extern void flush(void), strip(void);
extern const struct font big, slim, tiny, mark, tag;
extern const char said[][24];                            /* the modes by Yaesu's numbers, then: */
enum { VOLUME = 8, FULL, TAKE_OUT, REPLACE, REMOVE, CANCEL, WITH };

static void sign(int y, char c, unsigned ground, unsigned ink)
{
    char s[3]; s[0] = c; s[1] = 'X'; s[2] = 0;
    for (int j = 0; j < 17; j++) { int cut = j == 0 || j == 16 ? 2 : j == 1 || j == 15; fill(7 + cut, y + j, 29 - 2 * cut, 1, ground); }
    middle(&tag, 7, y, 29, 17, s, ink);
}

/* these letters' steps are eighths of a point */
static int wide(const struct font *f, const char *s) { return (width(f, s) + 7) >> 3; }

static void say(const struct font *f, int x, int y, const char *s, unsigned ink) { for (x <<= 3; *s; s++) x += letter(f, (x + 4) >> 3, y, *s, ink); }

static int right(int x, int y, const char *s, unsigned ink) { x -= wide(&mark, s); say(&mark, x, y, s, ink); return x; }      /* ends at x.  Returns where it begins */

static void row(int i, int y)
{
    int tx = M[195] == i + 1, sends = tx && M[197] == 1, level = M[198 + i] & 127, held = M[203 + i] & 127, heard = level || MORE->open == i + 1, n = 0, x, named = MORE->mark == 0x5A && MORE->name[i][0], vol = tx && !sends && MORE->volume & 128; char f[12], s[17];
    fill(0, y, 320, 41, 0);
    if (i < 4) fill(0, y + 41, 320, 1, LINE);
    if (i >= M[194]) return;
    for (int k = 0; k < 8 && n < 9; k++) {
        int d = M[208 + 8 * i + k];
        if (d < 10) { if (n == 3) f[n++] = '.'; f[n++] = '0' + d; }
    }
    while (n > 7 && f[n - 1] == '0') n--;
    f[n] = 0;
    for (n = 0; n < 16 && named && MORE->name[i][n]; n++) s[n] = MORE->name[i][n];
    s[n] = 0; const char *t = named ? s : f; const struct font *w = &big;
    if (wide(w, t) > 169) w = &slim;
    if (wide(w, t) > 169) w = &tiny;
    if (tx) sign(heard && !sends ? y + 3 : y + 12, 'T', sends ? RED : ACCENT, sends ? ON_RED : 0);
    if (heard && !sends) sign(tx ? y + 22 : y + 12, 'R', INK, 0);
    unsigned ink = heard || sends ? INK : GREY;
    if (vol) right(313, y + 6, said[VOLUME], INK);
    else { x = right(313, y + 6, said[MORE->mode[i] & 7], ink); if (named) right(x - 8, y + 6, f, ink); }
    fill(216, y + 22, 99, 15, RGB(25, 28, 33));
    if (vol) { fill(220, y + 28, 90, 3, RGB(54, 58, 68)); fill(220, y + 26, (MORE->volume & 127) * 90 / 127, 7, AMBER); }
    else {
        if (sends) level = MORE->power;
        for (int k = 0; k < 10; k++) fill(220 + 9 * k, y + 25, 7, 9, k < level ? k >= 7 ? HIGH : INK : k < held && !sends ? HELD : RGB(54, 58, 68));
    }
    /* the name last: it may be wider than its place, but never over what stands to its right */
    for (x = 44 << 3; *t && x + step(w, *t) < 215 << 3; t++) x += letter(w, (x + 4) >> 3, y + 20 - (w->capital >> 1), *t, INK);
}

static u32 state(int i)                                  /* a number for all that is in a row */
{
    u32 h = 2166136261u;
#define MIX(v) h = (h ^ (u8)(v)) * 16777619u
    MIX(i < M[194]); MIX(M[195] == i + 1 ? 1 + (M[197] == 1) : 0); MIX(M[195] == i + 1 && M[197] == 1 ? MORE->power : 0); MIX(M[195] == i + 1 ? MORE->volume : 0); MIX(M[198 + i] & 127); MIX(M[203 + i] & 127); MIX(MORE->open == i + 1); MIX(MORE->mode[i]); MIX(MORE->mark);
    for (int k = 0; k < 8; k++) MIX(M[208 + 8 * i + k]);
    for (int k = 0; k < 16; k++) MIX(MORE->name[i][k]);
    return h;
}

/* with every message on this page: bit 18 draws its lower part.  Yaesu sets it for some of what a row shows, not for all */
unsigned news(unsigned what)
{
    u8 *to = MORE->name[0];
    for (int i = 0; i < 89; i++) to[i] = SENT[i];
    for (int i = 0; i < 5; i++) if (state(i) != MORE->seen[i]) what |= 1 << 18;
    return what;
}

void pmg(void)                                           /* the whole page, in Yaesu's window */
{
    fill(0, 27, 320, 213, 0);
    for (int i = 0; i < 5; i++) { row(i, 28 + 42 * i); MORE->seen[i] = state(i); }
}

void rows(void)                                          /* the rows that have changed, each in a window of its own */
{
    for (int i = 0; i < 5; i++) {
        u32 h = state(i); int y = 28 + 42 * i;
        if (h == MORE->seen[i] || !(open(WINDOW, 0, y, 320, 41) & 255)) continue;
        row(i, y); flush(); MORE->seen[i] = h;
    }
}

int head(int alone)                                      /* the page's upper part: the strip alone */
{
    if ((alone & 255) == 1 && !(open(WINDOW, 0, 0, 320, 27) & 255)) return 0;
    fill(0, 0, 320, 27, 0); strip();
    return 1;
}

/* The questions, in the window of Yaesu's pop-up 9 (37, 54, 246 x 133).  M: 4 0x51, 5 1 take out, 2 replace, + 16: that key is chosen, 6.. the channel, 22.. the new frequency */
void ask(void)
{
    int two = (M[5] & 15) == 2, yes = M[5] & 16; char s[24];
    fill(37, 54, 246, 133, RGB(92, 96, 106)); fill(38, 55, 244, 131, RGB(38, 42, 50));
    middle(&narrow, 38, two ? 62 : 68, 244, 24, said[two ? FULL : TAKE_OUT], INK);
    int n = 0; for (; n < 16 && M[6 + n]; n++) s[n] = M[6 + n];
    s[n] = 0; middle(&text, 38, two ? 88 : 96, 244, 24, s, ACCENT);
    if (two) { for (n = 0; n < 5; n++) s[n] = said[WITH][n]; for (n = 0; n < 8 && M[22 + n]; n++) s[5 + n] = M[22 + n]; s[5 + n] = 0; middle(&narrow, 38, 114, 244, 24, s, INK); }
    key(47, 147, 109, 29, yes ? KEY_LIT : KEY); middle(&narrow, 47, 147, 109, 29, said[two ? REPLACE : REMOVE], yes ? 0 : INK);
    key(164, 147, 109, 29, yes ? KEY : KEY_LIT); middle(&narrow, 164, 147, 109, 29, said[CANCEL], yes ? INK : 0);
}

/* one of the ten tiles of the function list.  t: Yaesu's record */
void tile(const u8 *t, int i, int chosen)
{
    int x = i & 1 ? 161 : 0, y = 41 * (i >> 1) + 1, own = t[2], n = 10, w = 0, sign = 0; const u16 *s = (const u16 *)(t + 4), *v = (const u16 *)(t + 26);
    fill(x, y, 159, 38, 0);
    if (own & 64) return;
    key(x, y, 159, 38, chosen ? KEY_LIT : KEY);
    unsigned ink = chosen ? own & 1 ? FADED : 0 : own & 1 ? DIM : INK; const struct font *f = &text;
    if (own & 8) {                                       /* a name and its value */
        int m = 5, a = x + 8, all = 0;
        while (m && (v[m - 1] <= ' ' || v[m - 1] == 255)) m--;
        for (int k = 0; k < 5 && s[k]; k++) if (s[k] != ' ') all += step(&text, s[k]);
        for (int k = 0; k < m; k++) all += step(&text, v[k]);
        if (all > 136) f = &narrow;
        for (int k = 0; k < 5 && s[k]; k++) a += letter(f, a, y + 10, s[k], chosen || own & 1 ? ink : GREY);
        for (int k = 0; k < m; k++) w += step(f, v[k]);
        a = x + 151 - w;
        for (int k = 0; k < m; k++) a += letter(f, a, y + 10, v[k], ink);
        return;
    }
    while (n && (s[n - 1] <= ' ' || s[n - 1] == 255)) n--;
    if (n && own & 32) sign = 12;
    for (int k = 0; k < n; k++) w += step(&text, s[k]);
    x += own & 16 ? 8 : (159 - sign - w) >> 1;
    for (int k = 0; k < n; k++) x += letter(&text, x, y + 10, s[k], ink);
    if (sign) letter(&text, (i & 1 ? 161 : 0) + 141, y + 10, '>', ink);
}

#define HOOK(n, c, k, b) __asm__(".global _" #n "\n_" #n ":\n pushm r1-r4\n mov.l #" #k ", r1\n mov.l r0, r2\n bsr.a _line\n cmp #0, r1\n popm r1-r4\n beq 1f\n rts\n1: add #-" #b ", r0, r0\n mov.w r1, " #c "[r0]\n bra.a _" #n "_on\n")
HOOK(str8, 18, 0, 20); HOOK(str16, 18, 1, 20); HOOK(str16l, 22, 1, 24); HOOK(cstr8, 22, 2, 24); HOOK(cstr16, 22, 3, 24);
HOOK(remap8, 18, 4, 20); HOOK(cremap8, 22, 6, 24);
__asm__(".global _blit\n_blit:\n pushm r1-r4\n bsr.a _part\n cmp #0, r1\n popm r1-r4\n beq 1f\n rts\n1: add #-24, r0, r0\n mov.w r1, 22[r0]\n bra.a _blit_on\n"
        ".global _tiles\n_tiles:\n mov.l 28[r0], r1\n movu.b 27[r0], r2\n mov.l #0x5BFBC, r3\n movu.b 200[r3], r3\n cmp r2, r3\n sceq.l r3\n bsr.a _tile\n rtsd #40\n"
        ".global _edges\n_edges:\n movu.b 4[r0], r5\n sub #4, r0\n mov.l r5, [r0]\n bsr.a _edge\n add #4, r0\n rts\n"
        ".global _pmgs\n_pmgs:\n bsr.a _pmg\n rtsd #568\n"
        ".global _heard\n_heard:\n bsr.a _news\n bsr.a _news_on\n rtsd #16\n"
        ".global _nothing\n_nothing:\n rts\n"
        ".global _asked\n_asked:\n mov.l #0x5BFBC, r5\n movu.b 4[r5], r5\n cmp #0x51, r5\n bne 1f\n bsr.a _ask\n rts\n1: add #-12, r0, r0\n mov.w r1, 10[r0]\n mov.w r2, 8[r0]\n bra.a _asked_on\n"
        ".global _large_in\n_large_in:\n movu.w 58[r0], r1\n movu.w 56[r0], r2\n movu.b 55[r0], r3\n movu.w 52[r0], r4\n bsr.a _large\n cmp #0, r1\n beq 1f\n rtsd #60\n1: movu.w 52[r0], r1\n cmp #223, r1\n bra.a _large_on\n");
