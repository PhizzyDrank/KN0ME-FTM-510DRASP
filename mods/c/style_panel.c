/* Panel (SUB): the looks of the menu's STYLE (mods/style.py).  Yaesu paints into a picture of the whole screen in external RAM, which always is what the display shows, and copies the
   rows that have changed to the display.  Here, before a copy, those rows are written once more in the look's colours into a second picture behind all that he uses, and that is copied.
   The soft edge of a letter or a glyph is no colour of its own: it is mixed anew from what its two sides become, or it would come out lighter than the page or as dark as the letter.
   The first stays in DARK's colours: painters that read back what is there see what they always saw, and a change of the look needs no painting, only one copy of everything. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned u32;
#include "style.h"
#define JOB ((struct window *)0x5BF94)                   /* what is to be copied now */
#define LAST (*(volatile u32 *)0x7BF00)                  /* the look of what is on the display; RAM that Yaesu neither uses nor clears */
#define KNOWN ((u32 *)0x7C000)                           /* colours already worked out: the old one above, the new one below */
#define COUNT 512
#include "style_edge.h"
extern int room(void), pictures(void);
extern void plain(int, int, int);                       /* mods/c/style_colour.c */
extern void start(struct window *);
extern unsigned edge(int, int, unsigned);                /* mods/c/style_edge.c */
extern void fetch(const u16 *, int, int, int);
extern unsigned turned(unsigned), new(unsigned);         /* mods/c/style_colour.c: what a colour becomes; the same, kept in KNOWN */

__attribute__((optimize("O2"))) void show(void)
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
            int x0 = j->x - ACROSS, y0 = j->y - DOWN, x1 = j->x + j->w + ACROSS, y1 = j->y + j->h + DOWN, have; unsigned last = 0x10000, now = 0, pair = 0;      /* edges beside it may have a new side */
            if (x0 < 0) x0 = 0;
            if (y0 < 0) y0 = 0;
            if (x1 > 320) x1 = 320;
            if (y1 > 240) y1 = 240;
            j->x = x0; j->y = y0; j->w = x1 - x0; j->h = y1 - y0; have = y0 > DOWN ? y0 - DOWN : 0;
            int from = x0 > ACROSS ? (x0 - ACROSS) & ~1 : 0, to = x1 + ACROSS < 320 ? (x1 + ACROSS + 1) & ~1 : 320;
            for (int y = y0, open = pictures(); y < y1; y++) {
                if (y >= open) { plain(y, x0, x1); continue; }
                for (; have <= y + DOWN && have < 240; have++) fetch(HIS + 320 * have, have, from, to);
                const u16 *p = ROW(y); const u8 *l = LIT(y), *a = y ? LIT(y - 1) : l, *b = y < 239 ? LIT(y + 1) : l; u16 *t = OURS + 320 * y;
                for (int x = x0, e; x < x1; x = e) {     /* one colour from x to e */
                    unsigned c = p[x]; int k = l[x]; u32 two = c << 16 | c;
                    for (e = x + 1; e < x1; e++) { if (!(e & 1)) while (e < x1 && *(const u32 *)(p + e) == two) e += 2; if (e >= x1 || p[e] != c) break; }
                    if (e > x1) e = x1;
                    if (c != last) now = new(last = c), pair = now << 16 | now;
                    if (k < 8) {
                        int i = x; if (i & 1) t[i++] = now;
                        for (; i + 1 < e; i += 2) *(u32 *)(t + i) = pair;
                        if (i < e) t[i] = now;
                        continue;
                    }
                    if (e == x + 1 && x && x < 319 && BESIDE(l[x - 1], l[x + 1])) { t[x] = edge(x, y, c); continue; }
                    int up = -1, down = -1, soft = 0;
                    for (int i = x; i < e; i++) {
                        if (a[i] != up || b[i] != down) { up = a[i]; down = b[i]; soft = up != k && down != k && BESIDE(up, down); }
                        t[i] = soft ? edge(i, y, c) : now;
                    }
                }
            }
            j->from = OURS;
        }
    }
    start(j);
}
