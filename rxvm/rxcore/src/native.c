/* native.c -- the RX interrupt controller (ICUb) and SCI0-9 in asynchronous mode, in C (FTM-510D).

   Same behaviour as rxvm/icu.py and rxvm/sci.py had; those now only talk to this file.  The two CPUs' panel link makes ~50,000
   serial events a second, too many to do in Python.  Times are CPU cycles (regs.cycle_count).  GPL-3.0-or-later.  */
#include <stdint.h>
#include <string.h>
#include "cpu.h"

#define NEVER (~0ull)
#define QN 8192                   /* power of two */
enum { SMR, BRR, SCR, TDR, SSR, RDR, SCMR, SEMR };

typedef struct
{
  uint8_t r[0x20];
  uint8_t rxf[QN];  uint32_t rxh, rxt;             /* received, not read yet */
  uint8_t in[QN]; uint64_t at[QN]; uint32_t ih, it; /* on the wire towards us */
  uint8_t out[QN]; uint32_t oh, ot;                /* sent, for the host */
  uint64_t rx_free, end;                           /* end: when the byte in the shifter is out; NEVER: idle */
} sci_t;

static struct
{
  uint8_t ir[256], ier[32], ipr[256];
  uint32_t pend[8], taken[256];
  uint8_t grp[4], gen[4];                          /* GRPBL0, GENBL0 */
  uint32_t ratio;                                  /* CPU cycles per PCLKB cycle */
  sci_t sci[10];
} nat;

uint64_t rxc_nat_next = NEVER;                     /* the earliest event */
extern void rxc_set_irq (int vec, int ipl);
extern void rxc_new_gen (void);
extern void rxc_limit (void);                      /* the run loop looks at rxc_nat_next again */

static const uint8_t vec_rx[10] = { 58, 60, 62, 80, 82, 84, 86, 98, 100, 102 };
#define BL0 110

/* ---- ICU: highest IPR wins, then the lowest vector ---- */
static void
icu_update (void)
{
  int best = -1, bl = 0;
  for (int w = 0; w < 8; w++)
    for (uint32_t b = nat.pend[w]; b; b &= b - 1)
      {
	int v = w * 32 + __builtin_ctz (b);
	if (nat.ier[v >> 3] >> (v & 7) & 1 && (nat.ipr[v] & 15) > bl)
	  { best = v; bl = nat.ipr[v] & 15; }
      }
  rxc_set_irq (best, bl);
}

void
rxc_icu_request (int v)
{
  nat.ir[v] = 1;
  if (!(nat.pend[v >> 5] >> (v & 31) & 1))
    {
      nat.pend[v >> 5] |= 1u << (v & 31);
      icu_update ();
    }
}

void
rxc_icu_ack (int v)
{
  nat.ir[v] = 0;
  nat.pend[v >> 5] &= ~(1u << (v & 31));
  nat.taken[v]++;
  icu_update ();
}

uint32_t rxc_icu_taken (int v) { return nat.taken[v]; }

/* ---- SCI ---- */
static uint64_t
byte_cycles (sci_t *s)
{
  uint32_t div = 32;
  if (s->r[SEMR] & 0x10) div /= 2;                 /* ABCS */
  if (s->r[SEMR] & 0x40) div /= 2;                 /* BGDM */
  return (uint64_t) 10 * div * (1u << 2 * (s->r[SMR] & 3)) * (s->r[BRR] + 1u) * nat.ratio;
}

static void
reschedule (void)
{
  uint64_t n = NEVER;
  for (int c = 0; c < 10; c++)
    {
      sci_t *s = &nat.sci[c];
      if (s->end < n) n = s->end;
      if (s->ih != s->it && s->at[s->ih & (QN - 1)] < n) n = s->at[s->ih & (QN - 1)];
    }
  rxc_nat_next = n;
  rxc_limit ();
}

/* TEI is a level: TEIE set and the transmitter idle.  SCI0-7 share group interrupt BL0. */
static void
tei (int c)
{
  if (c > 7) return;
  sci_t *s = &nat.sci[c];
  uint8_t *g = &nat.grp[2 * c / 8], k = 1 << 2 * c % 8;
  if (s->r[SCR] & 4 && s->r[SSR] & 4)
    {
      if (!(*g & k))
	{
	  *g |= k;
	  if (nat.gen[2 * c / 8] & k)
	    rxc_icu_request (BL0);
	}
    }
  else
    *g &= ~k;
}

/* TDR's byte has gone to the shifter: the chip has both, so the next byte can be written while this one is on the wire */
static void
tdr_empty (int c)
{
  sci_t *s = &nat.sci[c];
  s->r[SSR] |= 0x80;
  if ((s->r[SCR] & 0xA0) == 0xA0)
    rxc_icu_request (vec_rx[c] + 1);
}

void
rxc_native_fire (void)
{
  uint64_t now = regs.cycle_count;
  for (int c = 0; c < 10; c++)
    {
      sci_t *s = &nat.sci[c];
      while (s->end <= now)
	if (s->r[SSR] & 0x80)                       /* nothing waits in TDR: idle */
	  { s->end = NEVER; s->r[SSR] |= 4; tei (c); }
	else
	  { s->end += byte_cycles (s); tdr_empty (c); }
      while (s->ih != s->it && s->at[s->ih & (QN - 1)] <= now)
	{
	  uint8_t b = s->in[s->ih++ & (QN - 1)];
	  if (!(s->r[SCR] & 0x10))                  /* RE off: dropped */
	    continue;
	  s->rxf[s->rxt++ & (QN - 1)] = b;
	  s->r[SSR] |= 0x40;
	  if (s->r[SCR] & 0x40)
	    rxc_icu_request (vec_rx[c]);
	}
    }
  rxc_new_gen ();
  reschedule ();
}

/* 1 if this file owns the register */
int
rxc_native_reg (uint32_t a)
{
  return (a >= 0x87000 && a < 0x87100) || (a >= 0x87200 && a < 0x87220) || (a >= 0x87300 && a < 0x87400)
	 || (a >= 0x87630 && a < 0x87634) || (a >= 0x87670 && a < 0x87674) || (a >= 0x8A000 && a < 0x8A140);
}

static uint8_t
rd1 (uint32_t a, int *effect)
{
  if (a < 0x87100) return nat.ir[a - 0x87000];
  if (a < 0x87220) return nat.ier[a - 0x87200];
  if (a < 0x87400) return nat.ipr[a - 0x87300];
  if (a < 0x87634) return nat.grp[a - 0x87630];
  if (a < 0x87674) return nat.gen[a - 0x87670];
  int c = (a - 0x8A000) >> 5, o = a & 31;
  sci_t *s = &nat.sci[c];
  if (o != RDR) return s->r[o];
  *effect = 1;
  uint8_t v = s->rxh != s->rxt ? s->rxf[s->rxh++ & (QN - 1)] : 0;
  if (s->rxh == s->rxt)
    s->r[SSR] &= ~0x40;
  else if (s->r[SCR] & 0x40)
    /* More bytes than interrupts: a block copy (smovf) is one step of this core, and several bytes can come in at its end.  The chip
       takes interrupts in the middle of it. */
    rxc_icu_request (vec_rx[c]);
  return v;
}

uint32_t
rxc_native_read (uint32_t a, int n, int *effect)
{
  uint32_t v = 0;
  *effect = 0;
  for (int i = 0; i < n; i++)
    v |= (uint32_t) rd1 (a + i, effect) << 8 * i;
  return v;
}

static void
wr1 (uint32_t a, uint8_t v)
{
  if (a < 0x87100)
    {
      int x = a - 0x87000;
      nat.ir[x] = v & 1;
      if (v & 1) nat.pend[x >> 5] |= 1u << (x & 31);
      else nat.pend[x >> 5] &= ~(1u << (x & 31));
      icu_update ();
      return;
    }
  if (a < 0x87220) { nat.ier[a - 0x87200] = v; icu_update (); return; }
  if (a < 0x87400) { nat.ipr[a - 0x87300] = v; icu_update (); return; }
  if (a < 0x87634) return;                         /* GRPBL0 is read only */
  if (a < 0x87674) { nat.gen[a - 0x87670] = v; return; }
  int c = (a - 0x8A000) >> 5, o = a & 31;
  sci_t *s = &nat.sci[c];
  uint8_t old = s->r[o];
  switch (o)
    {
    case SCR:
      s->r[SCR] = v;
      tei (c);
      if ((v & 0xA0) == 0xA0 && (old & 0xA0) != 0xA0 && s->r[SSR] & 0x80)
	rxc_icu_request (vec_rx[c] + 1);           /* TIE+TE with empty TDR */
      break;
    case SSR:                                       /* error flags clear by writing 0 */
      s->r[SSR] = old & ~(0x38 & ~v);
      break;
    case TDR:
      {
	s->r[TDR] = v;
	s->out[s->ot++ & (QN - 1)] = v;
	s->r[SSR] &= ~0x84;
	tei (c);
	if (s->end == NEVER)
	  { s->end = regs.cycle_count + byte_cycles (s); tdr_empty (c); }
	reschedule ();
      }
      break;
    default:
      s->r[o] = v;
    }
}

void
rxc_native_write (uint32_t a, int n, uint32_t v)
{
  for (int i = 0; i < n; i++)
    wr1 (a + i, v >> 8 * i);
}

/* ---- host side ---- */
void
rxc_native_init (int ratio)
{
  memset (&nat, 0, sizeof nat);
  nat.ratio = ratio;
  for (int c = 0; c < 10; c++)
    nat.sci[c].r[SSR] = 0x84, nat.sci[c].end = NEVER;  /* TDRE | TEND */
  rxc_nat_next = NEVER;
}

void
rxc_sci_receive (int c, const uint8_t *d, int n)
{
  sci_t *s = &nat.sci[c];
  uint64_t t = regs.cycle_count > s->rx_free ? regs.cycle_count : s->rx_free, b = byte_cycles (s);
  for (int i = 0; i < n; i++)
    {
      t += b;
      s->at[s->it & (QN - 1)] = t;
      s->in[s->it++ & (QN - 1)] = d[i];
    }
  s->rx_free = t;
  reschedule ();
}

int
rxc_sci_sent (int c, uint8_t *d, int max)
{
  sci_t *s = &nat.sci[c];
  int n = 0;
  if (s->ot - s->oh > QN) s->oh = s->ot - QN;
  while (s->oh != s->ot && n < max)
    d[n++] = s->out[s->oh++ & (QN - 1)];
  return n;
}

void *rxc_native_state (void) { return &nat; }
uint32_t rxc_native_size (void) { return sizeof nat; }
void rxc_native_loaded (void) { icu_update (); reschedule (); }
void rxc_skip_cycles (uint64_t n) { regs.cycle_count += n; }
