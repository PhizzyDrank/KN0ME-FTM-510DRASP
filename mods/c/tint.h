/* Recolours a picture that the firmware has unpacked: greys become the same shade of a run of four colours, top to foot. */
typedef unsigned char u8; typedef unsigned short u16;
struct picture { u16 w, h; const u16 *data; u8 format, z[3]; };
extern const u8 stops[][4][3];                          /* top, middle above, middle below, foot; mods/freqmenu.py */
extern const u8 count;

static void tint(u16 *to, int w, int h, int first, int whole, unsigned n)
{
    const u8 (*s)[3] = stops[n];
    for (int y = 0; y < h; y++) {
        int v = whole ? y * 41 / (h - 1) : y + first, k = 0, c[3];
        if (v > 41) v = 41;
        if (v >= 21) { v -= 21; k = 2; }
        for (int i = 0; i < 3; i++) c[i] = (s[k][i] * (20 - v) + s[k + 1][i] * v) / 20;
        for (int x = 0; x < w; x++, to++) {
            int g = *to >> 5 & 63;                       /* the edge pixels are greys */
            *to = (c[0] * g / 63 >> 3) << 11 | (c[1] * g / 63 >> 2) << 5 | c[2] * g / 63 >> 3;
        }
    }
}
