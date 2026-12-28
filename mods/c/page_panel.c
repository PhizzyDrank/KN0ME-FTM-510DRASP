/* Panel (SUB): the pages behind the setup menu's items with '>': three rows with an explanation below, in place of four rows (mods/helptext.py, mods/pagewords.py).
   The body still sends four rows and which one is chosen.  The record is found by the item's number in the heading, the explanation by how the row's name begins and, while its value is being
   changed, by the value.  An item without a record keeps its four rows, and so does every page that is not of the setup menu.
   A touch does nothing on these pages in Yaesu's program, so it need not know of the rows' new places. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned u32;
#define PAGE ((volatile u8 *)0x5BFBC)                    /* the painter's copy of the body's message */
#define CHOSEN PAGE[195]
#define TENS PAGE[197]
#define UNITS PAGE[198]
#define ROWS (PAGE + 232)
#define TOP 72
#define NEXT 42
/* a row in the message: its length; where its flags are (2: being changed, 64: empty); name and value, their most letters, 0 = none.  wide: 1 if letters are always two bytes, low one first */
struct form { u8 step, flags, name, names, value, values, wide; };
extern const struct form forms[];
extern void (*const one[])(int x, int x_value, int y, int row), (*const all[])(void);      /* Yaesu's: draws one row; repaints all rows */
extern const struct { u32 item; const u8 *record; } pages[];                               /* the last one has item 0 */
extern const u8 *unpack(const u8 *, u8 *);
extern void say(const u8 *, int y), fill(int x, int y, int w, int h, int colour), unmark(int bit);

static const u8 *record(void)
{
    int t = TENS, n = (t == 100 ? 0 : t * 10) + UNITS;
    if (UNITS > 9 || !n) return 0;
    for (int i = 0; pages[i].item; i++) if (pages[i].item == n) return pages[i].record;
    return 0;
}
/* up to the last one that is not empty: there may be a hole, REAR TONE while FRONT TONE is OFF */
static int count(const struct form *f) { int n = 4; while (n && ROWS[(n - 1) * f->step + f->flags] & 64) n--; return n; }

static int letter(int c)                                 /* Yaesu's code: 0-9, A-Z, a-z, then the signs in ASCII's order */
{
    if (c < 10) return c + '0';
    if (c < 36) return c - 10 + 'A';
    if (c < 62) return c - 36 + 'a';
    if (c < 77) return c - 62 + 33;
    if (c < 84) return c - 77 + 58;
    if (c < 90) return c - 84 + 91;
    return c < 94 ? c - 90 + 123 : ' ';
}
/* a name or a value without the blanks around it */
static void field(const volatile u8 *p, int most, int coded, int wide, u8 *to)
{
    int n = 0, i, c;
    for (i = 0; i < most; i++) {
        if (coded) c = letter(p[i]);
        else if (wide) c = p[2 * i + 1] ? 127 : p[2 * i];
        else { if (2 * i >= most) break; c = p[2 * i] ? 127 : p[2 * i + 1]; }
        if (c < ' ') c = ' ';
        if (n || c != ' ') to[n++] = c;
    }
    while (n && to[n - 1] == ' ') n--;
    to[n] = 0;
}
static int begins(const u8 *text, const u8 *with) { while (*with && *with != '*') if (*text++ != *with++) return 0; return 1; }
static int fits(const u8 *text, const u8 *with) { int n = 0; while (with[n] && with[n] != '*') n++; return begins(text, with) && (with[n] || !text[n]); }

/* a record: name, explanation, then value, explanation ..., an empty text; after the last row another empty one */
static const u8 *words(const struct form *f, const u8 *p)
{
    u8 text[TEXT_MOST], name[20], value[20]; const volatile u8 *row = ROWS + CHOSEN * f->step; int flags = row[f->flags];
    field(row + f->name, f->names, !f->wide && !(flags & 16), f->wide, name); field(row + f->value, f->values, !f->wide && !(flags & 4), f->wide, value);
    for (;;) {
        const u8 *about = unpack(p, text), *help;
        if (!text[0]) return 0;
        int here = text[0] == '?' || begins(name, text);
        p = unpack(about, text);
        for (;;) {
            help = unpack(p, text);
            if (!text[0]) { p = help; break; }
            if (here && flags & 2 && f->values && fits(value, text)) return help;
            p = unpack(help, text);
        }
        if (here) return about;
    }
}

/* Yaesu's painter of the four rows */
void rows(int x, int x_value, int y, int kind)
{
    const struct form *f = &forms[kind]; const u8 *p = record(); u8 kept[40]; int n = count(f), at = CHOSEN, first, i, k = f->step;
    if (!p) { for (i = 0; i < 4; i++) one[kind](x, x_value, y + NEXT * i, i); return; }
    first = n > 3 && at > 1;
    if (first) {                                         /* the first row is out of sight: the others move up while they are drawn */
        for (i = 0; i < k; i++) kept[i] = ROWS[i];
        for (i = 0; i < 3 * k; i++) ROWS[i] = ROWS[i + k];
        CHOSEN = at - 1;
    }
    for (i = 0; i < 3; i++) one[kind](x, x_value, y + NEXT * i, i);
    if (first) {
        for (i = 3 * k - 1; i >= 0; i--) ROWS[i + k] = ROWS[i];
        for (i = 0; i < k; i++) ROWS[i] = kept[i];
        CHOSEN = at;
    }
    fill(0, TOP + 3 * NEXT, 320, NEXT, 0);
    if (at < n && (p = words(f, p))) say(p, TOP + 3 * NEXT + 3);
}
#define ROWS_OF(n) __asm__(".global _rows_" #n "\n_rows_" #n ": mov.l #" #n ", r4\n bra.a _rows\n");
ROWS_OF(0) ROWS_OF(1) ROWS_OF(2) ROWS_OF(3) ROWS_OF(4)

/* Yaesu's painters of a single row: all of them, because they move and the explanation goes with them */
void row(int kind) { for (int i = 6; i < 10; i++) unmark(i); all[kind](); }
#define ROW_OF(n) __asm__(".global _row_" #n "\n_row_" #n ": mov.l #" #n ", r1\n bra.a _row\n");
ROW_OF(0) ROW_OF(1) ROW_OF(2) ROW_OF(3) ROW_OF(4)
