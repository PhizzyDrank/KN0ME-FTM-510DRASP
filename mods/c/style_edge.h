/* For mods/c/style_panel.c and style_edge.c: five rows of the picture around the one being turned, and how bright each point is, in quick RAM; each point is fetched from the slow one only once */
#define ROWS ((u16 *)0x7D000)
#define LITS ((u8 *)0x7C800)                             /* behind KNOWN; below 0x7C000 is level_panel.c's, activity_panel.c's and skin.c's */
#define ACROSS 3                                         /* how far an edge is followed to either side, */
#define DOWN 2                                           /* and up and down */
#define FIFTH(y) ((y) - 5 * ((y) * 205 >> 10))           /* y % 5 for a row of the screen, without a division */
#define ROW(y) (ROWS + 320 * FIFTH(y))
#define LIT(y) (LITS + 320 * FIFTH(y))
#define BRIGHT(c) (((c) >> 11) * 2 + ((c) >> 5 & 63) + ((c) & 31) * 2)
#define STEP 12                                          /* less between the two sides is no edge but a shading */
/* k is what lies between p and q, neither of them equal to it: an edge, or a line too thin to be dark all the way, in a letter or a glyph */
#define BESIDE(p, q) (((p) < k) != ((q) < k) ? (p) - (q) >= STEP || (q) - (p) >= STEP : (p) > k && k > 45)
#define HIS ((const u16 *)0x704B000)
#define OURS ((u16 *)0x70C0000)                          /* his end at 0x70BB800; the room for a second picture right behind the first gets five rows of the function list, which he paints below the screen's edge */
#define HALF 0x40000                                     /* 512 KB, in points */
struct window { u8 state, number; u16 x, y, w, h, spare; const u16 *from; };
