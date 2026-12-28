/* The setup menu's item, and which line of ours behind it is meant, 1 to 7, or 0 (mods/c/lines_body.c).  RAM 0x4804-0x4806: Yaesu neither uses nor clears it. */
#define ITEM OWN_AT(0x809ABA)
#define IN_LIST (OWN_AT(0x809A9B) == 25)
#define TOUCHED OWN_AT(0x4806)
static inline int own_line(void) { int n = OWN_AT(0x4804) ^ ITEM ^ 0xA4; return IN_LIST && n > 0 && n < 8 && OWN_AT(0x4805) == (ITEM ^ 0x5B ^ n) ? n : 0; }
/* where Yaesu, in the routine that writes an item's value, takes his text from the stack and shows it (mods/ledmenu.py, hooks) */
#define LABELLED __asm__(".global _labelled\n_labelled: mov.l 8[r0], r1\n bra.a _label\n");
static inline void set_own_line(int n) { OWN_AT(0x4804) = n ? ITEM ^ 0xA4 ^ n : 0; OWN_AT(0x4805) = n ? ITEM ^ 0x5B ^ n : 0; }
