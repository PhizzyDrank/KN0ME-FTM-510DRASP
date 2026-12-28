/* Body (MAIN): MEMORY LIST MODE (menu 21) gets OFF and ON a second time, with large names.  Yaesu's own switch stays bit 6 of 0x809F0C; ours is bit 0 of a byte
   that Yaesu never uses but saves with the frequencies (0x809EC6, EEPROM 0xB2), see own.h. */
typedef unsigned char u8;
#include "own.h"
#include "line.h"
#define AT(a) (*(volatile u8 *)(a))
#define LIST AT(0x809F0C)
extern void old_step(void);
extern void show(const u8 *);
extern const u8 labels[4][33];

static int now(void) { return (flags() & 1) << 1 | (LIST >> 6 & 1); }

void step(void)
{
#ifdef OWN_LINES
    if (own_line()) FLAG_BYTE = flags() ^ 1; else old_step();
    AT(0x809A83) |= 0x90; return;
#endif
    int was = now(), n = (was + (AT(0x809E5E) & 8 ? 3 : 1)) & 3;
    FLAG_BYTE = (flags() & ~1) | n >> 1;
    if ((n ^ was) & 1) old_step();
    AT(0x809A83) |= 0x90;                                /* as Yaesu's: changed, draw it */
}

#ifdef OWN_LINES                                         /* labels: Yaesu's OFF and ON, then ours, which end in the character 1 */
void label(void) { show(labels[own_line() ? 2 | now() >> 1 : now() & 1]); }
#else
void label(void) { show(labels[now()]); }
#endif
__asm__(".global _labelled\n_labelled: bsr.a _label\n rtsd #4\n");
