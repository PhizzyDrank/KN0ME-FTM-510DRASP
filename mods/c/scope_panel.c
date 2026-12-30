/* Panel (SUB): the band scope's bars in the colours chosen in the menu (mods/scopemenu.py).  Yaesu draws each as a picture one point wide, one picture for each height; the ones that mark
   the channel in use are yellow and stay his.  A shade belongs to a height above the foot. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned u32;
#include "visual.h"
#define COLOUR SCOPE_SHADE                               /* from the body: 0 Yaesu's, else the colour + 1 */
#define TARGET (*(u16 *volatile *)0x5BFB8)               /* the picture being built, 320x240, while a painter runs */
struct picture { u16 w, h; const void *points; u8 format, spare[3]; };
extern const u16 shades[][TALL + 1];                     /* by height, weak to strong */
extern void old_bar(int x, int y, const struct picture *, int through);

void bar(int x, int y, const struct picture *p, int through)
{
    u32 a = (u32)p; int c = COLOUR;
    if (c < 2 || c > SCOPES || !p || !((a >= 0xFFF01EF0 && a <= 0xFFF01F5C) || (a >= 0xFFF01FE0 && a <= 0xFFF0204C)) || x < 0 || x >= 320 || y < 0 || y + p->h > 240) { old_bar(x, y, p, through); return; }
    const u16 *s = shades[c - 2]; u16 *to = TARGET + 320 * y + x;
    for (int up = p->h; up--; to += 320) *to = s[up > TALL ? TALL : up];
}

/* With memories the one in use is not always in the middle (mods/scopewindow.py).  His background has the red mark there, 19 points wide at the top, with a line down to the foot: moved, and
   the grid, which repeats every 54 points, put back in its place. */
#define STATE ((const volatile u8 *)0x5BFBC)             /* his screen state: from 199 the levels, 260 how wide the bars are (2, 3 = memories) */
#define MIDDLE 159
extern void old_back(int x, int y, int w, int h);
int place(void) { int m = STATE[199] - 0x60; return (STATE[260] & 254) == 2 && m >= 20 && m <= 40 ? m : 30; }

void back(int x, int y, int w, int h)
{
    int p = place(), to = MIDDLE + (p - 30) * (STATE[260] == 2 ? 15 : 29); u16 *row = TARGET + 320 * 149, red;
    old_back(x, y, w, h); red = row[MIDDLE];
    if (p == 30) return;
    for (int down = 0; down < 88; down++, row += 320) {
        int half = down < 9 ? 9 - down : 0;
        for (int i = MIDDLE - 9; i <= MIDDLE + 9; i++) row[i] = row[i + 54];
        for (int i = to - half; i <= to + half; i++) if (i >= 0 && i < 320) row[i] = red;
    }
}
/* in the place of movu.b 123[r0], r1 and cmp #30, r1: which bar is the yellow one.  r14 and r2 are free there */
__asm__(".global _used\n_used: bsr.a _place\n mov.l r1, r14\n movu.b 127[r0], r1\n cmp r14, r1\n rts\n");
