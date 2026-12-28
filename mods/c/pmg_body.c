/* Body (MAIN), PMG (mods/pmg.py): the names and modes of the five channels for the panel's page, the questions before one is taken out or replaced, and the settings saved at once.
   Yaesu's own routines add, remove and choose; they are only asked again after OK. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned u32;
#define AT(a) (*(volatile u8 *)(a))
#define AT32(a) (*(volatile u32 *)(a))
#define AT16(a) (*(volatile u16 *)(a))
#define RAW 0x807000                                     /* the panel message; its second copy */
#define COPY 0x1A4
#define SHOWN (AT(RAW + 0xC4) == 0xF1 && AT(RAW + 0xC5) == 0x25)      /* the PMG page is on the screen */
#define FLAGS AT(0x809F0F)                               /* EEPROM 0xFB: bit 1 PMG is on, bit 2 transmitting follows the call */
#define A_SELECTED (AT(0x809EFD) & 64)
#define CHOSEN(a) AT16((a) ? 0x809EE2 : 0x809EF2)
#define STORE ((const volatile u8 *)0x8008D8)            /* five channels of 16 bytes: bit 7 valid, bit 4 a memory channel, whose number is in bytes 2 and 3 */
#define TICK AT(0x809BFF)                                /* counts four a second */
#define EVENTS AT(0x809AB3)                              /* bit 0 the DIAL, 3 a long press, 5 a short one */
#define CODE AT(0x809A90)                                /* whose */
#define KEY_PMG 34
#define KEYS (AT(0x8076B9) << 8 | AT(0x8076BA))          /* the panel's keys as they are, one bit each */
#define KEY_DIAL 0x10
#define FINGER ((const volatile u8 *)0x8076BD)           /* x, y: seven bits each; 0 = none */
#define POPUP AT(0x809C20)                               /* number of the pop-up; its time; bit 6: there is one */
#define POPUP_TIME AT(0x809C13)
#define POPUP_ON AT(0x809E71)
#define ASK 200                                          /* a number that Yaesu does not have */
enum { REMOVE = 1, REPLACE };
struct own { u32 valid; u8 name[5][16], mode[5], link[5][2], known; u8 kind, yes, go, down, up, mute, was, left, freq[8]; u16 x, y, at_x, at_y, rest, longest; u8 saved, saved_a, saved_b, pending, since, shown, volume, turned; };
#define OWN ((struct own *)0x4E00)                       /* RAM that Yaesu neither uses nor clears */
#define VALID 0x504D4731
extern const u8 said[2][22];
extern void read(void), changed(void), beep(void), turned(void);

static int asking(void) { return POPUP_ON & 64 && POPUP == ASK; }

/* 16 bytes of the EEPROM by Yaesu's routine, which is done when it comes back.  names: the upper half */
static void fetch(void *to, int at, int names)
{
    u32 p = AT32(0x8004B0); u16 a = AT16(0x80A508); u8 way = AT(0x809E56) & 4, half = AT(0x809E5F) & 1;
    AT32(0x8004B0) = (u32)to; AT16(0x80A508) = at;
    AT(0x809E56) &= ~4;                                  /* this bit set: the same routine WRITES */
    if (names) AT(0x809E5F) |= 1; else AT(0x809E5F) &= ~1;
    read();
    AT(0x809E5F) = (AT(0x809E5F) & ~1) | half; AT(0x809E56) = (AT(0x809E56) & ~4) | way;
    AT32(0x8004B0) = p; AT16(0x80A508) = a;
}

static int mode_of(const volatile u8 *r, int linked)     /* 1 FM, 2 AM, 5 DN: Yaesu's numbers in the message */
{
    if (r[7] & 64) return 5;
    if (linked) return r[0] & 16 ? 2 : 1;
    return (r[2] & 15) == 1 && r[3] >= 0x08 && r[3] < 0x37 ? 2 : 1;      /* the aircraft band; what else the MODE key chose is not kept */
}

/* one channel in each round: its name from the memory */
static void learn(void)
{
    struct own *o = OWN; int i = o->known & 7;
    if (i > 4) i = 0;
    o->known = (o->known & 0xF8) | (i + 1);
    const volatile u8 *r = STORE + 16 * i; int linked = (r[0] & 0x90) == 0x90;
    if (!linked) { for (int k = 0; k < 16; k++) o->name[i][k] = 0; o->link[i][0] = 0xFF; o->mode[i] = mode_of(r, 0); return; }
    if (o->link[i][0] == r[2] && o->link[i][1] == r[3]) return;
    u8 rec[16]; int n = r[2] << 8 | r[3];
    fetch(rec, 0x800 + 16 * n, 0); o->mode[i] = mode_of(rec, 1);
    fetch(o->name[i], 16 * n, 1);
    for (int k = 0, end = 0; k < 16; k++) { u8 c = o->name[i][k]; if (c < 32 || c > 126) end = 1; if (end) o->name[i][k] = 0; }
    for (int k = 15; k >= 0 && o->name[i][k] <= ' '; k--) o->name[i][k] = 0;
    o->link[i][0] = r[2]; o->link[i][1] = r[3];
}

static void tell(int at, int v) { AT(RAW + at) = v; AT(RAW + COPY + at) = v; }

static void send(void)
{
    struct own *o = OWN; int a = A_SELECTED, sel = AT(RAW + 0xC8), live = AT(a ? RAW + 4 : RAW + 5) & 7, v = AT(a ? RAW + 13 : RAW + 14);
    if (v != o->volume) { if (o->shown) { o->turned = TICK ? TICK : 255; } o->volume = v; }
    if (o->turned && (u8)(TICK - o->turned) > 6) o->turned = 0;      /* 0: not at all */
    o->shown = 1;
    for (int i = 0; i < 5; i++) {
        for (int k = 0; k < 16; k++) tell(0x103 + 16 * i + k, o->name[i][k]);
        tell(0x153 + i, sel == i + 1 && live ? live : o->mode[i]);
    }
    tell(0x158, 0x5A); tell(0x159, o->turned ? 128 | v : 0); tell(0x15A, AT(a ? RAW + 11 : RAW + 12));      /* the level: while he transmits, his power */
    tell(0x15B, AT(0x809E8B) & 32 ? AT(0x809E05) + 1 : 0);      /* what he has stopped on: a weak call opens the squelch before it moves the bar */
}

static void digits(u8 *to, const volatile u8 *r)         /* Yaesu's record: 100 MHz in byte 2, then two digits each; 2.5 and 5 kHz are the upper bits of byte 2 */
{
    int k = r[2] >> 6;
    to[0] = '0' + (r[2] & 15); to[1] = '0' + (r[3] >> 4); to[2] = '0' + (r[3] & 15); to[3] = '.'; to[4] = '0' + (r[4] >> 4); to[5] = '0' + (r[4] & 15);
    to[6] = k & 2 ? k & 1 ? '7' : '5' : k ? '2' : '0'; to[7] = k & 1 ? '5' : 0;
}

/* Yaesu has just written his pop-up into the message (its number in r14): ours instead, which the panel draws itself (mods/c/skin.c) */
int popup(void)
{
    struct own *o = OWN; int n = POPUP;
    if (n != ASK) return n;
    int i = o->left; tell(0x97, 9); tell(0x98, 0x51); tell(0x99, o->kind | o->yes << 4);
    u8 f[8]; digits(f, STORE + 16 * i);
    for (int k = 0; k < 16; k++) tell(0x9A + k, o->name[i][0] ? o->name[i][k] : k < 8 ? f[k] : 0);
    for (int k = 0; k < 8; k++) tell(0xAA + k, o->kind == REPLACE ? o->freq[k] : 0);
    return n;
}
__asm__(".global _popups\n_popups: push.l r1\n pushm r2-r5\n push.l r15\n bsr.a _popup\n mov.l r1, r14\n pop r15\n popm r2-r5\n pop r1\n rts\n");

static void ask(int kind)
{
    struct own *o = OWN;
    o->kind = kind; o->yes = 0; o->down = o->up = o->mute = 0; o->longest = o->rest = 0; o->left = kind == REMOVE ? CHOSEN(A_SELECTED) & 7 : 0;
    if (kind == REPLACE) digits(o->freq, (const volatile u8 *)AT32(0x8004B0));
    if (o->left > 4) o->left = 0;
    POPUP = ASK; POPUP_TIME = 30; POPUP_ON |= 64; beep();
}

/* called where Yaesu's routines begin that take the chosen channel out, or find the place for another one.  1: not yet, first the question */
int may_remove(void) { if (OWN->go == (REMOVE | 128)) return 0; ask(REMOVE); return 1; }
int may_add(void)
{
    if (OWN->go == (REPLACE | 128)) return 0;
    for (int i = 0; i < 5; i++) if (!(STORE[16 * i] & 128)) return 0;
    ask(REPLACE); return 1;
}
__asm__(".global _removing\n_removing: bsr.a _may_remove\n cmp #0, r1\n beq 1f\n rts\n1: push.l r6\n sub #8, r0\n bra.a _remove_on\n"
        /* the place is asked for in the middle of a routine that ends in rtsd #16, r6-r6 */
        ".global _adding\n_adding: bsr.a _may_add\n cmp #0, r1\n beq 1f\n add #4, r0\n rtsd #16, r6-r6\n1: sub #12, r0\n mov.l #0x8008D8, r14\n bra.a _add_on\n");

static void forget(int bit) { EVENTS &= ~(1 << bit); if (bit) { AT(0x809E57) &= ~8; AT(0x809E81) &= ~64; } }

static void answer(int yes)
{
    struct own *o = OWN;
    POPUP_TIME = 1; POPUP = 0; POPUP_ON &= ~64; o->mute = 1; o->was = TICK;
    AT(0x809A83) |= 0x90;                                /* the page again */
    if (yes) o->go = o->kind;
}

/* While a pop-up is open Yaesu gives every key the same number: they are looked at in the panel's own packet.  A key counts once all have been up; a finger when it goes,
   and where it rested longest: its place comes and goes in four parts, and halfway CANCEL looks like the other key */
static void question(void)
{
    struct own *o = OWN; int x = FINGER[0] << 7 | FINGER[1], y = FINGER[2] << 7 | FINGER[3], keys = KEYS, yes = -1;
    POPUP_TIME = 30;
    if (EVENTS & 1) { forget(0); turned(); o->yes = AT(0x809E5E) >> 3 & 1; }      /* to the left: the left one */
    if (x && y) {
        if (x != o->at_x || y != o->at_y) { o->at_x = x; o->at_y = y; o->rest = 0; }
        if (o->rest < 0xFFFF) o->rest++;
        if (o->rest > o->longest) { o->longest = o->rest; o->x = x; o->y = y; }
        o->down = 1;
    }
    else if (o->down && !(x | y)) {
        o->down = 0; o->longest = o->rest = 0;
        if (o->y >= 128 && o->y < 187) { if (o->x >= 37 && o->x < 160) yes = 1; else if (o->x >= 160 && o->x < 283) yes = 0; }
    }
    if (!keys) o->up = 1; else if (o->up) yes = keys == KEY_DIAL && o->yes;
    if (EVENTS & 0x20) forget(5);
    if (EVENTS & 8) forget(3);
    if ((AT(0x8009E0) | AT(0x8009F0)) & 128) yes = 0;    /* he transmits */
    if (yes >= 0) answer(yes);
}

/* What was chosen by hand is saved when it has rested for half a second; what follows a call is not: that would wear the memory out, and Yaesu saves it when the supply goes */
static void keep(void)
{
    struct own *o = OWN; u8 f = FLAGS & 6, a = CHOSEN(1), b = CHOSEN(0), now = TICK;
    if (f & 4) { a = o->saved_a; b = o->saved_b; }
    if (!(f & 2)) { a = o->saved_a; b = o->saved_b; }
    if (f == o->saved && a == o->saved_a && b == o->saved_b) { o->pending = 0; return; }
    if (!o->pending) { o->pending = 1; o->since = now; return; }
    if ((u8)(now - o->since) < 3) return;
    o->saved = f; o->saved_a = a; o->saved_b = b; o->pending = 0; changed();
}

/* DIAL held: the mode has just changed, and Yaesu waits until his message has gone.  Saved before that */
void toggled(void) { struct own *o = OWN; AT(0x809BFB) = 0; o->saved = FLAGS & 6; if (!(o->saved & 4)) { o->saved_a = CHOSEN(1); o->saved_b = CHOSEN(0); } o->pending = 0; changed(); }

/* A fourth row on the page of menu item 22: the same setting as holding DIAL.  Yaesu has just put the page together, a row in 22 places: 0 if there is one (2: it is being changed), a word of 12 letters, its value in 9 */
#define ROW_FOUR ((volatile u8 *)0x808BCA)
void line_four(void)
{
    if (AT(0x809ABA) != 21 || AT(RAW + 0xC4) != 0xF3 || AT(0x809AB9) < 3) return;
    for (int i = 0; i < 22; i++) ROW_FOUR[i] = said[FLAGS >> 2 & 1][i];
    if (AT(0x809AB9) == 4 && AT(0x809ABB) == 3) ROW_FOUR[0] = 2;      /* its value is being changed */
}

/* the knob while that row is being changed: to the right on, to the left off */
void follow(void)
{
    struct own *o = OWN; int on = !(AT(0x809E5E) >> 3 & 1);
    if ((FLAGS >> 2 & 1) == on) return;
    if (on) FLAGS |= 4; else FLAGS &= ~4;
    o->saved = FLAGS & 6; o->saved_a = CHOSEN(1); o->saved_b = CHOSEN(0); o->pending = 0; beep(); changed();
}
__asm__(".global _pages\n_pages: pushm r1-r5\n bsr.a _line_four\n popm r1-r5\n movu.b 10742[r6], r14\n rts\n"
        ".global _turns\n_turns: movu.b 39543[r6], r14\n cmp #3, r14\n bne.b 1f\n bsr.a _follow\n bra.a _turns_end\n1: bra.a _turns_on\n");

/* in every round of Yaesu's main loop, before he looks at keys and knobs */
void round(void)
{
    struct own *o = OWN;
    if (o->valid != VALID) {
        for (u32 i = 0; i < sizeof *o; i++) ((u8 *)o)[i] = 0;
        for (int i = 0; i < 5; i++) o->link[i][0] = 0xFF;
        o->saved = FLAGS & 6; o->saved_a = CHOSEN(1); o->saved_b = CHOSEN(0); o->valid = VALID;
    }
    if (o->go & 128 && !(EVENTS & 8)) o->go = 0;         /* he has had it */
    if (asking()) question();
    else if (o->mute && !o->go) {                        /* the finger or key that answered means nothing else */
        if (KEYS | FINGER[0] | FINGER[1] | FINGER[2] | FINGER[3]) o->was = TICK;
        if (EVENTS & 0x28) { forget(3); forget(5); }
        if ((u8)(TICK - o->was) > 1) o->mute = 0;
    }
    if (o->go && !(o->go & 128)) {                       /* OK: the key once more, as soon as Yaesu takes keys again */
        if (!(AT(0x809E5C) & 2)) { o->go |= 128; CODE = KEY_PMG; EVENTS |= 8; }
        else if ((u8)(TICK - o->was) > 8) o->go = 0;
    }
    if (FLAGS & 2 || asking()) learn();
    if (SHOWN) send();
    else if (o->shown) { o->shown = 0; o->turned = 0; for (int i = 0; i < 5; i++) o->link[i][0] = 0xFF; if (AT(RAW + 0x158) == 0x5A) for (int i = 0x103; i < 0x15C; i++) tell(i, 0); }
    keep();
}
__asm__(".global _rounds\n_rounds: push.l r6\n bsr.a _round\n pop r6\n sub #4, r0\n mov.l #0x809AB3, r14\n bra.a _round_on\n");
