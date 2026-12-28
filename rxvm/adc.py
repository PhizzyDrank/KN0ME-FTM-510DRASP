"""S12ADC units 0/1: ADST (ADCSR bit 15) starts a scan that finishes 5 us later.  values[(unit, ch)] = 12-bit input."""
class ADC:
    SRC = {0: 64, 1: 68}                                # interrupt B sources S12ADI0/1 (SUB routes 64)

    def __init__(self, vm):
        self.vm, self.values, m = vm, {}, vm.p.mem
        for u, b in ((0, 0x89000), (1, 0x89100)):
            for off in (0, 1):
                vm.p.write_hooks[b + off] = lambda a, n, v, u=u, b=b: self._w(u, b, a, n, v)
            for ch in range(21):
                vm.p.read_hooks[b + 0x20 + 2 * ch] = lambda a, n, u=u, ch=ch, b=b: self.values.get((u, ch), 0x800) >> (0, 2, 4, 0)[m.get(b + 0xE, 0) >> 1 & 3]   # ADCER.ADPRC

    def _w(self, u, b, a, n, v):
        m = self.vm.p.mem
        was = m.get(b + 1, 0) & 0x80
        for i in range(n):
            m[a + i] = v >> 8 * i & 0xFF
        if m.get(b + 1, 0) & 0x80 and not was:
            self.vm.at(self.vm.time() + 5000, lambda t: self._done(u, b))

    def _done(self, u, b):
        m = self.vm.p.mem
        m[b + 1] = m.get(b + 1, 0) & 0x7F
        if m.get(b + 1, 0) & 0x10:                      # ADIE
            self.vm.timers.source_b(self.SRC[u])
