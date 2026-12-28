/* Body (MAIN): settings of ours have lines of their own in the setup menu, up to seven behind the item of Yaesu's whose place it shares (mods/helptext.py, mods/c/help_panel.c).
   Here is remembered which of them is meant; the knob and a touch change it.  Nothing is kept: after switching on it is Yaesu's. */
typedef unsigned char u8;
#include "own.h"
#include "line.h"
extern void old_turn(void), old_touch(void);
__asm__(".global _old_turn\n_old_turn: push.l r6\n sub #8, r0\n bra.a _turn_on\n"
        ".global _old_touch\n_old_touch: push.l r6\n sub #8, r0\n bra.a _touch_on\n"
        /* where Yaesu has a touch's height in r1: his two stores, and ours */
        ".global _seen\n_seen: mov.w r1, 18[r0]\n cmp #0, r1\n beq 1f\n mov.l #0x4806, r14\n mov.b r1, [r14]\n1: mov.w 20[r0], r1\n rts\n");
static int ours_behind(int item) { return BEHIND(item + 1); }      /* mods/menuwords.py, OWN */
static void draw(void) { OWN_AT(0x809A83) |= 0x90; }

void turn(void)
{
    int up = OWN_AT(0x809E5E) & 8, was = ITEM, ours = own_line();
    if (!IN_LIST || OWN_AT(0x809E91) & 0x84) { set_own_line(0); old_turn(); return; }      /* he turns whole pages */
    if (up ? ours : ours < ours_behind(was)) { set_own_line(up ? ours - 1 : ours + 1); draw(); return; }
    old_turn();
    if (ITEM != was) set_own_line(up ? ours_behind(ITEM) : 0);
}

void touch(void)
{
    int line = OWN_AT(0x8004B3) - 100, ours; old_touch();
    if (!IN_LIST || line < 0 || line > 3) return;
    ours = ((u8)(TOUCHED - 34) % 42 - 3) / 4; if (ours > ours_behind(ITEM)) ours = ours_behind(ITEM);
    if (ours != own_line()) { set_own_line(ours); draw(); }
}
