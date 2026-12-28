"""TPU0-5, TMR0-3 and CMT0-3 (RX65x/RX7x register layout): free-running counters computed from emulated
time, compare-match interrupts through the ICU.  Vectors for the TPU go through the software-configurable
interrupt B selectors (SLIBXRn/SLIBRn, 0x87780+n -> source number), CMT0/1 have fixed vectors 28/29."""
import ctypes

TPU_CH = {0: 0x88110, 1: 0x88120, 2: 0x88130, 3: 0x88140, 4: 0x88150, 5: 0x88160}
TPU_DIV = {0: (1, 4, 16, 64), 1: (1, 4, 16, 64, None, None, 256), 2: (1, 4, 16, 64, None, None, None, 1024),
           3: (1, 4, 16, 64, None, 1024, 256, 4096), 4: (1, 4, 16, 64, None, None, 1024), 5: (1, 4, 16, 64, None, None, 256)}
CMT = {0: (0x88000, 0, 0x88002, 28), 1: (0x88000, 1, 0x88008, 29), 2: (0x88010, 0, 0x88012, 128 + 0), 3: (0x88010, 1, 0x88018, 128 + 1)}


class Counter:
    """A 16-bit up-counter: value = base + elapsed ticks, wrapping at top+1 (compare clear) or 65536."""
    def __init__(self, vm):
        self.vm, self.run, self.t0, self.base, self.tick, self.top = vm, False, 0, 0, None, 0xFFFF
        self.native = None                              # fn: tells the core, which then answers reads of the count itself

    def value(self):
        if not self.run or not self.tick:
            return self.base & 0xFFFF
        return (self.base + int((self.vm.time() - self.t0) / self.tick)) % (self.top + 1)

    def rebase(self, **kw):
        self.base, self.t0 = self.value(), self.vm.time()
        for k, v in kw.items():
            setattr(self, k, v)
        self.sync()

    def sync(self):
        if self.native:
            self.native(int(self.run), self.base, self.t0, self.tick or 0, self.top)


class Timers:
    def __init__(self, vm, pclkb):
        self.vm, self.pclkb = vm, pclkb
        m, p = vm.p.mem, vm.p
        self.tpu = {ch: Counter(vm) for ch in TPU_CH}
        self.cmt = {ch: Counter(vm) for ch in CMT}
        self.gen = {}
        self.until = None
        self.clr = {}
        self.fired = {}
        self.unrouted = {}
        self.vectors = None
        for a in range(0x87780, 0x877D0):
            assert a not in p.write_hooks; p.write_hooks[a] = self._select
        p.write_hooks[0x88100] = self._tstr
        for ch, b in TPU_CH.items():
            p.read_hooks[b + 5] = lambda a, n, ch=ch: self._tsr(ch)
            p.write_hooks[b + 5] = lambda a, n, v, ch=ch: self._tsr_w(ch, v)
            for off, sz in ((0, 1), (4, 1), (8, 2), (10, 2), (12, 2), (14, 2)):
                p.write_hooks[b + off] = lambda a, n, v, ch=ch: self._tpu_w(ch, a, n, v)
            p.read_hooks[b + 6] = lambda a, n, ch=ch: self.tpu[ch].value()
            p.write_hooks[b + 6] = lambda a, n, v, ch=ch: self._tpu_cnt(ch, v)
        for ch, (st, bit, b, vec) in CMT.items():
            p.write_hooks[st] = self._cmstr
            p.write_hooks[b] = p.write_hooks[b + 4] = lambda a, n, v, ch=ch: self._cmt_w(ch, a, n, v)
            p.read_hooks[b + 2] = lambda a, n, ch=ch: self.cmt[ch].value()
            p.write_hooks[b + 2] = lambda a, n, v, ch=ch: self._cmt_cnt(ch, v)

    def native(self, lib):
        self.until = ctypes.c_uint64.in_dll(lib, 'rxc_read_until')
        for i, (c, a) in enumerate([(self.tpu[ch], b + 6) for ch, b in TPU_CH.items()] + [(self.cmt[ch], x[2] + 2) for ch, x in CMT.items()]):
            c.native = lambda *v, i=i, a=a: lib.rxc_counter(i, a, *v)
            c.sync()

    def _put(self, a, n, v):
        for i in range(n):
            self.vm.p.mem[a + i] = (v >> (8 * i)) & 0xFF

    def _w(self, a):
        m = self.vm.p.mem
        return m.get(a, 0) | m.get(a + 1, 0) << 8

    # --- TPU ----------------------------------------------------------
    def _tsr(self, ch):
        """TSR: TGFA-D latch at a compare match since they were last cleared (worked out on reading)."""
        c, b, f = self.tpu[ch], TPU_CH[ch], 0
        t0, nxt = self.clr.setdefault(ch, [0, 0, 0, 0]), None
        if c.run and c.tick:
            now = self.vm.time()
            for i in range(4 if ch in (0, 3) else 2):
                tgr = self._w(b + 8 + 2 * i)
                since = now - max(c.t0, t0[i])
                if tgr <= c.top and since <= 0:
                    nxt = now
                if tgr <= c.top and since > 0:
                    v0 = (c.base + int((max(c.t0, t0[i]) - c.t0) / c.tick)) % (c.top + 1)
                    need = (tgr - v0) % (c.top + 1) + 1
                    if since / c.tick >= need:
                        f |= 1 << i
                    else:
                        t = max(c.t0, t0[i]) + need * c.tick
                        nxt = t if nxt is None else min(nxt, t)
            if nxt is not None and self.until is not None:
                vm = self.vm                            # tell the core how long this value holds (a little less, for rounding)
                self.until.value = max(0, vm.c0 + int((nxt - vm.now) / vm.ns_per_cycle) - 3)
        return f | 0xC0

    def _tsr_w(self, ch, v):
        t0 = self.clr.setdefault(ch, [0, 0, 0, 0])
        for i in range(4):
            if not v >> i & 1:
                t0[i] = self.vm.time()

    def _tstr(self, a, n, v):
        self._put(a, n, v)
        for ch, c in self.tpu.items():
            on = bool(v >> ch & 1)
            if c.run != on:
                c.rebase(run=on); self._tpu_sched(ch)

    def _tpu_cnt(self, ch, v):
        c = self.tpu[ch]; c.base, c.t0 = v & 0xFFFF, self.vm.time(); c.sync(); self._tpu_sched(ch)

    def _tpu_w(self, ch, a, n, v):
        self._put(a, n, v)
        b, c, m = TPU_CH[ch], self.tpu[ch], self.vm.p.mem
        tcr = m.get(b, 0)
        div = (TPU_DIV[ch] + (None,) * 8)[tcr & 7]
        clr = tcr >> 5 & 7
        top = {1: self._w(b + 8), 2: self._w(b + 10), 5: self._w(b + 12), 6: self._w(b + 14)}.get(clr, 0xFFFF)
        c.rebase(tick=div and div * 1e9 / self.pclkb, top=top or 0xFFFF)
        self._tpu_sched(ch)

    def _tpu_sched(self, ch):
        """Next compare match of each enabled TGI (TIER bits 0-3 = A-D)."""
        g = self.gen[ch] = self.gen.get(ch, 0) + 1
        c, b = self.tpu[ch], TPU_CH[ch]
        tier = self.vm.p.mem.get(b + 4, 0)
        if not (c.run and c.tick):
            return
        for i in range(4 if ch in (0, 3) else 2):
            if tier >> i & 1:
                tgr = self._w(b + 8 + 2 * i)
                if tgr <= c.top:
                    d = (tgr - c.value()) % (c.top + 1) + 1
                    self.vm.at(self.vm.time() + d * c.tick, lambda t, i=i: self._tpu_hit(ch, i, g, t))

    def _tpu_hit(self, ch, i, g, t):
        if self.gen.get(ch) != g:
            return
        c = self.tpu[ch]
        self.irq(('tpu', ch, i))
        self.vm.at(t + (c.top + 1) * c.tick, lambda t2: self._tpu_hit(ch, i, g, t2))

    # --- CMT ----------------------------------------------------------
    def _cmstr(self, a, n, v):
        self._put(a, n, v)
        for ch, (st, bit, b, vec) in CMT.items():
            if st == a:
                c, on = self.cmt[ch], bool(v >> bit & 1)
                if c.run != on:
                    c.rebase(run=on); self._cmt_sched(ch)

    def _cmt_cnt(self, ch, v):
        c = self.cmt[ch]; c.base, c.t0 = v & 0xFFFF, self.vm.time(); c.sync(); self._cmt_sched(ch)

    def _cmt_w(self, ch, a, n, v):
        self._put(a, n, v)
        b = CMT[ch][2]
        self.cmt[ch].rebase(tick=(8, 32, 128, 512)[self._w(b) & 3] * 1e9 / self.pclkb, top=self._w(b + 4) or 0xFFFF)
        self._cmt_sched(ch)

    def _cmt_sched(self, ch):
        k = ('c', ch); g = self.gen[k] = self.gen.get(k, 0) + 1
        c = self.cmt[ch]
        if c.run and c.tick:
            self.vm.at(self.vm.time() + (c.top + 1 - c.value()) * c.tick, lambda t: self._cmt_hit(ch, g, t))

    def _cmt_hit(self, ch, g, t):
        if self.gen.get(('c', ch)) != g:
            return
        c = self.cmt[ch]
        if self._w(CMT[ch][2]) & 0x40:
            self.irq(('cmt', ch))
        self.vm.at(t + (c.top + 1) * c.tick, lambda t2: self._cmt_hit(ch, g, t2))

    # --- routing ------------------------------------------------------
    def irq(self, src):
        self.fired[src] = self.fired.get(src, 0) + 1
        if src[0] == 'cmt' and src[1] < 2:
            return self.vm.icu.request(28 + src[1])
        if not self.source_b(SOURCES_B.get(src)):
            self.unrouted[src] = self.unrouted.get(src, 0) + 1

    def source_b(self, num):
        if self.vectors is None:                        # source number -> vectors, from SLIBXR128-143 and SLIBR144-207
            self.vectors, m = {}, self.vm.p.mem
            for vec in range(128, 208):
                self.vectors.setdefault(m.get(0x87700 + vec, 0), []).append(vec)
        hit = self.vectors.get(num, ()) if num else ()
        for vec in hit: self.vm.icu.request(vec)
        return bool(hit)

    def _select(self, a, n, v):
        self._put(a, n, v); self.vectors = None


# Software-configurable interrupt B source numbers (RX65x/RX71M/RX72x hardware manual, table "Interrupt sources B")
SOURCES_B = {('cmt', 2): 1, ('cmt', 3): 2}
_n = 15                                                # SUB: TPU0 A = 15, TPU3 A = 28, TPU4 A = 33
for _ch, _k in ((0, 5), (1, 4), (2, 4), (3, 5), (4, 4), (5, 4)):
    for _i in range(_k):
        SOURCES_B[('tpu', _ch, _i)] = _n + _i
    _n += _k
