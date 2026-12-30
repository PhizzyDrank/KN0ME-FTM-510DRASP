/* Body (MAIN): sends our settings in bytes of the panel message that Yaesu leaves 0.  Two copies: the radio blinks by sending them in turn. */
typedef unsigned char u8;
#include "own.h"
#include "visual.h"
#define AT(a) (*(volatile u8 *)(a))
extern void next(void);
#ifdef COLOURS
/* mods/freqmenu.py: a colour for each receiver.  A's is Yaesu's own byte.  B's is EEPROM 0xD6 (own.h), else as A's.
   Which of the two is selected: bit 6 of 0x809EFD (saved at EEPROM 0xE9), 0 = B. */
#define A_COLOUR AT(0x809ED0)
#define B_SELECTED (~AT(0x809EFD) & 64)
extern void beep_end(void), changed(void);
static int colour(int b)
{
    u8 v = COLOUR_BYTE;
    if (!b || !(v & 128) || (v & 63) >= COUNT) v = A_COLOUR; else v &= 63;
    return v < COUNT ? v : 0;
}

#ifdef OWN_LINES
#include "line.h"
#define CHANGED_ONE own_line()                       /* each has a line of its own */
#else
#define CHANGED_ONE B_SELECTED
#endif
/* the menu's knob, for the receiver whose line it is, or for the selected one; bit 3 of 0x809E5E: turned down */
void step(void)
{
    int b = CHANGED_ONE, v = colour(b);
    if (AT(0x809E5E) & 8) { if (!v) return; if (!--v) beep_end(); }
    else if (++v >= COUNT) return;
    if (b) set_colour(v); else { set_colour(colour(1)); A_COLOUR = v; }
    changed();
}

/* the menu's label: A's names, then B's */
int shown(void) { int b = CHANGED_ONE; return colour(b) + (b ? B_LABELS : 0); }

/* where Yaesu looks for his BLUE and RED: the answer in r14, all else kept */
int selected(void) { return colour(B_SELECTED); }
__asm__(".global _native\n_native:\n pushm r1-r5\n push.l r15\n bsr.a _selected\n mov.l r1, r14\n pop r15\n popm r1-r5\n rts\n");
#endif

void send(void)
{
#ifdef COLOURS
    int b = B_SELECTED;
    int k = style();                                 /* above the colours the look of the screen (mods/style.py), two bits in each */
    AT(0x807093) = AT(0x807237) = colour(b) | (k & 3) << 6; AT(0x807096) = AT(0x80723A) = colour(!b) | (k >> 2) << 6;
#endif
    AT(0x807094) = AT(0x807238) = flags() & 1;       /* 1: large names */
#ifdef GLYPHS
    u8 g = glyph() << 1; AT(0x807094) |= g; AT(0x807238) |= g;            /* above it the glyph (mods/glyphmenu.py) */
#endif
#ifdef SCOPES                                            /* the band scope's colour (mods/scopemenu.py): 1 BLUE, Yaesu's bars, then the others in their order */
    int c = scope_colour(); c = c == BLUE ? 1 : c < BLUE ? c + 2 : c + 1;
#ifdef ACTIVITY
    if (view() & 1) c += PICTURE_STEP * PICTURE_VIEW;      /* the activity view in the scope's place (mods/activity.py) */
#ifdef LEVEL
    else c += PICTURE_STEP * visual();               /* or a picture of the sound (mods/visual.py) */
#endif
#endif
    AT(0x807095) = AT(0x807239) = c;
#endif
    next();
}

#ifdef LEVEL
/* in the place of Yaesu's rule for bit 3 of the panel's sound switches (0x809E8B), which lays the received sound on the voice recorder's input (panel, P21).  His: the
   recorder is on (bits 4 and 5 of 0x808845) and neither band transmits.  Ours: also while the leveler measures there (mods/level.py), and while a picture of the sound is open (mods/visual.py), unless VOX (0x809ECA) has a microphone on it */
#ifdef ACTIVITY
#define DRAWN (visual() && OWN_AT(0x809F0F) & 8 && !(view() & 1))
#else
#define DRAWN 0
#endif
void route(void)
{
    if (!sending() && (AT(0x808845) & 0x30 || ((level_on() || DRAWN) && !AT(0x809ECA)))) __asm__ volatile("bset #3, [%0].b" : : "r"(0x809E8B) : "memory");
    else __asm__ volatile("bclr #3, [%0].b" : : "r"(0x809E8B) : "memory");
}
#endif
