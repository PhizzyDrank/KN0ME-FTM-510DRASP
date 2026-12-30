/* Body (MAIN): the menu GLYPH, in the place of Yaesu's hidden LANGUAGE; and the chosen glyph sent with your own call (mods/c4fm.py says how it looks on the air). */
typedef unsigned char u8;
#include "own.h"
#define AT(a) (*(volatile u8 *)(a))
/* the packet for the voice chip: Yaesu makes it at 0x801E42, or, for a transmission on the other receiver, at 0x801EA2, and copies it here to be sent */
#define PACKET ((volatile u8 *)0x808966)
#define SENT AT(0x4808)                                  /* the glyph the voice chip has; RAM that Yaesu neither uses nor clears */
#define NOW (glyph() ^ 0x5A)
extern void show(const u8 *), spare_fields(void), begin(void), then(unsigned), then_other(unsigned);
extern const u8 labels[GLYPHS][33];

#ifdef OWN_LINES                                         /* a line of its own behind TRANSMIT POWER */
#include "line.h"
extern void old_step(void);
#endif

void step(void)
{
#ifdef OWN_LINES
    if (!own_line()) { old_step(); return; }
#endif
    int n = glyph() + (AT(0x809E5E) & 8 ? GLYPHS - 1 : 1);
    set_glyph(n >= GLYPHS ? n - GLYPHS : n);
    AT(0x809A83) |= 0x90;                                /* as Yaesu's: changed, draw it */
}

#ifdef OWN_LINES
/* The value of TRANSMIT POWER has a routine of its own.  From where it has set how the value is shown, 1 = ours was meant instead.  Bit 1: it is being changed */
int mine(void)
{
    if (!own_line()) { *(volatile unsigned *)0x808D9A = ' ' << 16 | ' '; return 0; }      /* he writes 13 letters of the 16: ours at the end, by which the panel knows the line, stayed */
    AT(0x808D7C) = AT(0x809AB9) == 3 ? 6 : 4; AT(0x808DBE) = 0; AT(0x808DBF) = 11;      /* as in his routines for other items */
    if (AT(0x8004B6) == AT(0x8004B7)) show(labels[glyph()]);
    return 1;
}
__asm__(".global _power\n_power: bsr.a _mine\n cmp #0, r1\n bne 1f\n mov.l [r6], r14\n mov.b 9[r14], 12[r0]\n rts\n1: add #4, r0\n rtsd #20, r6-r6\n");      /* his two instructions, or his end */
#else
void label(void) { show(labels[glyph()]); }
__asm__(".global _labelled\n_labelled: bsr.a _label\n rtsd #8\n");
#endif

/* instead of Yaesu's last store of 96 while he makes a start-up screen's message (page 9) */
void start(void)
{
    int k = style();
    AT(0x807269) = 96; AT(0x807094) = AT(0x807238) = glyph() << 1;
    AT(0x807093) = AT(0x807237) = (k & 3) << 6; AT(0x807096) = AT(0x80723A) = (k >> 2) << 6;      /* as in body_send.c */
}

/* command 08 carries the four spare fields of a call; five spaces in the first become G L, two letters for the number and one to check them */
void own(volatile const u8 *source)
{
    volatile u8 *f = PACKET + 7; int g = glyph(), sum = 0; u8 t[5];
    if (source[0] != 8) return;
    SENT = NOW;
    if (!g) return;
    for (int i = 0; i < 5; i++) if (f[i] != ' ') return;
    t[0] = 'G'; t[1] = 'L'; t[2] = 'A' + (g >> 3); t[3] = 'A' + (g & 7); t[4] = 'A' + ((g * 7 + 3) & 15);
    for (int i = 0; i < 5; i++) { f[i] = t[i]; sum += t[i] - ' '; }
    PACKET[31] += sum;
}
/* the end of Yaesu's copying: the packet's first word goes last */
#define COPIED(name, far) __asm__(".global _" name "\n_" name ": push.l r14\n mov.l r14, r1\n bsr.a _own\n pop r14\n mov.l [r14], 4[r0]\n mov.l 4[r0], " far "[r14]\n rtsd #8\n");
COPIED("sent", "27428") COPIED("sent_other", "27332")

/* PTT, in the place of Yaesu's last step before "transmit" (command 19).  He gives the chip command 08 only when the radio starts, so a glyph chosen after that was not sent until the next
   start (2026-12-26).  A callsign changed in the menu he sends here, before 19; the same for the glyph: when it has changed 08 goes first, and when the chip has it this step comes again */
static int changed(void) { if (SENT == NOW) return 0; SENT = NOW; spare_fields(); return 1; }
void talk(void) { if (changed()) then(TALK); else { begin(); then(TALKING); } }
void talk_other(void) { if (changed()) then_other(TALK_OTHER); else { begin(); then_other(TALKING_OTHER); } }      /* the other receiver's */
