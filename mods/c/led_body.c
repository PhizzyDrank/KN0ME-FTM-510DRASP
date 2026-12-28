/* Body (MAIN): the colour of the light above the dial, for each situation (mods/ledmenu.py).
   Yaesu lights it by where the frequency comes from.  His number goes to the panel in 0x80708E and its copy, a bit for each of the three lights: 1 green, 2 blue, 4 red.
   Ours are seven fields of three bits, each turned by what Yaesu has there, so that 0 everywhere is his own; for receiving and transmitting 0 = as the mode has it.
   They are in 0x800034-0x800036, EEPROM 0x2B4-0x2B6: bytes in the page of the menu's settings that Yaesu neither reads nor sets, but saves with it at each change and clears with a reset. */
typedef unsigned char u8;
#include "own.h"
#include "line.h"
#define AT(a) (*(volatile u8 *)(a))
#define KEPT ((volatile u8 *)0x800034)
#define MODE AT(AT(0x809EFD) & 64 ? 0x809ED4 : 0x809EE4)          /* of the selected receiver, 0 = VFO */
#define COPY ((volatile u8 *)0x4820)                     /* RAM that Yaesu neither uses nor clears: the label being shown */
enum { VFO, ALL, BANDS, GROUP, PMG, HEARING, SENDING };
extern void changed(void), old_step(void), show(const volatile u8 *);
extern const u8 labels[9][33];                           /* the eight colours by number, then NO CHANGE */

static unsigned all(void) { unsigned v = KEPT[0] << 16 | KEPT[1] << 8 | KEPT[2]; return v >> 21 ? 0 : v; }
static int his(int f) { return f < HEARING ? 0x52412 >> 4 * f & 7 : 0; }      /* VFO blue, M-ALL green, the lists by band red, M-GRP blue, PMG orange */
static int colour(int f) { return (all() >> 3 * f & 7) ^ his(f); }

void step(void)
{
    int f = own_line() - 1, c; unsigned v = all();
    if (f < 0) { old_step(); return; }
    c = (colour(f) + (AT(0x809E5E) & 8 ? 7 : 1)) & 7;    /* round and round */
    v = (v & ~(7 << 3 * f)) | (c ^ his(f)) << 3 * f;
    KEPT[0] = v >> 16; KEPT[1] = v >> 8; KEPT[2] = v;
    changed();
}

void label(const u8 *his)
{
    int f = own_line() - 1, c;
    if (f < 0) { show(his); return; }
    c = colour(f); if (!c && f >= HEARING) c = 8;
    for (int i = 0; i < 33; i++) COPY[i] = labels[c][i];
    COPY[32] = f + 1;                                    /* which line of ours, for the panel */
    show(COPY);
}
LABELLED

/* c: Yaesu's colour, when he has just made it.  0 is his too: dark, to blink */
int choose(int c)
{
    int f, on;
    if (ITEM == LED_ITEM - 1 && own_line()) {            /* the one being set */
        f = own_line() - 1; on = colour(f);
        if (on || f < HEARING) return on;
    }
    if (!c) return 0;
    f = c == 5 ? PMG : c == 4 ? BANDS : c == 1 ? ALL : MODE ? GROUP : VFO;
    if (sending()) { if ((on = colour(SENDING))) return on; }
    else if ((AT(0x8009ED) | AT(0x8009FD)) & 64 && (on = colour(HEARING))) return on;
    return colour(f);
}
/* in the place of Yaesu's first store of it, once for each receiver; the second, which follows, takes it from the stack */
void lit(volatile u8 *c) { AT(0x80708E) = *c = choose(*c); }
__asm__(".global _light\n_light: pushm r1-r5\n add #32, r0, r1\n bsr.a _lit\n popm r1-r5\n rts\n");
