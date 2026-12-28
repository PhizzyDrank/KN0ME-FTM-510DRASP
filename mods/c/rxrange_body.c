/* RXRANGE (mods/rxrange.py), body: receiving from 21 to 999.99 MHz, without the two bands of the American cellular telephones.  What it is linked to: step_rest, tune_rest, number.
   The frequency he works on has 16 bytes at 0x8009E0 or, 16 further, 0x8009F0: decimal digits, the hundreds of MHz in the lower half of byte 1, tens and ones in byte 2. */
typedef unsigned char u8;
#define FREQ ((volatile u8 *)0x8009E0 + *(volatile u8 *)0x8004BB)
#define DOWNWARDS (*(volatile u8 *)0x809E5E & 8)         /* which way he steps */
#define TOP 74                                           /* the last place in his table for the UHF filter, 548 MHz and up */

/* His own step, the digits plus or minus the channel step: its first two instructions stood where ours is called from. */
void __attribute__((naked)) step(void) { asm volatile("push.l r6\n\tsub #8, r0\n\tbra.a _step_rest"); }
/* The way to the filters and the synthesizer, which every frequency goes, wherever it comes from. */
void __attribute__((naked)) tune(void) { asm volatile("sub #8, r0\n\tmov.l #0x8004BA, r1\n\tbra.a _tune_rest"); }

static int mhz(void) { int h = FREQ[1] & 15, t = FREQ[2]; return h * 100 + (t >> 4) * 10 + (t & 15); }
static int phones(void) { int f = mhz(); return (f >= 824 && f < 849) || (f >= 869 && f < 894); }

/* A step that ends in one of the two goes on by their width, 25 MHz: to the other side, still on the channel steps. */
static void past(int by)
{
    while (phones()) {
        int f = mhz() + by;
        FREQ[1] = (FREQ[1] & 0xF0) | f / 100; f %= 100; FREQ[2] = f / 10 << 4 | f % 10;
    }
}

void stepped(void) { step(); past(DOWNWARDS ? -25 : 25); }

/* A stored one that he does not check, a memory above all, opens 25 MHz higher: what the screen shows is what is received. */
void tuned(void) { past(25); tune(); }

/* Whether a frequency is refused, a typed one above all.  no: what he says himself */
int refused(int no) { return no || phones(); }

/* The synthesizer's divider.  His table ends with 40, right down to 107.5 MHz of the oscillator behind it; the chip has 48 and 56 as well, for 89.6 and 76.8 MHz and up.
   twice: twice that frequency in Hz, from which he works out the rest as for 40: told as much more as the divider is larger, it comes out right. */
#define DIVIDER (*(volatile unsigned short *)0x80A55A)   /* register 6 of the synthesizer, as it will be sent */
void lower(unsigned *twice)
{
    int more = *twice >= 215000000 ? 0 : *twice >= 184000000 ? 1 : 2;
    DIVIDER += more << 8; *twice = *twice / 5 * (5 + more) + *twice % 5 * (5 + more) / 5;
}
/* Called in place of his move from 28 to 20 on his stack; the frequency is at 24. */
void __attribute__((naked)) divider(void) { asm volatile("mov.l 32[r0], 24[r0]\n\tadd #28, r0, r1\n\tbra.a _lower"); }

/* Which place of the VHF filter's table, in MHz above 100.  digits: tens and ones.  Below 100 MHz the first, the filter's lowest. */
extern int number(int digits);
int vhf_place(int digits) { return FREQ[1] & 15 ? number(digits) : 0; }

/* Which place of the UHF filter's table: half: the MHz within the hundred, halved */
int place(int hundreds, int half) { int n = hundreds < 5 ? half : half + 50; return hundreds > 5 || n > TOP ? TOP : n; }
