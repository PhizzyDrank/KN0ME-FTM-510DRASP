"""MAIN's settings EEPROM: bit-banged I2C, SCL = P77, SDA = PC2 (24-series, 16-bit addresses; upper address bits in
the device address).  A blank chip reads 0xFF, so MAIN starts from its factory settings.
As in the real chip, the bytes of a write are kept aside and stored together at the stop condition: a write cut short changes nothing."""
SCL, SDA_DR, SDA_DDR, SDA_PIN = 0x8C027, 0x8C02C, 0x8C00C, 0x8C04C


class EEPROM:
    def __init__(self, vm, data=b'', size=0x40000):
        self.vm, self.mem = vm, bytearray(data.ljust(size, b'\xff'))
        self.scl = self.sda = 1
        self.out, self.state, self.n, self.sh = 1, 'idle', 0, 0
        self.addr, self.stage, self.dev, self.read = 0, 0, 0, False
        self.log, self.reads, self.writes = __import__("collections").deque(maxlen=3000), 0, 0
        self.page = {}
        p, m = vm.p, vm.p.mem
        old = p.read_hooks[SDA_PIN]
        p.read_hooks[SDA_PIN] = lambda a, n: old(a, n) & ~4 | (self.line() << 2)
        for a in (SCL, SDA_DR, SDA_DDR):
            p.write_hooks[a] = self._w

    def master(self):
        m = self.vm.p.mem
        return (m.get(SDA_DR, 0) >> 2 & 1) if m.get(SDA_DDR, 0) & 4 else 1

    def line(self):
        return self.master() & self.out

    def _w(self, a, n, v):
        m = self.vm.p.mem
        m[a] = v & 0xFF
        scl, sda = m.get(SCL, 0) >> 7 & 1, self.master()
        if scl and self.scl and sda != self.sda:
            self.start() if not sda else self.stop()
        elif scl and not self.scl:
            self.rise(sda)
        elif self.scl and not scl:
            self.fall()
        self.scl, self.sda = scl, sda

    def start(self):
        self.state, self.n, self.sh, self.stage, self.out, self.page = 'recv', 0, 0, 0, 1, {}

    def stop(self):
        for a, b in self.page.items(): self.mem[a] = b
        self.writes += len(self.page); self.page = {}
        self.state, self.out = 'idle', 1

    def rise(self, sda):
        if self.state == 'recv':
            self.sh = (self.sh << 1 | sda) & 0xFF; self.n += 1
        elif self.state == 'mack':
            self.nak = sda

    def fall(self):
        s = self.state
        if s == 'recv' and self.n == 8:
            self.state = 'ack'; self.out = 0 if self.byte(self.sh) else 1
        elif s == 'ack':
            self.out, self.n, self.sh = 1, 0, 0
            if self.read:
                self.load()
            else:
                self.state = 'recv'
        elif s == 'send':
            self.n += 1
            if self.n == 8:
                self.state, self.out = 'mack', 1
            else:
                self.out = self.sh >> (7 - self.n) & 1
        elif s == 'mack':
            if self.nak: self.state, self.out = 'idle', 1
            else: self.load()

    def load(self):
        self.sh = self.mem[self.addr % len(self.mem)]; self.addr += 1; self.reads += 1
        self.state, self.n, self.out = 'send', 0, self.sh >> 7

    def byte(self, b):
        if self.stage == 0:
            self.dev, self.read = b, bool(b & 1)
            self.stage = 1
            self.log.append((round(self.vm.now / 1e6, 2), hex(b), hex(self.addr)))
            return b >> 4 == 0xA
        if self.stage == 1:
            self.addr = (self.dev >> 1 & 7) << 16 | b << 8; self.stage = 2
        elif self.stage == 2:
            self.addr |= b; self.stage = 3
        else:
            self.page[self.addr % len(self.mem)] = b; self.addr = self.addr & ~0xFF | (self.addr + 1) & 0xFF
        return True
