/* Body (MAIN): BCLO, no transmitting on a busy channel, as in the FTX-1.  SQL EXPANSION (menu 47) gets OFF and ON a second time, with the lock; Yaesu's own switch stays
   bit 0 of 0x809EF7, ours is bit 1 of the byte that mods/bigname.py uses too (0x809EC6, EEPROM 0xB2).
   Yaesu asks once, when the key goes down, whether it may transmit; the lock joins that question.  A transmission in progress is never cut.
   Busy = the FM squelch of the band that would transmit is open, whatever its tone.  Keying again within 1.5 s of a refusal transmits. */
typedef unsigned char u8;
#include "own.h"
#include "line.h"
#define AT(a) (*(volatile u8 *)(a))
#define EXPAND AT(0x809EF7)
#define QUARTERS AT(0x809BFF)                            /* counts four a second */
#define BAND AT(0x8004BB)                                /* offset of the transmitting band's record, 16 bytes each */
#define NOTE ((volatile u8 *)0x4800)                     /* RAM that Yaesu neither uses nor clears: 0-1 signature, 2 when refused, 3 say "busy" */
extern int may_not(void);
extern void old_step(void);
extern void show(const u8 *);
extern const u8 labels[4][33];

static int now(void) { return (flags() & 2) | (EXPAND & 1); }

int refuse(void)
{
    if (may_not() == 1) return 1;
    int again = NOTE[0] == 0x5B && NOTE[1] == 0xC1 && (u8)(QUARTERS - NOTE[2]) < 6;
    NOTE[0] = NOTE[3] = 0;
    if (!(now() & 2) || !(AT(0x8009EC + BAND) & 0x40) || again) return 0;
    NOTE[0] = 0x5B; NOTE[1] = 0xC1; NOTE[2] = QUARTERS; NOTE[3] = 0x5B;
    return 1;
}
__asm__(".global _ask\n_ask: bsr.a _refuse\n cmp #1, r1\n rts\n");

/* Yaesu's words for a refusal: message 48, TX PROHIBIT.  Ours is 26, Busy Error. */
void word(void) { AT(0x809C20) = NOTE[0] == 0x5B && NOTE[1] == 0xC1 && NOTE[3] == 0x5B ? 26 : 48; NOTE[3] = 0; }
__asm__(".global _worded\n_worded: push.l r14\n bsr.a _word\n pop r14\n rts\n");

void step(void)
{
#ifdef OWN_LINES
    if (own_line()) FLAG_BYTE = flags() ^ 2; else old_step();
    AT(0x809A83) |= 0x90; return;
#endif
    int was = now(), n = (was + (AT(0x809E5E) & 8 ? 3 : 1)) & 3;
    FLAG_BYTE = (flags() & ~2) | (n & 2);
    if ((n ^ was) & 1) old_step();
    AT(0x809A83) |= 0x90;
}

#ifdef OWN_LINES                                         /* labels: Yaesu's OFF and ON, then ours, which end in the character 1 */
void label(void) { show(labels[own_line() ? 2 | now() >> 1 : now() & 1]); }
#else
void label(void) { show(labels[now()]); }
#endif
__asm__(".global _labelled\n_labelled: bsr.a _label\n rtsd #4\n");
