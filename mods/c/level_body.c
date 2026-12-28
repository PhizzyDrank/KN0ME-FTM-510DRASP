/* Body (MAIN): LEVEL, every voice equally loud, after the FTX-1's (the FTX-1 project, dv/level/leveler.c).  There the DSP changes the samples; here nothing of ours can
   run in the voice chip, so the body turns the volume chips instead, one register per receiver, 1 dB a step.  The panel measures (level_panel.c), before the volume.

   FM and C4FM, never AM and never while transmitting.  It learns only while exactly one receiver is heard and nothing but received sound is on the panel's input. */
typedef unsigned char u8; typedef signed char s8; typedef short s16; typedef unsigned u32;
#include "own.h"
#include "level.h"
#define AT(a) (*(volatile u8 *)(a))
#define FROM_PANEL ((volatile u8 *)0x8076B4)             /* the panel's message */
#define SWITCHES AT(0x809E8B)                            /* what is on the panel's input: bit 3 received sound, 1 and 2 the microphones */
#define SOUND_CHANGED AT(0x809E59)                       /* bit 5: Yaesu sets switches and volume anew */
#define YAESU ((volatile u8 *)0x808756)                  /* his volume for chip 0, registers 1 and 2, and chip 1 */
#define FULL 119                                         /* the chip's 0 dB; 24 = -95 dB */
#define OWN ((struct own *)0x48C0)                       /* RAM that Yaesu neither uses nor clears */
#define MARK 0x4C564C31
#define DB(x) ((x) * 16)
#define UP_FM DB(12)                                     /* the most a weak voice is turned up: the hiss under it comes up too */
#define UP_C4FM DB(18)                                   /* no hiss there */
#define DOWN DB(15)
#define SPEECH DB(26)                                    /* quieter than this below the aim nobody speaks */
#define AIM DB(46)                                       /* where the aim starts: 200 of the converter's 2048, rms.  It follows the voices heard, by 15 dB at most */
#define PAUSE 13                                         /* blocks: 0.2 s of nothing, maybe somebody else now */
#define FRESH 32                                         /* 0.5 s of quick listening at the start of an over */
struct own { u32 mark; int aim; s16 env, voice[3], gain[3]; s8 set[3]; u8 count, quiet, fresh, open, skip; };   /* [1] receiver 2, which has the selected band; [2] receiver 1 */
extern int write_chip(int channel, int value, int chip);                 /* 1: the bus was busy, nothing written */
extern void old_volume(void);
extern void show(const u8 *);
extern const u8 labels[2][33];

static int within(int v, int low, int high) { return v < low ? low : v > high ? high : v; }

/* Yaesu's record of the band a receiver has.  [0] bit 7 transmitting, bit 4 AM; [7] bit 6 C4FM */
static volatile u8 *band(int channel)
{
    int lower = AT(0x8C02E) >> 4 & 1;                    /* PE4: the lower band is selected */
    return (volatile u8 *)0x8009E0 + 16 * (channel == 1 ? lower : !lower);
}

/* The receiver is heard (Yaesu's mute lines: P73 low = amplifier on, PD0 receiver 2, P93 receiver 1) and in a mode for LEVEL */
static int fits(int channel)
{
    return !(AT(0x8C027) & 8) && (channel == 1 ? AT(0x8C02D) & 1 : AT(0x8C029) & 8) && !(band(channel)[0] & 0x90);
}

static void learn(struct own *s, int channel, int loud)
{
    int aim = s->aim >> 8, voice = s->voice[channel], d = loud - s->env;
    s->env += d > 0 ? (d + 1) >> 1 : -((3 - d) >> 2);                      /* syllables: up at once, down in 60 ms */
    if (s->env < aim - SPEECH) { if (s->quiet < PAUSE) s->quiet++; return; }
    if (s->quiet >= PAUSE) s->fresh = FRESH;
    s->quiet = 0; d = s->env - voice;
    if (s->fresh) { s->fresh--; voice += d > 0 ? (d + 1) >> 1 : -((7 - d) >> 3); }
    else if (d > 0) voice += (d + 7) >> 3;                                /* louder: 0.13 s */
    else if (d > -DB(20)) voice -= within(-d >> 5, 0, 2);                  /* quieter: 8 dB a second at most, so not between words */
    else voice--;                                                        /* far below: a pause, or somebody much weaker */
    s->voice[channel] = voice;
    s->aim = within(s->aim + ((voice * 256 - s->aim) >> 11), (AIM - DB(15)) * 256, (AIM + DB(15)) * 256);    /* half a minute of speech */
    d = within(aim - voice, -DOWN, band(channel)[7] & 64 ? UP_C4FM : UP_FM) - s->gain[channel];
    s->gain[channel] += d > 0 ? (d + 1) >> 1 : -((1 - d) >> 1);
}

/* once a round of the body's main loop, before Yaesu sets the volume where something changed it */
void volume(void)
{
    struct own *s = OWN; int on, one, two, only;
    if (s->mark != MARK) {
        for (u8 *p = (u8 *)s, *end = p + sizeof *s; p < end;) *p++ = 0;
        s->mark = MARK; s->aim = AIM * 256; s->voice[1] = s->voice[2] = AIM;
    }
    on = level_on() && (SWITCHES & 0x0E) == 8 && !sending(); one = on && fits(1); two = on && fits(2);
    only = one && !two ? 1 : two && !one ? 2 : 0;
    if (only != s->open) { s->open = only; s->fresh = FRESH; s->quiet = 0; s->skip = 2; }      /* the next block may have begun before */
    if (s->count != FROM_PANEL[LEVEL_COUNT]) {
        s->count = FROM_PANEL[LEVEL_COUNT];
        if (s->skip) s->skip--; else if (only) learn(s, only, FROM_PANEL[LEVEL_LOUDNESS] * 12);
    }
    for (int c = 1; c < 3; c++) {
        int want = (c == 1 ? one : two) ? s->gain[c] : 0, off = want - DB(s->set[c]);
        if ((off > -12 && off < 12) && (want || !s->set[c])) continue;      /* a step only when it is clearly the next one */
        int before = s->set[c], busy = 0;
        s->set[c] = (want + 8) >> 4;
        for (int chip = 0; chip < 2; chip++) { int v = YAESU[2 * chip + c - 1]; if (v) busy |= write_chip(c, v, chip); }
        if (busy) s->set[c] = before;                                     /* not written: again in the next round */
    }
    old_volume();
}

/* Yaesu's call of old_volume has three bytes and the next call four; the jump to here takes four of the seven */
__asm__(".global _main_loop\n_main_loop: bsr.a _volume\n bsr.a _loop_next\n bra.a _loop_on\n");

/* Everything that sets a volume goes through one routine of Yaesu's; his number for the chip, and ours.  0 = mute stays */
int shifted(int channel, int value)
{
    struct own *s = OWN;
    channel &= 255; value &= 255;
    return s->mark == MARK && value && (channel == 1 || channel == 2) ? within(value + s->set[channel], 24, FULL) : value;
}
__asm__(".global _chip\n_chip: push.l r1\n push.l r3\n bsr.a _shifted\n mov.l r1, r2\n pop r3\n pop r1\n push.l r6\n sub #8, r0\n bra.a _chip_on\n");

/* the menu */
static void turn_over(void) { set_level(!level_on()); SOUND_CHANGED |= 32; AT(0x809A83) |= 0x90; }
#ifdef OWN_LINES                                         /* a line of its own behind RECEIVE MODE */
#include "line.h"
extern void old_step(void);
void step(void) { if (own_line()) turn_over(); else old_step(); }
void label(const u8 *his)
{
    if (!own_line()) { show(his); return; }
    AT(0x808D7C) = AT(0x809AB9) == 3 ? 6 : 4;            /* with a digital mode Yaesu shows RECEIVE MODE as not to be changed */
    show(labels[level_on()]);
}
LABELLED
#else
void step(void) { turn_over(); }
void label(void) { show(labels[level_on()]); }
__asm__(".global _labelled\n_labelled: bsr.a _label\n rtsd #8\n");      /* in the middle of Yaesu's routine for LANGUAGE */
#endif
