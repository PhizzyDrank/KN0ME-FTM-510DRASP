/* Panel (SUB): the selected receiver's white frequency digits and the other one's grey ones, each in the colour whose number came with the message; the grey ones are
   dark already and stay so.  Stands in for the call that unpacks a picture. */
#include "tint.h"
#define CHOICE (*(volatile u8 *)0xE168 & 63)            /* above it, mods/c/style.h */
#define OTHER (*(volatile u8 *)0xE16B & 63)
#define IN(from, to) (at >= (from) && at < (to))
extern void unpack(const struct picture *, u16 *);

void coloured(const struct picture *p, u16 *to)
{
    unpack(p, to);
    unsigned at = (unsigned)p, n = CHOICE;
    int split = IN(0xFFF003FC, 0xFFF00480);                      /* the shorter ones of the split view: the whole run of colours in fewer rows */
    if (split || IN(0xFFF006C0, 0xFFF0074A) || IN(0xFFEFF400, 0xFFEFF448)) { if (n < 3) return; }                   /* white; BLUE and RED are Yaesu's own pictures */
    else {
        split = IN(0xFFF00300, 0xFFF00378); n = OTHER;
        if (!n || !(split || IN(0xFFF00510, 0xFFF005A0) || IN(0xFFEFF370, 0xFFEFF3B8))) return;                     /* grey */
    }
    if (n >= count) return;
    tint(to, p->w, p->h, p->h == 42 ? 0 : 42 - p->h, split, n);  /* the point and the small digits stand at the digits' foot */
}
