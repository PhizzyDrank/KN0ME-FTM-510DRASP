/* Panel (SUB), for LEVEL (mods/level.py): how loud the received sound is.  The samples are those samples_panel.c keeps: the voice recorder's input, 16,000 a second. */
typedef unsigned char u8; typedef unsigned u32; typedef short s16; typedef unsigned long long u64;
#include "level.h"
#define SAMPLES (*(volatile u32 *)0x78004)               /* samples_panel.c: how many there have been, and the last 1024 of them */
#define RING ((const volatile s16 *)0x78014)
#define OWN ((struct own *)0x7B800)                      /* RAM that Yaesu neither uses nor clears */
#define MARK 0x4C564C31
struct own { u32 mark, done; u8 loudness, count; };
extern volatile u8 message[];                            /* the next one to the body */
extern void old_loop(void);

/* 8 steps for a doubling of the sound are 4 for one of its power: the highest bit's place, and the next two bits */
static int steps(u32 power)
{
    int n = 0;
    if (!power) return 0;
    while (power >= 8) { power >>= 1; n += 4; }
    return power >= 4 ? n + 4 + power : power >= 2 ? 2 * power : 1;
}

/* once a round of the panel's main loop */
void loop(void)
{
    struct own *o = OWN; u32 now = SAMPLES;
    if (o->mark != MARK || now - o->done > 1024 - LEVEL_BLOCK / 4) {     /* the start, or the loop was held up and the oldest samples are gone */
        if (o->mark != MARK) { o->mark = MARK; o->loudness = o->count = 0; }
        o->done = now;
    } else if (now - o->done >= LEVEL_BLOCK) {
        int sum = 0; u64 power = 0;
        for (u32 i = o->done + 1; i != o->done + 1 + LEVEL_BLOCK; i++) { int v = RING[i & 1023]; sum += v; power += (u32)(v * v); }
        power -= (u64)((long long)sum * sum) / LEVEL_BLOCK;                /* without the input's own resting level */
        o->loudness = steps((u32)(power / LEVEL_BLOCK)); o->count = (o->count + 1) & 127; o->done += LEVEL_BLOCK;
    }
    old_loop();
}

/* Yaesu has just cleared the message and begins to fill it */
void fill(void) { message[LEVEL_LOUDNESS] = OWN->loudness; message[LEVEL_COUNT] = OWN->count; }
__asm__(".global _filling\n_filling: bsr.a _fill\n mov.l #258, r14\n rts\n");
