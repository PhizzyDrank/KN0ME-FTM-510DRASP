/* Our own settings in two bytes that Yaesu never uses but saves with the frequencies.
   0x809EB7, EEPROM 0xA3: bit 7 = ours; bits 0-2, 0-4, the lower part of the scope's colour (until 2026-12-26 its picture); bits 4-6 and 3 the glyph's lower four bits, 4-6 turned by 2, so that 0xA0-0xA4 of earlier builds is glyph code 0.
   0x809EC6, EEPROM 0xB2: bits 7 and 6 = 10: ours; bits 5-4 the scope's colour in fives, turned by 2 (until 2026-12-26 what the pictures of the sound followed), so that 0xA0-0xAF of earlier builds is 0; bit 0 large names, bit 1 busy lock, bits 2-3 the glyph code's upper two bits.
   0x809EEA, EEPROM 0xD6: bit 7 = B's frequency colour was chosen, bits 0-5 its number (mods/c/body_send.c); bit 6 LEVEL is on (mods/level.py).  Blank (0xFF) = neither.
   0x809EDA, EEPROM 0xC6: bits 7-4 = 10, 11 or 12: ours, and how fast the band scope goes (0 NORMAL, 1 FAST, 2 FASTEST; mods/scopemenu.py); the rest the activity view (mods/activity.py): bit 0 it is on; bit 1 Yaesu's scope screen has still to be opened for it, bit 2 to be closed; bit 3 that was open before.
   Glyph code: 0 = never chosen, the build's own; else the choice + 1.  A choice is 0 = none, 1-44 = the glyph. */
#define SCOPE_BYTE (*(volatile unsigned char *)0x809EB7)
#define FLAG_BYTE (*(volatile unsigned char *)0x809EC6)
#define COLOUR_BYTE (*(volatile unsigned char *)0x809EEA)
#define VIEW_BYTE (*(volatile unsigned char *)0x809EDA)
#define SPEEDS 3
/* 0x800033, EEPROM 0x2B3, in the page of the menu's settings: 0xA0 + the look of the screen (mods/style.py); anything else = DARK, as after a reset */
#define STYLE_BYTE (*(volatile unsigned char *)0x800033)
static inline int style(void) { int n = STYLE_BYTE ^ 0xA0; return n < 10 ? n : 0; }
/* 0x800032, EEPROM 0x2B2, beside it: 0xA0 + what the page of the SCOPE key shows (mods/visual.py); anything else = the band scope */
#define VISUALS 5
#define VISUAL_BYTE (*(volatile unsigned char *)0x800032)
static inline int visual(void) { int n = VISUAL_BYTE ^ 0xA0; return n < VISUALS ? n : 0; }
static inline int view_ours(void) { int n = VIEW_BYTE >> 4; return n >= 10 && n < 10 + SPEEDS; }
static inline int scope_speed(void) { return view_ours() ? (VIEW_BYTE >> 4) - 10 : 0; }
static inline int view(void) { return view_ours() ? VIEW_BYTE & 15 : 0; }
static inline void set_view(int v) { VIEW_BYTE = (10 + scope_speed()) << 4 | v; }
static inline void set_scope_speed(int n) { VIEW_BYTE = (10 + n) << 4 | view(); }
static inline int level_on(void) { return COLOUR_BYTE & 64 && (COLOUR_BYTE & 63) != 63; }
static inline void set_level(int on) { COLOUR_BYTE = ((COLOUR_BYTE & 63) != 63 ? COLOUR_BYTE & 0xBF : 0) | on << 6; }
static inline void set_colour(int n) { COLOUR_BYTE = 0x80 | level_on() << 6 | n; }
static inline int scope_ours(void) { return SCOPE_BYTE & 0x80 && (SCOPE_BYTE & 7) < 5; }
static inline int scope_low(void) { return scope_ours() ? SCOPE_BYTE & 7 : 0; }
static inline int flags_ours(void) { return (FLAG_BYTE & 0xC0) == 0x80; }
static inline int flags(void) { return flags_ours() ? FLAG_BYTE : 0xA0; }
#ifdef SCOPES                                            /* how many colours the band scope has; kept is how far one stands behind the build's own, SCOPE_FIRST (mods/scopemenu.py) */
static inline int scope_colour(void)
{
    int c = scope_low() + 5 * ((flags() >> 4 & 3) ^ 2);
    c = (c < SCOPES ? c : 0) + SCOPE_FIRST;
    return c < SCOPES ? c : c - SCOPES;
}
static inline void set_scope_colour(int n)
{
    n -= SCOPE_FIRST; if (n < 0) n += SCOPES;
    SCOPE_BYTE = (scope_ours() ? SCOPE_BYTE & 0xF8 : 0xA0) | n % 5;
    FLAG_BYTE = (flags() & 0xCF) | ((n / 5) ^ 2) << 4;
}
#endif
#define OWN_AT(a) (*(volatile unsigned char *)(a))
static inline int sending(void) { return (OWN_AT(0x8009E0) | OWN_AT(0x8009F0)) & 128; }
#ifdef GLYPHS                                            /* how many choices, none among them */
static inline int glyph(void)
{
    int c = scope_ours() ? ((SCOPE_BYTE >> 4 & 7) ^ 2) | (SCOPE_BYTE & 8) : 0;
    if (flags_ours()) c |= (FLAG_BYTE & 12) << 2;
    return c && c <= GLYPHS ? c - 1 : GLYPH_FIRST;
}
static inline void set_glyph(int n)
{
    n++;
    SCOPE_BYTE = 0x80 | ((n & 7) ^ 2) << 4 | (n & 8) | scope_low();
    FLAG_BYTE = (flags() & 0xF3) | (n >> 2 & 12);
}
#endif
