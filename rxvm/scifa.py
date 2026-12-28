"""RX71M SCIFA (SCI8-11, 16-byte FIFOs), asynchronous bytes.  Regs: SMR 0, BRR 2, SCR 4, FTDR 6, FSR 8, FRDR A, FCR C, FDR E."""
BASE = {ch: 0xD0000 + 0x20 * (ch - 8) for ch in range(8, 12)}
VEC = {8: (100, 101), 9: (102, 103), 10: (104, 105), 11: (114, 115)}


class SCIFA:
    def __init__(self, vm, ch, pclk=96e6):
        self.vm, self.ch, self.pclk, self.base = vm, ch, pclk, BASE[ch]
        self.rxi, self.txi = VEC[ch]
        self.tx, self.on_tx, self.rxq = bytearray(), None, []
        self.pending, self.busy, self.rx_free = 0, 0, 0
        self.scr = 0
        b, p = self.base, vm.p
        p.write_hooks[b + 4] = self._scr
        p.read_hooks[b + 4] = lambda a, n: self.scr
        p.write_hooks[b + 6] = p.write_hooks[b + 7] = self._ftdr
        p.read_hooks[b + 8] = self._fsr
        p.write_hooks[b + 8] = lambda a, n, v: None
        p.read_hooks[b + 0xA] = self._frdr
        p.read_hooks[b + 0xE] = lambda a, n: self.pending << 8 | min(len(self.rxq), 16)

    def byte_ns(self):
        m = self.vm.p.mem
        return 1e9 * 10 * 32 * 4 ** (m.get(self.base, 0) & 3) * (m.get(self.base + 2, 0xFF) + 1) / self.pclk

    def _scr(self, a, n, v):
        old, self.scr = self.scr, v & 0xFFFF
        if v & 0xA0 == 0xA0 and old & 0xA0 != 0xA0 and self.pending <= 8:
            self.vm.icu.request(self.txi)
        if v & 0x50 == 0x50 and old & 0x50 != 0x50 and self.rxq:
            self.vm.icu.request(self.rxi)

    def _fsr(self, a, n):
        return (0x40 if not self.pending else 0) | (0x20 if self.pending <= 8 else 0) | (3 if self.rxq else 0)

    def _ftdr(self, a, n, v):
        b = v & 0xFF
        self.tx.append(b); self.pending += 1
        if self.on_tx:
            self.on_tx(b)
        self.busy = max(self.vm.time(), self.busy) + self.byte_ns()
        self.vm.at(self.busy, self._sent)

    def _sent(self, t):
        self.pending -= 1
        if self.pending in (8, 0) and self.scr & 0xA0 == 0xA0:
            self.vm.icu.request(self.txi)

    def receive(self, data):
        t = max(self.vm.now, self.rx_free)
        for b in data:
            t += self.byte_ns()
            self.vm.at(t, lambda tt, b=b: self._rx(b))
        self.rx_free = t

    def _rx(self, b):
        if self.scr & 0x10:
            self.rxq.append(b)
            if self.scr & 0x40:
                self.vm.icu.request(self.rxi)

    def _frdr(self, a, n):
        v = self.rxq.pop(0) if self.rxq else 0
        if self.rxq and self.scr & 0x40:
            self.vm.icu.request(self.rxi)
        return v
