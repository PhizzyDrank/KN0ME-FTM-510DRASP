/* mem.c -- RX651 memory map for KN0ME chaotic good FTX-1 (replaces sim/rx/mem.c).

   Flat 4 KiB page table over the 32-bit space.  RAM/flash pages point at
   host buffers (fast path); every other page is MMIO and goes through
   callbacks set by the host (Python, via ctypes).  Multi-byte MMIO accesses
   are passed through at their real width, so 8/16/32-bit peripheral
   registers see one access, not a series of byte accesses.

   Copyright (C) 2026 KN0ME chaotic good FTX-1.  GPL-3.0-or-later (derived interface
   from GNU sim/rx, Copyright (C) 2005-2024 Free Software Foundation).  */

#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "cpu.h"
#include "mem.h"
#include "opcode/rx.h"

#define NPAGES (1u << 20)

static uint8_t *page_ptr[NPAGES];          /* host memory, NULL = MMIO */
static uint8_t page_ro[NPAGES];            /* 1 = writes ignored (flash) */
static RX_Opcode_Decoded **page_dcache[NPAGES];

typedef uint32_t (*mmio_read_fn) (uint32_t addr, int size);
typedef void (*mmio_write_fn) (uint32_t addr, int size, uint32_t value);
static mmio_read_fn mmio_read;
static mmio_write_fn mmio_write;

/* stats for the host */
uint64_t rxc_mmio_reads, rxc_mmio_writes;

void
rxc_set_mmio (mmio_read_fn r, mmio_write_fn w)
{
  mmio_read = r;
  mmio_write = w;
}

/* ---- FTM-510D: registers served without a host call (see PATCHES.md) ----
   rxc_reg_stable[a - 0x80000] = 1: reading register a has no side effect and its value changes only through a guest register write,
   another (not stable) register read, an interrupt or the host between two rxc_run calls.  So one host read answers all reads until
   the next of these (`gen`).  Counters: 16-bit up-counters worked out from the cycle count with the host's own formula. */
#define REG0 0x80000u
#define NREG 0x20000u
uint8_t rxc_reg_stable[NREG];     /* 3 = owned by native.c */
extern uint32_t rxc_native_read (uint32_t a, int n, int *effect);
extern void rxc_native_write (uint32_t a, int n, uint32_t v);
static uint32_t reg_val[NREG], reg_gen[NREG];
static uint8_t reg_n[NREG];
static uint32_t gen = 1;
static uint64_t reg_until[NREG];
int rxc_fast_on = 1;
uint64_t rxc_read_until;         /* stable = 2: set by the host's read, the value holds while cycle_count < this */
uint64_t rxc_spin_until;         /* earliest such time among the values served since the last fixed-point snapshot */
int rxc_spin_hit;                /* a stable read was served: the run loop may look for a fixed point */
uint64_t rxc_changes;            /* anything that can end a fixed point: memory changed, host called, counter read */

typedef struct { int run; double base, t0, tick; int64_t top; } counter_t;
static counter_t counters[16];
static uint8_t reg_counter[NREG]; /* index + 1 */
static double run_now, run_ns;
static uint64_t run_c0;

void rxc_new_gen (void) { gen++; rxc_changes++; }
void rxc_run_time (double now, uint64_t c0, double ns) { run_now = now; run_c0 = c0; run_ns = ns; }

void
rxc_counter (int i, uint32_t addr, int run, double base, double t0, double tick, int64_t top)
{
  counters[i] = (counter_t) { run, base, t0, tick, top };
  reg_counter[addr - REG0] = i + 1;
}

/* 1 if [a, a+n) is plain RAM (or flash, when not written) in one page:
   no MMIO, no watched page.  Used by the loop fast path (accel.inc). */
int
rxc_plain (uint32_t a, int n, int write)
{
  uint32_t p = a >> PAGE_BITS;
  return page_ptr[p] && ((a + n - 1) >> PAGE_BITS) == p && !(write && page_ro[p]);
}

extern void rxc_accel_reset (void);

/* Map [base, base+size) onto host buffer `host` (page aligned). */
void
rxc_map (uint32_t base, uint32_t size, uint8_t *host, int readonly)
{
  rxc_accel_reset ();
  for (uint32_t off = 0; off < size; off += PAGE_SIZE)
    {
      uint32_t p = (base + off) >> PAGE_BITS;
      page_ptr[p] = host + off;
      page_ro[p] = readonly;
    }
}

void
init_mem (void)
{
}

void mem_usage_stats (void) {}
unsigned long mem_usage_cycles (void) { return 0; }

unsigned char *
rx_mem_ptr (unsigned long address, enum mem_ptr_action action)
{
  uint8_t *p = page_ptr[(uint32_t) address >> PAGE_BITS];
  return p ? p + (address & (PAGE_SIZE - 1)) : NULL;
}

RX_Opcode_Decoded **
rx_mem_decode_cache (unsigned long address)
{
  uint32_t p = (uint32_t) address >> PAGE_BITS;
  if (!page_dcache[p])
    page_dcache[p] = calloc (PAGE_SIZE, sizeof (RX_Opcode_Decoded *));
  return page_dcache[p];
}

/* Host-order copies of 1, 2 or 4 bytes (host is little endian, like the
   guest).  A memcpy with a run-time size is a libc call on every guest load
   and store; fixed sizes compile to single loads/stores. */
/* Big-endian data mode (FTM-510D MAIN; MDE pin/option): 2- and 4-byte values
   are stored high byte first.  Instruction bytes are fetched at address^3
   (rx.c), so a flash image is mapped exactly as it is in the S-records. */
int rxc_be;

static inline void
copy_in (uint8_t *h, uint32_t v, int n)
{
  if (rxc_be)
    v = n == 4 ? __builtin_bswap32 (v) : n == 2 ? __builtin_bswap16 ((uint16_t) v) : v;
  switch (n)
    {
    case 1: *h = (uint8_t) v; break;
    case 2: { uint16_t w = (uint16_t) v; memcpy (h, &w, 2); } break;
    case 4: memcpy (h, &v, 4); break;
    default: memcpy (h, &v, n); break;
    }
}

static inline uint32_t
copy_out_le (const uint8_t *h, int n)
{
  switch (n)
    {
    case 1: return *h;
    case 2: { uint16_t w; memcpy (&w, h, 2); return w; }
    case 4: { uint32_t w; memcpy (&w, h, 4); return w; }
    default: { uint32_t w = 0; memcpy (&w, h, n); return w; }
    }
}

static inline uint32_t
copy_out (const uint8_t *h, int n)
{
  uint32_t v = copy_out_le (h, n);
  if (rxc_be)
    v = n == 4 ? __builtin_bswap32 (v) : n == 2 ? __builtin_bswap16 ((uint16_t) v) : v;
  return v;
}

/* Self-modifying code / code copied to RAM: drop stale decodes. */
static inline void
invalidate (uint32_t address)
{
  RX_Opcode_Decoded **dc = page_dcache[address >> PAGE_BITS];
  if (dc)
    {
      /* an instruction starting up to 7 bytes earlier may cover this byte */
      for (int k = 0; k < 8; k++)
	{
	  uint32_t a = address - k;
	  RX_Opcode_Decoded **d = page_dcache[a >> PAGE_BITS];
	  if (d && d[a & (PAGE_SIZE - 1)])
	    {
	      free (d[a & (PAGE_SIZE - 1)]);
	      d[a & (PAGE_SIZE - 1)] = NULL;
	    }
	}
    }
}

static inline void
put_n (uint32_t a, int n, uint32_t v)
{
  uint32_t p = a >> PAGE_BITS;
  uint8_t *h = page_ptr[p];
  if (h && ((a + n - 1) >> PAGE_BITS) == p)
    {
      if (page_ro[p])
	return;
      uint8_t *q = h + (a & (PAGE_SIZE - 1));
      uint32_t was = copy_out_le (q, n);
      copy_in (q, v, n);                           /* host is little endian */
      rxc_changes += copy_out_le (q, n) != was;
      if (page_dcache[p])
	for (int i = 0; i < n; i++)
	  invalidate (a + i);
      return;
    }
  if (!h && mmio_write)
    {
      gen++; rxc_changes++;
      if (a - REG0 < NREG && rxc_reg_stable[a - REG0] == 3)
	{
	  rxc_native_write (a, n, v);
	  return;
	}
      rxc_mmio_writes++;
      mmio_write (a, n, v);
      return;
    }
  for (int i = 0; i < n; i++)              /* page-straddling RAM access */
    put_n (a + i, 1, (v >> (8 * (rxc_be ? n - 1 - i : i))) & 0xff);
}

static inline uint32_t
get_n (uint32_t a, int n)
{
  uint32_t p = a >> PAGE_BITS;
  uint8_t *h = page_ptr[p];
  if (h && ((a + n - 1) >> PAGE_BITS) == p)
    {
      return copy_out (h + (a & (PAGE_SIZE - 1)), n);
    }
  if (!h && mmio_read)
    {
      uint32_t i = a - REG0;
      if (i < NREG && rxc_reg_stable[i] == 3)
	{
	  int effect;
	  uint32_t v = rxc_native_read (a, n, &effect);
	  if (effect) { gen++; rxc_changes++; }
	  else rxc_spin_hit = rxc_fast_on;          /* holds until the next native event, which ends the run loop's inner slice */
	  return v;
	}
      if (i < NREG && rxc_fast_on)
	{
	  if (rxc_reg_stable[i])
	    {
	      if (reg_gen[i] == gen && reg_n[i] == n && regs.cycle_count < reg_until[i])
		{
		  rxc_spin_hit = 1;
		  if (reg_until[i] < rxc_spin_until)
		    rxc_spin_until = reg_until[i];
		  return reg_val[i];
		}
	      rxc_mmio_reads++;
	      rxc_changes++;
	      rxc_read_until = ~0ull;
	      uint32_t v = mmio_read (a, n);
	      reg_until[i] = rxc_reg_stable[i] == 2 ? rxc_read_until : ~0ull;
	      reg_val[i] = v; reg_n[i] = n; reg_gen[i] = gen;
	      return v;
	    }
	  if (reg_counter[i])
	    {
	      counter_t *c = &counters[reg_counter[i] - 1];
	      rxc_changes++;
	      if (!c->run || !c->tick)
		return (uint32_t) (int64_t) c->base & 0xFFFF;
	      double t = run_now + (double) (regs.cycle_count - run_c0) * run_ns;
	      return (uint32_t) (((int64_t) c->base + (int64_t) ((t - c->t0) / c->tick)) % (c->top + 1));
	    }
	}
      rxc_mmio_reads++;
      gen++; rxc_changes++;
      return mmio_read (a, n);
    }
  uint32_t v = 0;
  for (int i = 0; i < n; i++)
    v |= get_n (a + i, 1) << (8 * (rxc_be ? n - 1 - i : i));
  return v;
}

void mem_put_qi (int address, unsigned char value) { put_n (address, 1, value); }
void mem_put_hi (int address, unsigned short value) { put_n (address, 2, value); }
void mem_put_psi (int address, unsigned long value)
{
  if (rxc_be)
    {
      put_n (address, 1, (value >> 16) & 0xff);
      put_n (address + 1, 2, value & 0xffff);
      return;
    }
  put_n (address, 2, value & 0xffff);
  put_n (address + 2, 1, (value >> 16) & 0xff);
}
void mem_put_si (int address, unsigned long value) { put_n (address, 4, value); }

void
mem_put_blk (int address, void *bufptr, int nbytes)
{
  unsigned char *b = bufptr;
  for (int i = 0; i < nbytes; i++)
    put_n (address + i, 1, b[i]);
}

unsigned char mem_get_pc (int address) { return get_n (address, 1); }
unsigned char mem_get_qi (int address) { return get_n (address, 1); }
unsigned short mem_get_hi (int address) { return get_n (address, 2); }
unsigned long mem_get_psi (int address)
{
  if (rxc_be)
    return (get_n (address, 1) << 16) | get_n (address + 1, 2);
  return get_n (address, 2) | (get_n (address + 2, 1) << 16);
}
unsigned long mem_get_si (int address) { return get_n (address, 4); }

void
mem_get_blk (int address, void *bufptr, int nbytes)
{
  unsigned char *b = bufptr;
  for (int i = 0; i < nbytes; i++)
    b[i] = get_n (address + i, 1);
}

int
sign_ext (int v, int bits)
{
  if (bits < 32)
    {
      v &= (1 << bits) - 1;
      if (v & (1 << (bits - 1)))
	v -= (1 << bits);
    }
  return v;
}

/* The upstream simulator tracks pushed-PC provenance; real silicon doesn't. */
void mem_set_content_type (int address, enum mem_content_type type) {}
void mem_set_content_range (int s, int e, enum mem_content_type type) {}
enum mem_content_type mem_get_content_type (int address) { return MC_PUSHED_PC; }

/* Watchpoints: detach a RAM page so its accesses go through the MMIO
   callbacks (host keeps the contents); reattach restores the fast path. */
uint8_t *
rxc_detach (uint32_t address)
{
  uint32_t p = address >> PAGE_BITS;
  uint8_t *h = page_ptr[p];
  page_ptr[p] = NULL;
  return h;
}

void
rxc_attach (uint32_t address, uint8_t *host)
{
  page_ptr[address >> PAGE_BITS] = host;
}

/* Snapshot load: guest memory was replaced wholesale, so drop every
   decoded instruction (the decoded ops themselves are leaked: a load
   happens once per process).  */
void
rxc_flush_dcache (void)
{
  for (uint32_t p = 0; p < NPAGES; p++)
    page_dcache[p] = NULL;
}

extern int rx_big_endian;
void
rxc_set_endian (int big)
{
  rxc_be = rx_big_endian = big;
}
