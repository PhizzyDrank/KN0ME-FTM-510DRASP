"""EXDMAC channel 0 (0x82800), software-started: SUB's framebuffer (external RAM, CS1) -> LCD (CS6)."""
import ctypes
B = 0x82800
IRQ = 126


class EXDMA:
    def __init__(self, vm):
        self.vm, self.count, self.log = vm, 0, []
        p = vm.p
        p.write_hooks[B + 0x1C] = self._cnt
        p.write_hooks[B + 0x1D] = self._req
        p.write_hooks[B + 0x1E] = lambda a, n, v: p.mem.__setitem__(a, p.mem.get(a, 0) & v)

    def _l(self, o, n=4):
        m = self.vm.p.mem
        return sum(m.get(B + o + i, 0) << 8 * i for i in range(n))

    def _set(self, o, v, n=4):
        for i in range(n):
            self.vm.p.mem[B + o + i] = v >> 8 * i & 0xFF

    def _cnt(self, a, n, v):
        self.vm.p.mem[a] = v & 1

    def _req(self, a, n, v):
        self.vm.p.mem[a] = v & 0xFF
        if v & 1 and self._l(0x1C, 1) & 1:
            self._start()

    def _start(self):
        sar, dar, cra, crb = self._l(0), self._l(4), self._l(8), self._l(12, 2)
        tmd, amd = self._l(0x10, 2), self._l(0x14)
        size, mode = 1 << (tmd >> 8 & 3), tmd >> 14
        if mode == 0:
            total = cra & 0xFFFF
        else:
            total = (cra >> 16 or 0x400) * (crb or 0x10000)
        self.log.append((sar, dar, cra, crb, tmd, amd, self._l(0x18)))
        self.count += 1
        sm = amd >> 14 & 3
        if dar == 0x2000000:
            data = self.vm.peek(sar, total * size)
            self.vm.lcd.block(data)
        if sm == 2:
            self._set(0, sar + total * size)
        self.vm.at(self.vm.time() + total * 271, self._done)     # 13 bus cycles of 48 MHz a pixel, by the wait states Yaesu sets: CS1 read 3+1, CS6 write 5+1 and 3 off

    def _done(self, t):
        m = self.vm.p.mem
        m[B + 0x1C] = 0; m[B + 0x1D] = 0
        m[B + 0x1E] = m.get(B + 0x1E, 0) | 0x10                  # DTIF
        if m.get(B + 0x13, 0) & 0x10:                            # DTIE
            self.vm.icu.request(IRQ)
