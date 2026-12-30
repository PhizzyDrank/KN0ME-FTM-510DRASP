/* Panel: which look the screen has (mods/style.py), 0 = DARK, 1-4 dark ones, 5-9 light ones; the body sends it in the upper two bits of each of the frequencies' colours (mods/c/body_send.c).
   Everything is painted in DARK's colours.  mods/c/style_panel.c turns them into the others' on their way to the display. */
#define STYLE (*(volatile unsigned char *)0xE168 >> 6 | (*(volatile unsigned char *)0xE16B >> 6) << 2)
#define LIGHT (STYLE > 4)
/* The rows of a key, 15 of them by number: almost-blacks, for which the other looks have shades of their own.  DARK paints real ones instead */
#define FACE(n) (((n) >> 3) << 11 | ((n) >> 1 & 3) << 5 | ((n) & 1))
static inline unsigned face(int j, int h) { return j == h - 1 ? FACE(15) : j == 1 ? FACE(1) : FACE(2 + 12 * j / (h - 1)); }
