"""Both CPUs of the FTM-510D in lockstep (1 ms steps), joined by the 500 kbaud panel link (SUB SCI2 <-> MAIN SCI6).

Radio(procs=2) runs MAIN in its own process, so the two CPUs use two cores; Radio(procs=1) keeps both here (tests, fork-based
probing, single stepping).  They share nothing during a step and bytes are handed over between steps, so both give the same run."""
import os
import multiprocessing as mp
from vm import VM
from panel import Panel


class Main:
    """MAIN with its link and power input: the same steps in this process or in a child."""
    def __init__(self, eeprom, cold=False):
        self.vm, self.on = VM('main', eeprom, 0 if cold else 1), False

    def step(self, ms, now, power, data, reset=False):
        """One step; returns the bytes sent to SUB, None, 'reset' or 'off' (deep standby, which only the power key ends), and what is heard."""
        if reset:
            self.vm = self.vm.restarted()
            self.on = self.vm.p.mem.get(0x8C2A0) == 2   # MAIN's own reset; after SUB's it waits for SUB again, as at power-up
            self.vm.now = now
        vm = self.vm
        vm.p.forced[(3, 3)] = power
        if power and not self.on:
            self.on, vm.now = True, now
        if not self.on:
            return b'', None, []
        if data:
            vm.sci[6].receive(data)
        reason = vm.run_ms(ms)
        if reason:
            raise RuntimeError(f'main stopped: reason {reason} pc {vm.cpu.stop_pc:#x} code {vm.cpu.stop_code:#x}')
        return vm.sci[6].sent(), vm.ending, vm.rf.line


def _child(pipe, eeprom, cold=False):
    import signal
    signal.signal(signal.SIGINT, signal.SIG_IGN)        # the parent decides when to stop
    m = Main(eeprom, cold)
    pipe.send((True, None))
    while True:
        try:
            f, a = pipe.recv()
        except EOFError:
            return
        try:
            pipe.send((True, m.step(*a) if f == 'step' else eval(f, {'m': m.vm, 'a': a})))
        except Exception as e:
            pipe.send((False, repr(e)))


class Radio:
    def __init__(self, step_ms=1.0, eeprom=None, procs=1, cold=False):
        """cold: the supply has just come (back), instead of the POWER key waking a radio that was off."""
        self.step, self.log, self.pipe = step_ms, None, None
        if procs == 2:
            ctx = mp.get_context('spawn')
            self.pipe, far = ctx.Pipe()
            self.proc = ctx.Process(target=_child, args=(far, eeprom, cold), daemon=True); self.proc.start(); far.close()
        else:
            self._main = Main(eeprom, cold)
        self.sub, self.to_main, self.to_sub = VM('sub'), b'', b''
        self.reset, self.resets = False, 0
        self.off = False                                # switched off: start a new Radio with the EEPROM's contents to switch on
        self.panel = Panel(self.sub)
        if self.pipe:
            self._reply()

    @property
    def main(self):
        return self._main.vm                            # procs=1 only; a new object after MAIN resets itself

    def _reply(self):
        ok, v = self.pipe.recv()
        if not ok:
            raise RuntimeError('MAIN: ' + v)
        return v

    def main_do(self, expr, *a):
        """Evaluate a Python expression on MAIN's VM (`m`, arguments in `a`), wherever it runs."""
        if self.pipe:
            self.pipe.send((expr, a)); return self._reply()
        return eval(expr, {'m': self.main, 'a': a})

    def cut(self, hold=20):
        """The supply is gone, no POWER key first (ignition off, a pulled plug).  The radio lives on for `hold` ms, from its capacitors; how long a real one
        does is not known.  0 = dead at once.  Returns the settings memory as it is left; start again with Radio(eeprom=..., cold=True)."""
        if hold: self.sub.p.forced[(1, 2)] = 0; self.main_do('m.supply_lost()')
        for _ in range(hold):
            n = self.resets; self.run_ms(1)
            if self.off or self.resets > n: break
        self.off = True
        return self.main_do('bytes(m.eeprom.mem)')

    def run_ms(self, ms):
        sub, end = self.sub, self.sub.now + ms * 1e6
        while sub.now < end and not self.off:
            # SUB's P34 = "body on": it goes high 0.57 s after SUB starts (that it is MAIN's P33 is worked out, not from a schematic).
            # MAIN starts then: started together, it gives up on SUB (20 tries, 1.1 s) before SUB is ready to answer
            args = (self.step, sub.now, sub.p.mem.get(0x8C023, 0) >> 4 & 1, self.to_main, self.reset)
            if self.pipe:
                self.pipe.send(('step', args))
            if self.to_sub:
                sub.sci[2].receive(self.to_sub)
            reason = sub.run_ms(self.step)
            self.to_main = sub.sci[2].sent()
            self.to_sub, how, line = self._reply() if self.pipe else self._main.step(*args)
            self.off, self.reset = how == 'off', False
            if sub.line: sub.line.heard = line
            if reason:
                raise RuntimeError(f'sub stopped: reason {reason} pc {sub.cpu.stop_pc:#x} code {sub.cpu.stop_code:#x}')
            if how == 'reset' or sub.ending:
                # MAIN's reset takes its outputs, and with them the panel's supply, down: both start again.  MAIN keeps its RAM.
                now = sub.now; sub = self.sub = VM('sub'); sub.now = now
                self.panel.rebind(sub); self.to_main = self.to_sub = b''
                self.reset, self.resets = True, self.resets + 1
            if self.log is not None:
                for n, b in (('sub', self.to_main), ('main', self.to_sub)):
                    if b: self.log.append((round(sub.now / 1e6, 1), n, b))

    def close(self):
        if self.pipe:
            self.pipe.close(); self.proc.join(2); self.pipe = None
