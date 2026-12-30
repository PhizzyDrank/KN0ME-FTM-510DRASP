/* Panel (SUB): the main screen's small letters (mods/mainscreen.py), and points mixed over what is there. */
#define SCREEN (*(u16 *volatile *)(*(u32 *)0x5C210 + 12))
struct font { u8 capital, space; u16 z; const u8 *dots[2]; struct { u16 at; u8 w, step; s8 x, y; u8 h, z; } c[96]; };      /* two points a byte, each row whole bytes; y from the capitals' top; the second half of the characters stands elsewhere */

static void dot(u16 *p, int v, unsigned c)               /* v 0-64 over what is there */
{
    if (!v) return;
    if (v == 64) { *p = c; return; }
    unsigned o = *p; int r = o >> 11, g = o >> 5 & 63, b = o & 31;
    r += (((int)(c >> 11) - r) * v + 32) >> 6; g += (((int)(c >> 5 & 63) - g) * v + 32) >> 6; b += (((int)(c & 31) - b) * v + 32) >> 6;
    *p = r << 11 | g << 5 | b;
}

#ifndef NO_LETTERS
static void half(u16 *p, const u8 *d, int i, unsigned c) { dot(p + i, ((i & 1 ? d[i >> 1] >> 4 : d[i >> 1] & 15) * 273 + 32) >> 6, c); }      /* point i of a stored row */
#endif
