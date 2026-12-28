/* Panel (SUB): while a text stands in the frequency's place (a C4FM caller, a room), the channel's name stays in Yaesu's small line; bigname_panel.c would lay it over the text.
   Bit 0 of SHOWN is Yaesu's own mark for that.  A piece of its own, because bigname_panel.c lies in flash that must stay byte for byte as on the radio. */
typedef unsigned char u8;
#define SHOWN ((volatile u8 *)0x5C002)                   /* [band] bit 0: text, not a frequency; bit 1: a name to show */
#define NAME(b) ((const volatile u8 *)0x5BFFB + 32 * (b))
extern void big_name(int x, int y, const volatile u8 *, int), old_name(int x, int y, const volatile u8 *, int);

void call(int x, int y, const volatile u8 *text, int n)
{
    for (int b = 1; b < 3; b++) {
        int i = 0;
        if (!(SHOWN[b] & 1) || text == NAME(3 - b)) continue;
        while (i < 32 && text[i] == NAME(b)[i]) i++;     /* some layouts hand over a copy */
        if (i == 32) { old_name(x, y, text, n); return; }
    }
    big_name(x, y, text, n);
}
