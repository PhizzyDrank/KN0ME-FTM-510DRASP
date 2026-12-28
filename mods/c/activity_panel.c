/* Panel (SUB), the activity view: four rows in the lower half of the band scope screen, newest on top (mods/activity.py).  The body sends one row a message (activity.h). */
typedef unsigned char u8; typedef signed char s8; typedef unsigned short u16; typedef unsigned u32;
#include "letters.h"
#include "own.h"
#include "activity.h"
#define VIEW (*(volatile u8 *)0xE16A & 128)              /* from the body (mods/c/body_send.c); the rest of it is the scope's colour */
extern void old_paint(void);
__asm__(".global _old_paint\n_old_paint:\n add #-144, r0, r0\n bra.a _paint_on\n");
#define SENT ((const volatile u8 *)0x5BFBC + 199)        /* Yaesu's screen state: the scope's levels */
#define TOP 149
#define H 91
#define PITCH 22
#define BAR_X 112
#define TALL 16
#define RGB(r, g, b) ((r) >> 3 << 11 | (g) >> 2 << 5 | (b) >> 3)
struct seen { u8 got; struct sent row[ROWS]; u8 on; };  /* on: 0x5D while it is shown */
#define SEEN ((struct seen *)0x7B900)                    /* RAM that Yaesu neither uses nor clears */
extern const struct font letters;
extern const u8 text_code[256];
extern const char kinds[][5], empty[];                   /* mods/activity.py */

static void fill(int x, int y, int w, int h, unsigned c) { for (u16 *p = SCREEN + 320 * y + x; h--; p += 320) for (int i = 0; i < w; i++) p[i] = c; }

static int letter(int x, int y, int c, unsigned colour, int end)
{
    if (c <= ' ' || c > 126) return x + letters.space;
    c -= 33;
    int w = letters.c[c].w, at = x + letters.c[c].x; const u8 *d = letters.dots[c >= 48] + letters.c[c].at;
    if (at >= 0 && at + w <= end) for (int j = letters.c[c].y, e = j + letters.c[c].h; j < e; j++, d += (w + 1) >> 1) for (int i = 0; i < w; i++) half(SCREEN + 320 * (y + j) + at, d, i, colour);
    return x + letters.c[c].step;
}

static unsigned mix(int k, int r, int g, int b, int r2, int g2, int b2, int dim)      /* k of 16 on the way from one to the other, 16ths of the brightness */
{
    r = (r * 16 + (r2 - r) * k) * dim >> 8; g = (g * 16 + (g2 - g) * k) * dim >> 8; b = (b * 16 + (b2 - b) * k) * dim >> 8;
    return RGB(r, g, b);
}

static void draw(const struct sent *m, int k)
{
    int live = m->kind & 16, kind = m->kind & 15, y = TOP + 3 + PITCH * k, x = 6, dim = 15 - 2 * k; unsigned c = live ? 0xFFFF : kind == NAMED ? mix(0, 255, 255, 255, 0, 0, 0, dim) : mix(0, 156, 154, 173, 0, 0, 0, dim);
    if (!kind) return;
    if (kind == NAMED) for (int i = 0; i < LETTERS; i++) x = letter(x, y + 4, text_code[m->name[i]], c, BAR_X - 2);
    else for (const char *t = kinds[kind - 1]; *t; t++) x = letter(x, y + 4, *t, c, BAR_X - 2);
    for (int j = 0; j < TALL; j++) {                     /* from the foot */
        unsigned p = live ? mix(j, 255, 150, 32, 255, 214, 48, 16) : mix(j, 62, 72, 92, 150, 165, 195, dim); u16 *to = SCREEN + 320 * (y + TALL - j) + BAR_X;
        for (int i = 0; i < m->count && i < BARS; i++, to += 4) if (((m->bars[i >> 1] >> (i & 1 ? 4 : 0) & 15) * 14 + 5) / 10 + 2 > j) to[0] = to[1] = to[2] = p;
    }
}

static void show(void)
{
    struct seen *s = SEEN; int k = SENT[0] - 0x50, any = 0;
    if (s->on != 0x5D) { s->on = 0x5D; s->got = 0; for (int i = 0; i < ROWS; i++) s->row[i].kind = 0; }
    if (k >= 0 && k < ROWS && check(SENT) == SENT[60]) { for (int i = 0; i < 61; i++) ((u8 *)&s->row[k])[i] = SENT[i]; s->got |= 1 << k; }      /* else the levels of the picture before */
    fill(0, TOP, 320, H, 0); fill(0, TOP, 320, 1, RGB(45, 48, 56));
    for (int i = 0; i < ROWS; i++) { draw(&s->row[i], i); any |= s->row[i].kind; }
    if (s->got == (1 << ROWS) - 1 && !any) { int x = 90; for (const char *t = empty; *t; t++) x = letter(x, TOP + 40, *t, RGB(156, 154, 173), 320); }
}

/* in the place of Yaesu's painter of the scope */
void paint(void) { if (VIEW) show(); else { SEEN->on = 0; old_paint(); } }
