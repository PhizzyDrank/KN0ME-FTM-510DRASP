/* Body (MAIN): a caller's callsign stays on the screen for as long as the call goes on (mods/callhold.py).
   Yaesu shows it in the place of the frequency or the channel's name until the time of DIGITAL POPUP is over, and only data that arrives whole starts that time again; he also takes it down
   when he loses the C4FM signal for a moment.  With gaps in the data it went back and forth between callsign and channel name (seen on a real radio, 2026-12-26).
   Called four times a second, before he counts that time down.  Only what he has decoded himself is shown; a station that comes on later never gets the callsign of the one before. */
typedef unsigned char u8;
#define AT(a) (*(volatile u8 *)(a))
#define SHOWN AT(0x809E7A)                               /* bit 5 upper band, bit 4 lower */
#define LEFT(b) AT(0x809C04 + (b))                       /* quarters of a second; 255 = CONTINUE */
#define BAND(b) ((volatile u8 *)0x8009E0 + 16 * (b))     /* 1-4 the frequency; 7 bit 6 C4FM; 12 bit 6 squelch open */
#define GAP 1                                            /* so many quarters without a signal are the end of the call: the next one may be somebody else.  A short gap is bridged by the time of DIGITAL POPUP */
struct own { u8 sign, going, full, last, mhz[4]; };
#define OWN(b) ((struct own *)0x4810 + (b))              /* RAM that Yaesu neither uses nor clears */

void hold(void)
{
    for (int b = 0; b < 2; b++) {
        struct own *o = OWN(b); volatile u8 *r = BAND(b); int bit = 32 >> b, shown = SHOWN & bit, same = 1, left = LEFT(b);
        if (o->sign != 0xC5) { o->sign = 0xC5; o->going = 0; o->last = 0; }
        for (int i = 0; i < 4; i++) if (o->mhz[i] != r[1 + i]) { o->mhz[i] = r[1 + i]; same = 0; }
        if (!same) o->going = 0;
        if (shown && left > o->last) { o->going = GAP; o->full = left; }       /* he has just decoded it */
        if (o->going) {
            if (r[7] & 64 && r[12] & 64) { o->going = GAP; LEFT(b) = left = o->full; } else o->going--;
            if (o->going && !shown) { SHOWN |= bit; shown = bit; LEFT(b) = left = o->full; AT(0x809A83) |= 0x10; }
        }
        o->last = !shown ? 0 : left == 255 ? 255 : left - 1;                   /* what he makes of it now */
    }
}
/* in the place of his first instruction there; r1 is his, the answer is in r14 */
__asm__(".global _held\n_held: pushm r1-r5\n push.l r15\n bsr.a _hold\n pop r15\n popm r1-r5\n mov.l #0x809E7A, r14\n movu.b [r14], r14\n rts\n");
/* where the screen's message is made: he shows the callsign only while bit 2 of 0x809EF7 (lower band 0x809F07) says that C4FM is coming in; now also while the call goes on without */
#define ASK(name, flag, going) __asm__(".global _" name "\n_" name ": push.l r13\n mov.l #" flag ", r14\n movu.b [r14], r14\n and #4, r14\n mov.l #" going ", r13\n movu.b [r13], r13\n or r13, r14\n pop r13\n cmp #0, r14\n rts\n");
ASK("upper", "0x809EF7", "0x4811") ASK("lower", "0x809F07", "0x4819")
