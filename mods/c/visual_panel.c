/* Panel (SUB): pictures of the received sound in the place of the band scope, after the FTX-1's (mods/visual.py): BARS, LINE, MIRROR, WAVE.
   The samples are those samples_panel.c keeps, 16,000 a second.  Received sound is on that input only while the panel's P21 is high (byte 0xE191, bit 3); the body asks for that while a
   picture is open (body_send.c, route).  Without it, while transmitting, and with the squelch shut, the pictures lie still. */
typedef unsigned char u8; typedef signed char s8; typedef unsigned short u16; typedef unsigned u32; typedef short s16;
#define NO_LETTERS
#include "letters.h"
#include "visual.h"
#define FAST __attribute__((optimize("O2")))
#define SAMPLES (*(volatile u32 *)0x78004)               /* samples_panel.c: how many there have been, and the last 1024 */
#define RING ((const volatile s16 *)0x78014)
#define STATE ((const volatile u8 *)0x5BFBC)             /* Yaesu's screen state: +2 bit 0 band scope, +3 which screen */
#define PAGE ((const volatile u8 *)0x5BFFF)              /* the body's message as his page keeps it: +1 bit 1 which receiver is on top, +1 + receiver what its RX/TX lamp says */
#define SOUND (*(volatile u8 *)0xE191 & 8)
#define TOP 149
#define H 91
#define CELLS 160                                        /* of 31.25 Hz; shown are those from the third on, */
#define SHOWN 108                                        /* to 3.4 kHz: above it FM and C4FM carry next to nothing */
#define STEP 457                                         /* samples from one picture to the next: 35 a second, every second refresh of the display */
#define MARK 0x56495331
#define INK 0xFFFF
#define LINE 0x2987                                      /* the dividing line, as mods/mainscreen.py's */
enum { BARS = 1, WAVEFORM_LINE, MIRROR, WAVE };
struct own { u32 mark, drawn, line, quiet, took, rounds; int peak; u8 last, colour, screen; s16 re[512], im[512]; u8 bar[CELLS]; u16 ramp[64], mist; };
#define OWN ((struct own *)0x78820)                      /* behind the ring: RAM that Yaesu neither uses nor clears; ends before level_panel.c's */
extern const s16 sine[];                                 /* 512 a turn and a quarter more, 8192 = 1 */
extern const u16 shades[][TALL + 1];                     /* the band scope's colours (mods/scopemenu.py), weak to strong */
extern void old_paint(void), old_loop(void), mark(u32 bits);
struct area { int x, y, w, h; };
#define WAITING (*(volatile u32 *)0x5BFA4 | *(volatile u32 *)0x5BFA8 | *(volatile u8 *)0xE368 | *(volatile u8 *)0x5BF94)      /* something to be painted, or on its way to the display */
#define REST 128                                         /* 8 ms */

static void fill(int x, int y, int w, int h, unsigned c) { for (u16 *p = SCREEN + 320 * y + x; h-- > 0; p += 320) for (int i = 0; i < w; i++) p[i] = c; }

static void colours(void)
{
    struct own *o = OWN; int c = SCOPE_SHADE; const u16 *his = *(const u16 **)0xFFF01F48;      /* BLUE: Yaesu's own bar of 54 points */
    o->colour = c; o->mist = 0;
    for (int i = 0; i < 64; i++) {
        u16 v = c < 2 || c > SCOPES ? his[53 - i * 53 / 63] : shades[c - 2][i * TALL / 63]; o->ramp[i] = v;
    }
    dot(&o->mist, 18, o->ramp[60]);
}

/* the newest n samples, their mean taken off */
static void take(s16 *to, int n)
{
    int sum = 0, lamp = PAGE[1 + (PAGE[1] & 2 ? 1 : 2)] & 15; u32 end = SAMPLES;
    if (!SOUND || !lamp || lamp == 2) { while (n--) *to++ = 0; return; }
    for (int i = 0; i < n; i++) sum += to[i] = RING[(end - n + 1 + i) & 1023];
    sum /= n;
    for (int i = 0; i < n; i++) to[i] -= sum;
}

/* 512 points, whole numbers: 13 bits in, halved in every other step */
FAST static void spectrum(void)
{
    struct own *o = OWN; s16 *re = o->re, *im = o->im; int i, j, k, n;
    take(im, 512);
    for (i = 0; i < 512; i++) {
        for (j = 0, k = i, n = 9; n--; k >>= 1) j = j << 1 | (k & 1);
        re[j] = im[i] * (8192 - sine[i + 128]) >> 13;    /* Hann */
    }
    for (i = 0; i < 512; i++) im[i] = 0;
    for (n = 1, k = 256; n < 512; n <<= 1, k >>= 1)
        for (j = 0; j < n; j++) {
            int c = sine[j * k + 128], s = -sine[j * k];
            for (i = j; i < 512; i += 2 * n) {
                int a = re[i + n], b = im[i + n], x = (a * c - b * s) >> 13, y = (a * s + b * c) >> 13, d = k & 0x155 ? 1 : 0;
                a = re[i]; b = im[i];
                re[i] = (a + x) >> d; im[i] = (b + y) >> d; re[i + n] = (a - x) >> d; im[i + n] = (b - y) >> d;
            }
        }
    for (i = 0; i < CELLS; i++) {                        /* 8 a doubling of the power, 2.7 a dB */
        u32 p = re[i + 1] * re[i + 1] + im[i + 1] * im[i + 1]; int h = 0;
        while (p >= 16) { p >>= 1; h += 8; }
        h += (int)p - 40; if (h < 0) h = 0;
        j = o->bar[i] > 5 ? o->bar[i] - 5 : 0;           /* falls slowly */
        o->bar[i] = h > 127 ? 127 : h > j ? h : j;
    }
}

static int strongest(int first, int n) { int m = 0; for (const u8 *b = OWN->bar + first; n--; b++) if (*b > m) m = *b; return m; }

/* a bar of h points on the row `foot`, coloured by height; tall: what the whole ramp stands for */
FAST static void bar(int x, int foot, int w, int h, int tall)
{
    u16 *p = SCREEN + 320 * (foot - 1) + x; const u16 *r = OWN->ramp; int step = 63 * 256 / tall;
    for (int k = 0; h-- > 0; p -= 320, k += step) { unsigned c = r[k >> 8]; for (int i = 0; i < w; i++) p[i] = c; }
}

/* column x from a to b, in 1/16 points, with soft ends */
static void strand(int x, int y0, int a, int b, unsigned c)
{
    u16 *p = SCREEN + 320 * (y0 + (a >> 4)) + x;
    for (int t = a & ~15; t < b; t += 16, p += 320) { int from = a > t ? a : t, to = b < t + 16 ? b : t + 16; dot(p, (to - from) * 4, c); }
}

/* a line through y[], 1/16 points below y0: in each column from half way to the neighbour on the left to half way to the one on the right, and 0.8 points to either side */
static void trace(int x, int y0, const s16 *y, int n, unsigned c)
{
    for (int i = 0; i < n; i++) {
        int a = (y[i] + y[i ? i - 1 : 0]) / 2, b = (y[i] + y[i < n - 1 ? i + 1 : i]) / 2, t;
        if (a > b) { t = a; a = b; b = t; }
        if (y[i] < a) a = y[i];
        if (y[i] > b) b = y[i];
        a -= 13; strand(x + i, y0, a < 0 ? 0 : a, b + 13, c);
    }
}

/* the spectrum at column i of n, 16 times as fine; `cells` of them from the third on */
static int smooth(int i, int n, int cells)
{
    int at = i * (cells - 1) * 16 / (n - 1), k = 2 + (at >> 4), f = at & 15; const u8 *b = OWN->bar;
    int l = b[k - 1] + 2 * b[k] + b[k + 1], r = b[k] + 2 * b[k + 1] + b[k + 2];
    return (l * (16 - f) + r * f) >> 2;
}

/* o->bar and, for WAVE, o->re are filled.  small: the menu's sample */
static void picture(int kind, int x, int top, int w, int h, int small)
{
    struct own *o = OWN; struct area a; a.x = x; a.y = top; a.w = w; a.h = h; int foot, mid, i, n; s16 *y = o->im; const u16 *r = o->ramp;
    foot = a.y + a.h - 2; mid = a.y + a.h / 2;
    if (kind == BARS || kind == WAVEFORM_LINE) fill(a.x, foot, a.w, small ? 1 : 2, INK);
    if (kind == BARS) {
        w = small ? 3 : 5; int step = small ? 4 : 7; n = (a.w + step - w) / step;
        for (i = 0; i < n; i++) bar(a.x + i * step, foot, w, 1 + strongest(2 + i * SHOWN / n, small ? 5 : 3) * (a.h - 4) / 127, a.h);
    } else if (kind == WAVEFORM_LINE) {
        for (i = 0; i < a.w; i++) {
            int h = smooth(i, a.w, SHOWN) * (a.h - 6) / 127; unsigned c = o->mist; y[i] = (a.h - 4) * 16 - h;
            fill(a.x + i, a.y + (y[i] >> 4), 1, foot - a.y - (y[i] >> 4), c);
        }
        trace(a.x, a.y, y, a.w, r[60]);
    } else if (kind == MIRROR) {
        w = small ? 2 : 3; int step = small ? 4 : 5; n = (a.w + step - w) / step;
        for (i = 0; i < n; i++) { int h = 1 + strongest(2 + i * SHOWN / n, small ? 5 : 2) * (a.h / 2 - 2) / 127; fill(a.x + i * step, mid - h, w, 2 * h, r[44]); }
    } else if (kind == WAVE) {
        fill(a.x, mid, a.w, 1, 0x52AA);
        for (i = 0; i < a.w; i++) y[i] = a.h * 8 + 8 - o->re[i] * (a.h * 8 - 32) / o->peak;
        trace(a.x, a.y, y, a.w, r[50]);
    }
}

static void begin(int kind)
{
    struct own *o = OWN; o->mark = MARK; o->last = kind; o->peak = 60; o->line = SAMPLES - STEP;
    for (int i = 0; i < CELLS; i++) o->bar[i] = 0;
    colours();
}

static void listen(int kind)
{
    struct own *o = OWN; s16 *v = o->re; int from = 0, top = 60, x;
    if (kind != WAVE) { spectrum(); return; }
    take(o->im, 512);
    for (x = 1; x < 512 - 304; x++) if (o->im[x - 1] < 0 && o->im[x] >= 0) { from = x; break; }      /* begins at a rising edge: the picture stands still */
    for (x = 0; x < 304; x++) { int a = v[x] = o->im[from + x]; if (a < 0) a = -a; if (a > top) top = a; }
    x = o->peak - (o->peak >> 4); o->peak = top > x ? top : x;              /* fills the height; quieter only slowly */
}

/* in the place of Yaesu's painter of the scope, before mods/activity.py's */
void paint(void)
{
    struct own *o = OWN; int kind = PICTURE; u32 now = SAMPLES;
    o->screen = STATE[3];
    if (!kind || kind > WAVE) { o->last = kind; o->mark = MARK; old_paint(); return; }
    if (o->mark != MARK || o->last != kind) begin(kind);
    if (o->colour != SCOPE_SHADE) colours();
    if (now - o->line >= STEP / 2) { o->line = now; listen(kind); }        /* Yaesu himself asks at every new strength of a channel */
    fill(0, TOP, 320, H, 0); fill(0, TOP, 320, 1, LINE);
    picture(kind, 8, TOP + 4, 304, H - 7, 0);
}

/* once a round of the panel's main loop: ask for the scope's own redraw, at most 35 times a second and only while it is on the screen.
   Yaesu takes over what the body has sent (frequency, meters) only in a round that finds nothing waiting to be painted.  So the next picture is asked for after a rest that begins when everything
   is painted and copied, and is half as long as that took, and never less than four such rounds: by the clock alone, a panel that needs longer than STEP for a picture never came to anything else (real radio, 2026-12-29). */
void loop(void)
{
    struct own *o = OWN; int kind = PICTURE; u32 now = SAMPLES;
    if (o->mark == MARK && STATE[2] & 1 && STATE[3] == o->screen) {
        if (kind != o->last) mark(1 << 18);
        else if (kind && kind <= WAVE) {
            if (WAITING) { o->quiet = now; o->took = now - o->drawn; o->rounds = 0; }
            else if (++o->rounds > 4 && now - o->drawn >= STEP && now - o->quiet >= REST && now - o->quiet >= (o->took < 16000 ? o->took : 16000) / 2) { o->drawn = o->quiet = now; o->rounds = 0; mark(1 << 18); }
        }
    }
    old_loop();
}

/* the menu's sample beside the explanation (help_panel.c): a made-up voice */
void sample(int kind)
{
    struct own *o = OWN;
    begin(0);
    for (int i = 0; i < CELLS; i++) { int a = 100 - 6 * (i > 18 ? i - 18 : 18 - i), b = 84 - 3 * (i > 66 ? i - 66 : 66 - i), v = a > b ? a : b; v = (v < 14 ? 14 : v) + (sine[i * 77 & 511] >> 10); o->bar[i] = v; }
    o->peak = 8192; for (int i = 0; i < 84; i++) o->re[i] = (sine[i * 23 & 511] >> 1) + (sine[i * 61 & 511] * (i % 42) >> 7);
    picture(kind, 233, 165, 84, 36, 1);
}
