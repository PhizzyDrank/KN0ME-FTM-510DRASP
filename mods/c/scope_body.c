/* Body (MAIN): SCOPE SPEED, and SCOPE COLOR, which colours the band scope's bars have (mods/scopemenu.py).  With the setup menu in plain words it has a line of its own behind BAND SCOPE (menu 4);
   without, that item gets every colour twice, for WIDE and for NARROW.  Yaesu's own switch stays; ours is kept as own.h says. */
typedef unsigned char u8;
#include "own.h"
#include "line.h"
#define AT(a) (*(volatile u8 *)(a))
#define WIDE (AT(AT(0x809EFD) & 64 ? 0x809EF9 : 0x809F09) & 32)
extern void old_step(void), changed(void);
extern void show(const u8 *);
extern const u8 labels[][33], waits[][11];

#ifdef OWN_LINES
/* How long the receiver gets to settle after a tuning, in half milliseconds, by what it is doing: Yaesu's table, or ours for the receiver that measures the band scope's channels.  That is
   always the one that is not selected; everything else, such as the dial, scanning and transmitting, keeps his times. */
#define TUNED (AT(0x8004BB) != 0)                        /* the receiver being tuned: 0 or 16 */
#define SELECTED (!(AT(0x809EFD) & 64))
#define SCOPE_OPEN (AT(0x809F0F) & 8)
const u8 *times(void) { int n = scope_speed(); return n && SCOPE_OPEN && TUNED != SELECTED ? waits[n - 1] : (const u8 *)0xFFE87795; }
/* in the place of his mov.l #table, r14, in the middle of a routine: every other register stays */
__asm__(".global _wait\n_wait: pushm r1-r5\n push.l r15\n bsr.a _times\n mov.l r1, r14\n pop r15\n popm r1-r5\n rts\n");
#endif

#ifdef VISUAL
/* Which bar of the band scope a finger is on, 255 = none: at the start of his routine for that.  A finger on a picture of the sound (mods/visual.py) is on none; else it would tune the other
   receiver to a channel that cannot be seen */
int hidden(void) { return visual() && !(view() & 1); }
__asm__(".global _finger\n_finger: bsr.a _hidden\n cmp #0, r1\n beq 1f\n mov.l #255, r1\n rts\n1: add #-24, r0, r0\n mov.l #0x800ABC, r14\n bra.a _finger_on\n");
#endif

void step(void)
{
    int down = AT(0x809E5E) & 8, n = scope_colour() + (down ? -1 : 1);
#ifdef OWN_LINES
    if (own_line() == 2) { n = scope_speed() + (down ? -1 : 1); if (n >= 0 && n < SPEEDS) { set_scope_speed(n); changed(); } }
#ifdef VISUAL
    else if (own_line() == 3) { n = visual() + (down ? VISUALS - 1 : 1); VISUAL_BYTE = 0xA0 | (n < VISUALS ? n : n - VISUALS); changed(); }      /* round and round */
#endif
    else if (own_line()) { if (n >= 0 && n < SCOPES) { set_scope_colour(n); changed(); } } else old_step();
#else
    if (n < 0 || n >= SCOPES) { old_step(); n = n < 0 ? SCOPES - 1 : 0; }
    set_scope_colour(n); changed();
#endif
    AT(0x809A83) |= 0x90;
}

#ifdef OWN_LINES                                         /* labels: WIDE, NARROW, the colours, which end in the character 1, the speeds, in 2, the pictures, in 3 */
void label(void) { int o = own_line(); show(labels[o == 3 ? 2 + SCOPES + SPEEDS + visual() : o == 2 ? 2 + SCOPES + scope_speed() : o ? 2 + scope_colour() : !WIDE]); }
#else
void label(void) { show(labels[(WIDE ? 0 : SCOPES) + scope_colour()]); }
#endif
__asm__(".global _labelled\n_labelled: bsr.a _label\n rtsd #12, r6-r6\n");
