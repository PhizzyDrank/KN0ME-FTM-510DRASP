/* Body (MAIN), the activity view: keeps the list, whatever screen is shown, and opens and closes Yaesu's scope screen for it (mods/activity.py). */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned u32;
#include "own.h"
#include "line.h"
#include "activity.h"
#define AT(a) (*(volatile u8 *)(a))
#define BAND(b) ((volatile u8 *)0x8009E0 + 16 * (b))     /* Yaesu's record: [0] bit 7 transmitting, bit 4 AM; [1]-[3] the frequency; [12] bit 1 C4FM is coming in; [13] bit 6 open, with the right tone */
#define STRENGTH(b) AT(0x800A9A + 16 * (b))              /* 0-10, as on the meter */
#define CALLER(b) ((volatile u8 *)0x808D36 + 30 * (b))   /* the callsign as he sends it to the panel: ten codes behind a sign and the '>' */
#define QUARTERS AT(0x809BFF)                            /* counts four a second */
#define SELECTED (AT(0x809EFD) & 64 ? 0 : 1)
#define LEVELS ((volatile u8 *)0x8070CC)                 /* the scope's part of the message to the panel, and its copy */
#define COPY ((volatile u8 *)0x807270)
#define KEPT 16
#define EACH 8                                           /* quarters of a second in a bar, until the row is full */
#define START 2                                          /* shorter ones are not listed */
#define PAUSE 4                                          /* a gap up to this, in a car, is still the same one */
#define NOTHING 100                                      /* Yaesu's code for an empty place */
#define MARK 0x41435431
struct row { u32 where; u8 kind, count, slow, name[LETTERS], bar[BARS]; };      /* slow: each bar stands for EACH << slow */
struct band { u8 live, open, shut, plain, named; u16 sum, n; };                 /* live: its row's number + 1 */
struct own { u32 mark; u8 clock, head, turn; struct band band[2]; struct row row[KEPT]; };
#define OWN ((struct own *)0x4900)                       /* RAM that Yaesu neither uses nor clears */
extern void old_work(void), key(void), old_upper(void), old_lower(void);

#define EVENTS AT(0x809AB3)                              /* what has happened to the keys and waits for him: bit 5 one was pressed, bit 3 held */
#define KEY_CODE AT(0x809A90)                            /* which */
#define KEYS AT(0x8076B9)                                /* the panel's keys that are down: bit 2 DISP */
extern void next(void), changed(void), old_step(void), show(const u8 *);
extern const u8 labels[][33];                            /* OFF, ON (mods/activity.py) */

static void switch_view(void)
{
    int v = view();
    if (!(v & VIEW_ON)) set_view(VIEW_ON | VIEW_OPEN | (SCOPE_OPEN && !(v & VIEW_CLOSE) ? VIEW_BEFORE : 0));
    else set_view(v & VIEW_BEFORE ? 0 : VIEW_CLOSE);
}

/* a key is held: Yaesu's flag for that, and ours for DISP, with which he does nothing on these screens */
void held(void)
{
    __asm__ volatile("bset #3, [%0].b" : : "r"(&EVENTS) : "memory");
    if (KEYS & 4 && ON_MAIN) switch_view();
}

/* the setup menu's line behind POSITION SCREEN: the knob, and what it shows */
void step(void)
{
    if (!own_line()) { old_step(); return; }
    switch_view(); changed(); AT(0x809A83) |= 0x90;
}
void label(const u8 *his) { show(own_line() ? labels[view() & VIEW_ON] : his); }
__asm__(".global _labelled\n_labelled: mov.l 4[r0], r1\n bsr.a _label\n rtsd #8\n");

static u32 where(int b) { volatile u8 *r = BAND(b); return 1u << 24 | r[1] << 16 | r[2] << 8 | r[3]; }

static void stop(struct band *s)                         /* the bar that was not finished counts too */
{
    if (s->live && s->n && OWN->row[s->live - 1].count < BARS) OWN->row[s->live - 1].count++;
    s->live = s->open = s->sum = s->n = 0;
}

static struct row *start(int b)
{
    struct own *o = OWN; struct band *s = &o->band[b]; struct row *r;
    stop(s); o->head = (o->head + 1) % KEPT; r = &o->row[o->head];
    if (o->band[!b].live == o->head + 1) o->band[!b].live = 0;
    for (u8 *p = (u8 *)r, *e = p + sizeof *r; p < e;) *p++ = 0;
    r->where = where(b); s->live = o->head + 1; s->plain = 0;
    return r;
}

static void name(int b)                                  /* Yaesu has just read a caller's sign: in every round of the call, so an old one is never taken for new */
{
    struct own *o = OWN; struct band *s = &o->band[b]; struct row *r = &o->row[s->live - 1]; volatile u8 *c = CALLER(b); int i, same = 1;
    for (i = 0; i < LETTERS && c[i] == NOTHING; i++);
    if (i == LETTERS) return;
    for (i = 0; i < LETTERS; i++) same &= r->name[i] == c[i];
    if (r->kind == NAMED && !same) r = start(b);
    for (i = 0; i < LETTERS; i++) r->name[i] = c[i] < 192 ? c[i] : NOTHING;
    r->kind = NAMED;
}

static void add(struct band *s, struct row *r, int strength)
{
    int full = EACH << r->slow;
    s->sum += strength > 10 ? 10 : strength; s->n++;
    r->bar[r->count] = (s->sum + s->n / 2) / s->n;
    if (s->n < full) return;
    s->sum = s->n = 0;
    if (++r->count < BARS) return;
    for (int i = 0; i < BARS / 2; i++) r->bar[i] = (r->bar[2 * i] + r->bar[2 * i + 1] + 1) >> 1;      /* full: half as many, each for twice the time */
    r->count = BARS / 2; if (r->slow < 7) r->slow++;
}

static void listen(int b)                                /* four times a second */
{
    struct own *o = OWN; struct band *s = &o->band[b]; volatile u8 *y = BAND(b); struct row *r; int digital = y[12] & 2;
    if (s->live && o->row[s->live - 1].where != where(b)) stop(s);
    if (y[0] & 128 || !(y[13] & 64)) { s->open = s->named = 0; if (s->live && ++s->shut > PAUSE) stop(s); return; }
    s->shut = 0;
    if (s->live) r = &o->row[s->live - 1]; else { if (++s->open < START) return; r = start(b); }
    if (s->named) { s->named = 0; name(b); r = &o->row[s->live - 1]; }
    if (r->kind == NAMED) { if (digital) s->plain = 0; else if (++s->plain > PAUSE) r = start(b); }      /* somebody else, without a callsign */
    if (r->kind != NAMED) r->kind = digital ? C4FM : y[0] & 16 ? AM : FM;
    add(s, r, STRENGTH(b));
}

/* as if the scope key had been pressed: through Yaesu's own handling of keys, which has its reasons to refuse one, such as a choice of mode that is on the screen */
static void scope_key(void) { KEY_CODE = 27; key(); }

/* a round of the body's main loop, before Yaesu's work on the keys */
void work(void)
{
    struct own *o = OWN; u8 now = QUARTERS;
    if (o->mark != MARK) { for (u8 *p = (u8 *)o, *e = p + sizeof *o; p < e;) *p++ = 0; o->mark = MARK; }
    if (o->clock != now) { o->clock = now; listen(0); listen(1); }
    if (ON_MAIN && !sending() && !EVENTS) {
        int v = view(), open = SCOPE_OPEN;
        if ((v & VIEW_OPEN && !open) || (v & VIEW_CLOSE && open)) scope_key();
        if (v & VIEW_CLOSE && SCOPE_OPEN) set_view(VIEW_ON);                      /* refused: it is left at that */
        else if (v & (VIEW_OPEN | VIEW_CLOSE)) set_view(v &= ~(VIEW_OPEN | VIEW_CLOSE));
        if (v & VIEW_ON && !SCOPE_OPEN) set_view(0);     /* refused, or closed by the scope key or by GM: that key then opens Yaesu's scope again */
    }
    old_work();
}

/* Yaesu's two routines that turn the caller's sign into the panel's codes, one for each band, called from six places: his first two instructions, then on in his */
__asm__(".global _old_upper\n_old_upper: push.l r6\n mov.l #0x8004AC, r6\n bra.a _upper_on\n"
        ".global _old_lower\n_old_lower: push.l r6\n mov.l #0x8004AC, r6\n bra.a _lower_on\n");
void upper(void) { old_upper(); OWN->band[0].named = 1; }
void lower(void) { old_lower(); OWN->band[1].named = 1; }

/* the next row of the list for the selected receiver's frequency; called where Yaesu has put his levels into the message */
static void send_row(void)
{
    struct own *o = OWN; int b = SELECTED, k = o->turn = (o->turn + 1) % ROWS, i = o->head; u32 here = where(b); struct sent m; u8 *p = (u8 *)&m; struct row *r = 0;
    for (int n = KEPT; n--; i = (i + KEPT - 1) % KEPT) if (o->row[i].where == here && !k--) { r = &o->row[i]; break; }
    for (int j = 0; j < 61; j++) p[j] = 0;
    m.row = 0x50 + o->turn;
    if (r) {
        int live = o->band[0].live == i + 1 || o->band[1].live == i + 1, n = r->count + (live && o->band[o->band[1].live == i + 1].n);
        m.kind = r->kind | live << 4; m.count = n;
        for (int j = 0; j < LETTERS; j++) m.name[j] = r->name[j];
        for (int j = 0; j < n; j++) m.bars[j >> 1] |= r->bar[j] << (j & 1 ? 4 : 0);
    }
    m.check = check(p);
    for (int j = 0; j < 61; j++) LEVELS[j] = COPY[j] = p[j];
}
void levels(void) { if (view() & VIEW_ON) send_row(); next(); }
