/* Panel (SUB): a named memory channel shows its name large where the frequency stands, and the frequency small where the name stood.
   Stands before Yaesu's two routines that draw them; all layouts with both draw the frequency at 35,83 and the name at 35,52. */
#include "tint.h"
#define COLOUR (*(volatile u8 *)0xE168 & 63)
#ifdef GLYPHS                                            /* above bit 0 the glyph (mods/glyphmenu.py); without it the code stays byte for byte as on the radio */
#define BIG (*(volatile u8 *)0xE169 & 1)
#else
#define BIG (*(volatile u8 *)0xE169)
#endif
#define BAND (*(volatile u8 *)0xE4EB)                    /* 1 or 2 while Yaesu draws digits */
#define SHOWN ((volatile u8 *)0x5C002)                   /* [band] bit 1: this band has a name to show */
#define NAME(b) ((const volatile u8 *)0x5BFFB + 32 * (b)) /* 16 characters, high byte first */
#define DIGIT(b) ((const volatile u8 *)0x5C04F + 12 * (b))
extern void clear(int x, int y, int w, int h);
extern void letter(struct picture *, int font, int c);
extern void blit(int x, int y, const struct picture *, int);
extern void old_digits(int x, int y, int style);
extern void only_name(void);
extern void name_and_digits(void);
extern void old_name(int x, int y, const volatile u8 *, int);

__asm__(".global _old_digits\n_old_digits:\n add #-48, r0, r0\n mov.w r1, 46[r0]\n bra.a _digits_on\n"
        ".global _old_name\n_old_name:\n add #-20, r0, r0\n mov.w r1, 18[r0]\n bra.a _name_on\n");

static int length(int b)
{
    int n = 16;
    while (n && (NAME(b)[2 * n - 1] == ' ' || !NAME(b)[2 * n - 1])) n--;
    return n;
}

static int wanted(int b) { return BIG == 1 && (b == 1 || b == 2) && SHOWN[b] & 2 && length(b); }

/* The two large alphabets stand on Yaesu's orange and grey: make that black. */
static void lift(u16 *to, int font, int n)
{
    for (int i = 0; i < n; i++) {
        int g = font == 40 ? (to[i] & 31) * 2 : ((to[i] >> 5 & 63) - 13) * 5 / 4;
        if (g < 0) g = 0;
        if (g > 61) g = 63;
        to[i] = (g >> 1) << 11 | g << 5 | g >> 1;
    }
}

static int put(int x, int y, int font, int c, int colour)
{
    struct picture p;
    p.data = 0; p.w = 0;
    if (c <= ' ' || c > '~') return x + (font == 40 ? 20 : 13);
    letter(&p, font, c);
    if (!p.data || !p.w || p.w > 40) return x + 13;
    if (x + p.w > 320) return x;
    p.format = 0;
    u16 *to = (u16 *)p.data;
    if ((unsigned)to >> 24 != 7) return x + p.w;                 /* unpacked into RAM, always */
    if (font != 30) lift(to, font, p.w * p.h);
    if (colour) tint(to, p.w, p.h, 0, 1, colour);
    blit(x, y, &p, 0);
    return x + p.w;
}

static void paint(int b)
{
    int n = length(b), font = n > 14 ? 33 : 40, x = 35, colour = COLOUR;
    if (!TINT || colour >= count) colour = 0;
    clear(26, 83, 294, 42);
    clear(35, 52, 224, 28);
    if (n > 14) x = 30;
    for (int i = 0; i < n; i++) x = put(x, font == 40 ? 85 : 90, font, NAME(b)[2 * i] ? '?' : NAME(b)[2 * i + 1], colour);
    x = 35;
    for (int i = 0; i < 8; i++) {
        int d = DIGIT(b)[i];
        if (i == 3) x = put(x, 54, 30, '.', 0);
        if (d < 10) x = put(x, 54, 30, '0' + d, 0);
        else if (d == 202) x = put(x, 54, 30, '-', 0);
    }
}

void digits(int x, int y, int style)
{
    if (x == 35 && y == 83 && !style && wanted(BAND)) paint(BAND);
    else old_digits(x, y, style);
}

void name(int x, int y, const volatile u8 *text, int n)
{
    if (BIG == 1 && x == 35 && y >= 52 && y <= 56 && n == 16)                /* some layouts hand over a copy: which band's is it? */
        for (int b = 1; b < 3; b++) {
            int i = 0;
            while (i < 32 && text[i] == NAME(b)[i]) i++;
            if (i == 32 && wanted(b)) { paint(b); return; }
        }
    old_name(x, y, text, n);
}

/* The name alone has changed: Yaesu opens a window for its small line only.  Ours needs the frequency's place too. */
void changed(void) { if (BIG == 1) name_and_digits(); else only_name(); }
