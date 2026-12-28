"""What MAIN's bit-banged buses drive on the body board, worked out from the firmware's own traffic:

  P67 clock, PA1 data   PE1 latch: synthesizer of receiver 2 (24-bit words, register map of a TI LMX2571)
                        P01 latch: synthesizer of receiver 1
                        PD5 latch: 8-channel 8-bit DAC (12 bits: channel then value, both LSB first)
                        PF5 latch: shift register (switches)
  PB2 / PA6 clock, PC2 data   two I2C volume/tone chips, address 0x88 (PC2 is shared with the EEPROM)
"""
P = lambda port, bit: (0x8C020 + port, bit)
CLK, DAT = P(6, 7), P(0xA, 1)
SYN = {2: P(0xE, 1), 1: P(0, 1)}
DACL, SHIFT = P(0xD, 5), P(0xF, 5)
IF = {1: 55.85, 2: 56.75}                               # MHz, first IF of each receiver (LO above it up to UHF, below it on 400 MHz and up)


class I2CDevice:
    """A write-only I2C register device: {register: value} of what the firmware has set."""
    def __init__(self, addr=0x88):
        self.addr, self.regs, self.log = addr, {}, []
        self.scl = self.sda = 1
        self.low, self.bits, self.n, self.got, self.on = False, 0, 0, None, False

    def edge(self, scl, sda):
        """Lines as the master drives them; self.low says whether this device holds SDA down."""
        if scl and self.scl and sda != self.sda:
            if not sda: self.on, self.n, self.bits, self.got, self.low = True, 0, 0, [], False
            else:
                if self.on and self.got: self.done(self.got)
                self.on = self.low = False
        elif self.on and scl and not self.scl and self.n < 8:
            self.bits = (self.bits << 1 | sda) & 0xFF; self.n += 1
        elif self.on and self.scl and not scl:
            if self.n == 8:
                if not self.got and self.bits != self.addr: self.on = False
                else: self.low, self.n = True, 9
                self.got.append(self.bits)
            elif self.n == 9:
                self.low, self.n, self.bits = False, 0, 0
        self.scl, self.sda = scl, sda

    def done(self, got):
        for i, v in enumerate(got[2:]):
            self.regs[got[1] + i] = v
        self.log.append(bytes(got[1:])); del self.log[:-200]


class FrontEnd:
    def __init__(self, vm, tuned=None):
        self.vm, self.m = vm, vm.p.mem
        self.syn = {1: {}, 2: {}}                       # synthesizer registers per receiver
        self.lo = {1: None, 2: None}                    # MHz
        self.dac, self.shift, self.word, self.nbits = {}, 0, 0, 0
        self.volume = {'B2': I2CDevice(), 'A6': I2CDevice()}
        self.tuned = tuned or (lambda rx: None)
        p = vm.p
        for a in sorted({CLK[0], DACL[0], SHIFT[0], SYN[1][0], SYN[2][0]}):
            self._chain(a, self._spi)
        for a in (0x8C022 + 9, 0x8C02A, 0x8C02C, 0x8C00C):       # PB, PA, PC data, PC direction
            self._chain(a, self._i2c)
        old = p.read_hooks[0x8C04C]
        p.read_hooks[0x8C04C] = lambda a, n: old(a, n) & ~4 if any(d.low for d in self.volume.values()) else old(a, n)

    def _chain(self, a, fn):
        h, m = self.vm.p.write_hooks, self.m
        old = h.get(a)

        def f(ad, n, v):
            was = m.get(ad, 0)
            if old: old(ad, n, v)
            else: m[ad] = v & 0xFF
            if was != v & 0xFF: fn(ad, was, v & 0xFF)
        h[a] = f

    def _spi(self, a, was, v):
        up = v & ~was
        if a == CLK[0] and up & 0x80:
            self.word = (self.word << 1 | self.m.get(DAT[0], 0) >> 1 & 1) & 0xFFFFFFFFFFFFFFFF; self.nbits += 1
        for rx, (p, b) in SYN.items():
            if a == p and up >> b & 1:
                self._synth(rx, self.word & 0xFFFFFF); self.nbits = 0
        if a == DACL[0] and up & 0x20:
            w = self.word & 0xFFF
            rev = lambda x, n: int(f'{x:0{n}b}'[::-1], 2)
            self.dac[rev(w >> 8, 4)] = rev(w & 0xFF, 8); self.nbits = 0
        if a == SHIFT[0] and up & 0x20:
            self.shift = (self.nbits, self.word & (1 << self.nbits) - 1); self.nbits = 0

    def _synth(self, rx, w):
        r = self.syn[rx]; r[w >> 16] = w & 0xFFFF
        if w >> 16 == 0:                                # R0 last: the new frequency takes effect
            self.lo[rx] = self.freq(r); self.tuned(rx)

    @staticmethod
    def freq(r):
        """LO in MHz.  R35 holds the lock wait in reference cycles (40 us), which gives the reference in use: 28.15 or 22.95 MHz."""
        n = (r.get(4, 0) & 0xFFF) + ((r.get(1, 0) & 0xFF) << 16 | r.get(2, 0)) / (1 << 24)
        ref = (r.get(35, 0x2337) >> 3 & 0x7FF) / 40
        d = r.get(6, 0xA00) >> 8 & 15                   # two dividers of the 4.3-5.4 GHz oscillator: 4 to 7, and 1, 2, 4 or 8
        return n * 2 * ref * (r.get(5, 1) & 3) / ((4 + (d & 3) << (d >> 2)) / 2)

    def _i2c(self, a, was, v):
        m = self.m
        sda = (m.get(0x8C02C, 0) >> 2 & 1) if m.get(0x8C00C, 0) & 4 else 1
        self.volume['B2'].edge(m.get(0x8C02B, 0) >> 2 & 1, sda)
        self.volume['A6'].edge(m.get(0x8C02A, 0) >> 6 & 1, sda)
