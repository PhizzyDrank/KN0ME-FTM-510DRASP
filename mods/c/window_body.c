/* Body (MAIN), the band scope with memories (mods/scopewindow.py).  His list of them has a place for each: 30 is the one in use, he looks for ten on either side and leaves the rest of the
   picture empty where there are no more.  Here he looks for twenty, and the 21 (NARROW: 11) that are shown are chosen so that the picture is full whenever there are enough. */
typedef unsigned char u8;
#include "own.h"
#define AT(a) (*(volatile u8 *)(a))
#define ENDS(b) ((volatile u8 *)0x800ABC + (b))          /* the first and the last place in use, for each receiver's list */
#define LEVELS ((volatile u8 *)0x8070CC)                 /* the message to the panel: 61 levels, then how wide the bars are: 2, 3 = memories, 21 or 11 of them */
#define COPY ((volatile u8 *)0x807270)
#define MARK 0x60                                        /* + the place of the one in use, in the level of place 0, which that picture does not show (mods/c/scope_panel.c) */
extern int narrow(void);
extern void clear(void);

void trim(void)                                          /* 0x8004BB: the receiver whose list was built, 0 or 16 */
{
    volatile u8 *e = ENDS(AT(0x8004BB)); int half = narrow() & 255 ? 5 : 10, first = e[0], last = e[1], from = 30 - half;
    if (from > last - 2 * half) from = last - 2 * half;
    if (from < first) from = first;
    e[0] = from; if (last > from + 2 * half) e[1] = from + 2 * half;
}
/* where his builders of the list end: in the place of clearing the levels beside it, and of one instruction more */
__asm__(".global _built\n_built: bsr.a _trim\n bsr.a _clear\n add #-10, r6, r14\n rts\n");

/* the first memory shown is always at the left edge.  With the activity view on, these bytes hold its rows by now (mods/c/activity_body.c) */
void shift(void)
{
    int wide = LEVELS[61], n = wide == 2 ? 21 : 11, from = wide == 2 ? 20 : 25, first = ENDS(AT(0x809EFD) & 64 ? 16 : 0)[0], mark = 30 - first + from; u8 t[21];
    if (view() & 1 || (wide != 2 && wide != 3) || mark < from || mark >= from + n) return;
    for (int i = 0; i < n; i++) t[i] = LEVELS[first + i];
    for (int i = 0; i < n; i++) LEVELS[from + i] = COPY[from + i] = t[i];
    LEVELS[0] = COPY[0] = MARK + mark;
}
__asm__(".global _sent\n_sent: pushm r1-r5\n push.l r15\n bsr.a _shift\n pop r15\n popm r1-r5\n add #0x94b4, r6, r14\n rts\n");

/* a finger on the picture: the place is counted from the first one shown (8[r0] in his routine), not from 20 or 25 */
__asm__(".global _touched, _touched_narrow\n_touched: add 12[r0].ub, r14\n mov.b r14, 17[r0]\n rts\n_touched_narrow: add 12[r0].ub, r1\n mov.b r1, 17[r0]\n rts\n");

/* The list has 40 words for each receiver, places 0 to 39, and he uses 20 to 40.  41 to 50 are kept in 0 to 9.  Each gives the address to which he adds twice the place. */
#define FOLD(name, list, load, place, to) __asm__(".global _" name "\n_" name ": " load "cmp #40, " place "\n mov.l #" list ", " to "\n ble 1f\n add #-82, " to "\n1: rts\n");
#define EACH(r, list) FOLD("read_" r, list, "", "r1", "r14") FOLD("step_" r, list, "", "r1", "r15") FOLD("last_" r, list, "", "r14", "r15") FOLD("write_" r, list, "movu.b 9[r0], r2\n ", "r2", "r14")
EACH("a", "0x80A1FC")
EACH("b", "0x80A24C")
