/* Body (MAIN): the menu's STYLE, a line of its own behind BRIGHTNESS (mods/style.py).  Kept in 0x800033, EEPROM 0x2B3 (own.h); the panel gets it with every message (body_send.c). */
typedef unsigned char u8;
#include "own.h"
#include "line.h"
#define COPY ((volatile u8 *)0x4820)                     /* as in led_body.c: the label being shown */
extern void changed(void), old_step(void), show(const volatile u8 *);
extern const u8 labels[LOOKS + 1][33];

void step(void)
{
    if (!own_line()) { old_step(); return; }
    int n = style() + (OWN_AT(0x809E5E) & 8 ? LOOKS : 1);      /* round and round */
    STYLE_BYTE = 0xA0 | (n > LOOKS ? n - LOOKS - 1 : n);
    changed();
}

void label(const u8 *his)
{
    if (!own_line()) { show(his); return; }
    for (int i = 0; i < 33; i++) COPY[i] = labels[style()][i];
    show(COPY);
}
LABELLED
