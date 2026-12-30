/* Panel (SUB): the looks of the menu's STYLE (mods/style.py).  Yaesu paints into a picture of the whole screen in external RAM, which always is what the display shows, and copies the
   rows that have changed to the display.  Here, before a copy, those rows are written once more in the look's colours into a second picture behind all that he uses, and that is copied.
   The first stays in DARK's colours: painters that read back what is there see what they always saw, and a change of the look needs no painting, only one copy of everything. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned u32;
#include "style.h"
struct window { u8 state, number; u16 x, y, w, h, spare; const u16 *from; };
#define JOB ((struct window *)0x5BF94)                   /* what is to be copied now */
#define HIS ((const u16 *)0x704B000)
#define OURS ((u16 *)0x70C0000)                          /* his end at 0x70BB800; the room for a second picture right behind the first gets five rows of the function list, which he paints below the screen's edge */
#define HALF 0x40000                                     /* 512 KB, in points */
#define LAST (*(volatile u32 *)0x7BF00)                  /* the look of what is on the display; RAM that Yaesu neither uses nor clears */
#define KNOWN ((u32 *)0x7C000)                           /* colours already worked out: the old one above, the new one below */
#define COUNT 1024
#define PLACE(c) (((c) ^ (c) >> 7) & (COUNT - 1))
extern void start(struct window *);
extern const u8 levels[STOPS];                           /* the brightness of DARK's greys, upwards */
extern const u8 looks[][STOPS + 16][3];                  /* for each look what they become; what stands for the accent; the rows of a key, 1-15 */

static int clip(int v) { return v < 0 ? 0 : v > 256 ? 256 : v; }

static unsigned turned(unsigned v)
{
    const u8 (*t)[3] = looks[STYLE - 1]; int c[3], o[3], most, least, i, w;
    unsigned n = (v >> 11) << 3 | (v >> 5 & 63) << 1 | (v & 31);
    if (v && !(v & ~0x0861)) { for (i = 0; i < 3; i++) o[i] = t[STOPS + n][i]; goto done; }      /* a key's row */
    c[0] = (v >> 11) * 255 / 31; c[1] = (v >> 5 & 63) * 255 / 63; c[2] = (v & 31) * 255 / 31;
    most = least = c[0]; for (i = 1; i < 3; i++) { if (c[i] > most) most = c[i]; if (c[i] < least) least = c[i]; }
    for (i = 1; i < STOPS - 1 && most > levels[i]; i++);
    for (int k = 0; k < 3; k++) { int m = most > levels[i] ? levels[i] : most; o[k] = t[i - 1][k] + (t[i][k] - t[i - 1][k]) * (m - levels[i - 1]) / (levels[i] - levels[i - 1]); }
    if (!most) goto done;
    if (LIGHT && c[2] < 9 && most > 16 && (v == 0xFE00 || most < 248)) {      /* the accent, with black letters: a deep colour with pale ones */
        int d = c[1] - c[0] * 193 / 256;
        if (d > -7 && d < 7) { for (i = 0; i < 3; i++) o[i] = 252 + (t[STOPS][i] - 252) * most / 255; goto done; }
    }
    w = clip((most - 36) * 4) * clip(((most - least) * 256 / most - 31) * 10 / 3) >> 8;      /* how much of a colour it is */
    if (w && LIGHT) {                                    /* as strong a one, dark enough to be read on a pale page */
        int p[3], y, k = 0, s = most * 5 / 4; if (s > 255) s = 255;
        for (i = 0; i < 3; i++) p[i] = c[i] * 255 / most;
        y = (54 * p[0] * p[0] + 183 * p[1] * p[1] + 19 * p[2] * p[2]) / 65025; if (y < 1) y = 1;
        y = 1929380 / y; while (k < 256 && k * k < y) k++;
        for (i = 0; i < 3; i++) c[i] = (t[0][i] * (255 - s) + (p[i] * k >> 8) * s) / 255;
    }
    for (i = 0; i < 3; i++) o[i] += (c[i] - o[i]) * w / 256;
done:
    return (o[0] * 31 + 127) / 255 << 11 | (o[1] * 63 + 127) / 255 << 5 | (o[2] * 31 + 127) / 255;
}

/* Is there memory for the second picture?  His own use of 0x7096000 speaks for 1 MB; in a chip of half of that ours would be the same bytes as his */
static int room(void)
{
    volatile u16 *a = OURS, *b = OURS - HALF; u16 was = *b; int ok;
    *a = ~was; ok = *b == was && *a == (u16)~was;
    if (*b != was) *b = was;
    return ok;
}

void show(void)
{
    struct window *j = JOB; unsigned look = STYLE;
    if (look > LOOKS || (look && !room())) look = 0;
    if (j->from == HIS) {
        if (LAST != (0x51A70000 | look)) {
            LAST = 0x51A70000 | look; j->x = j->y = 0; j->w = 320; j->h = 240;
            for (int i = 0; i < COUNT; i++) KNOWN[i] = 0;
            if (look) KNOWN[0] = turned(0);              /* the only one that an empty place could be taken for */
        }
        if (look) {
            unsigned last = 0x10000, now = 0;
            for (int y = 0; y < j->h; y++) {
                const u16 *p = HIS + 320 * (j->y + y) + j->x; u16 *to = OURS + 320 * (j->y + y) + j->x;
                for (int n = j->w; n--; ) {
                    unsigned c = *p++;
                    if (c != last) {
                        u32 *k = KNOWN + PLACE(c), v = *k;
                        if (v >> 16 != c) *k = v = c << 16 | turned(c);
                        last = c; now = v;
                    }
                    *to++ = now;
                }
            }
            j->from = OURS;
        }
    }
    start(j);
}
