/* Panel (SUB): the glyphs, filled from outlines at the size they are shown (outline.h): the one chosen in the radio on the start-up screen and in the top strip, a caller's before the callsign. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned u32;
#include "outline.h"
#define GLYPH (*(volatile u8 *)0xE169 >> 1)              /* the body sends it; bit 0 is mods/bigname.py's */
#define TARGET (*(u16 *volatile *)0x5BFB8)               /* the picture being built, 320x240 */
#define SCREEN (*(u16 *volatile *)(*(u32 *)0x5C210 + 12))
#define W 320
#define POINT 2048                                       /* scale: a unit of the drawing, 32 steps, is one point */
extern const struct art { const u8 *shape; u16 wide, spare; } arts[];    /* wide: units; all are 19 high */
extern void blit(int x, int y, const void *header, int);

/* white over g; k 0-64 */
static u16 over(u16 g, int k)
{
    int r = g >> 11, v = g >> 5 & 63, b = g & 31;
    return (r + (((31 - r) * k + 32) >> 6)) << 11 | (v + (((63 - v) * k + 32) >> 6)) << 5 | (b + (((31 - b) * k + 32) >> 6));
}

struct place { u16 *to; int w, room; };                  /* room: rows to the foot of the screen */
static void mixed(void *own, int y, const u8 *k) { struct place *p = own; u16 *t = p->to + W * y; if (y < p->room) for (int i = 0; i < p->w; i++) if (k[i]) t[i] = over(t[i], k[i]); }
static void on_black(void *own, int y, const u8 *k) { struct place *p = own; u16 *t = p->to + W * y; for (int i = 0; i < p->w; i++) t[i] = over(0, k[i]); }

/* instead of Yaesu's 320 single columns: the first, copied along, and the glyph */
void strip(int x, int y, const void *header, int t)
{
    int g = GLYPH;
    blit(x, y, header, t);
    for (int r = 0; r < 22; r++) { u16 *p = TARGET + W * r, c = *p; for (int i = W; i--;) *p++ = c; }
    if (!g || g >= GLYPHS) return;
    const struct art *a = arts + g - 1; struct place p = {TARGET + W + PLACE - a->wide / 2, a->wide, 19};
    outline(a->shape, POINT, POINT, 0, 0, a->wide, 19, mixed, &p);
}

/* the start-up screen's logo, six points a unit */
void logo(int x, int y, const void *header, int t)
{
    int g = GLYPH;
    if (!g || g >= GLYPHS) { blit(x, y, header, t); return; }
    const struct art *a = arts + g - 1; int w = 6 * a->wide; struct place p = {TARGET + W * 8 + (W - w) / 2, w, 114};
    outline(a->shape, 6 * POINT, 6 * POINT, 0, 0, w, 114, on_black, &p);
}

/* on a call: ROWS high, or WIDE wide and less high */
static int call_width(int g) { int w = (arts[g - 1].wide * ROWS * 2 + 19) / 38; return w > WIDE ? WIDE : w; }

void on_call(int x, int y, int g)
{
    const struct art *a = arts + g - 1; int w = call_width(g), h = a->wide * ROWS > 19 * WIDE ? (19 * WIDE * 2 + a->wide) / (2 * a->wide) : ROWS;
    x &= 0xFFFF; y &= 0xFFFF;
    if (x + w > W || y >= 240) return;
    y += (ROWS - h) / 2; struct place p = {SCREEN + W * y + x, w, 240 - y};
    outline(a->shape, w * POINT / a->wide, h * POINT / 19, 0, 0, w, h, mixed, &p);
}

/* in the setup menu, beside the explanation of MY GLYPH: the one that is chosen, two points a unit (mods/c/help_panel.c) */
void preview(int g)
{
    const struct art *a = arts + g - 1; int w = 2 * a->wide; struct place p = {SCREEN + W * 163 + 278 - a->wide, w, 38};
    outline(a->shape, 2 * POINT, 2 * POINT, 0, 0, w, 38, on_black, &p);
}
int call_step(int g) { return call_width(g) + 4; }

/* before Yaesu's routines for one character of the panel's text table: draw it (x, y, font, character), how wide is it (font, character).  The glyphs are U+E001 up */
#define TEXT_(x) #x
#define TEXT(x) TEXT_(x)
#define IF_GLYPH(r) " add #-57344, " r ", r14\n cmp #0, r14\n beq 1f\n cmp #" TEXT(GLYPHS) " - 1, r14\n bgtu 1f\n"
__asm__(".global _drawn\n_drawn:\n" IF_GLYPH("r4") " mov.l r14, r3\n bra.a _on_call\n"
#ifdef SHARP                                             /* mods/sharp.py has the rest */
        "1: bra.a _white\n"
#else
        "1: add #-60, r0, r0\n mov.w r1, 58[r0]\n bra.a _letter_on\n"
#endif
        ".global _measured\n_measured:\n" IF_GLYPH("r2") " mov.l r14, r1\n bra.a _call_step\n"
        "1: sub #12, r0\n mov.b r1, 11[r0]\n bra.a _width_on\n");
