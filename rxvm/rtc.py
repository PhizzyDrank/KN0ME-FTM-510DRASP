"""RX RTC, calendar mode, following the host's clock at power-up."""
import datetime, os
B = 0x8C400


class RTC:
    def __init__(self, vm):
        self.vm, p = vm, vm.p
        t = os.environ.get('RXC_CLOCK')                 # a fixed start time, for runs that must be repeatable
        self.t0 = (datetime.datetime.fromisoformat(t) if t else datetime.datetime.now()).replace(microsecond=0)
        bcd = lambda v: v // 10 << 4 | v % 10
        reg = {2: lambda t: bcd(t.second), 4: lambda t: bcd(t.minute), 6: lambda t: bcd(t.hour), 8: lambda t: t.isoweekday() % 7,
               10: lambda t: bcd(t.day), 12: lambda t: bcd(t.month), 14: lambda t: bcd(t.year % 100)}
        for o, f in reg.items():
            p.read_hooks[B + o] = lambda a, n, f=f: f(self.now())
        p.write_hooks[0x8C424] = self._rcr2

    def now(self):
        return self.t0 + datetime.timedelta(microseconds=self.vm.now / 1000)

    def _rcr2(self, a, n, v):
        self.vm.p.mem[a] = v & ~0x06                    # RESET and ADJ30 finish at once
