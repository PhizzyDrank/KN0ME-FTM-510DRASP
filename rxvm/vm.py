"""FTM-510D CPU virtual machine: RX core + memory map + peripherals (one instance = one CPU)."""
import os, sys, collections, heapq
import ctypes as C
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rxcpu import RXCPU
from periph import Periph
from icu import ICU
from sci import SCI
from scifa import SCIFA
from image import load
from lcd import LCD
from i2c import EEPROM
from exdma import EXDMA
from timers import Timers, TPU_CH
from rtc import RTC
from adc import ADC
from line import Line, HOOK
from frontend import FrontEnd
from rf import RF
from dsp import DSP


def lib_for(name):
    """The core keeps its state in globals, so each CPU in one process gets its own copy of the library."""
    import shutil
    from rxcpu import LIB
    d = LIB.with_name(f'{LIB.stem}-{name}{LIB.suffix}')
    if not d.exists() or d.stat().st_mtime < LIB.stat().st_mtime:
        t = d.with_suffix(f'.{os.getpid()}'); shutil.copyfile(LIB, t); os.replace(t, d)   # a new file: macOS kills code changed in place
    return d


DECODED = {}                                            # image each core's decoded instructions belong to


class VM:
    def __init__(self, name, eeprom=None, backup=1):
        self.name = name
        base, img = load(name)
        self.cpu = cpu = RXCPU(lib_for(name))
        if DECODED.get(name) != hash(img):              # the core keeps decoded instructions from one radio to the next
            cpu.lib.rxc_flush_dcache(); DECODED[name] = hash(img)
        cpu.lib.rxc_set_endian(int(name == 'main'))     # MAIN runs with big-endian data, SUB little-endian
        cpu.map(0xFFC00000, 0x400000, b'\xff' * (base - 0xFFC00000) + img, readonly=True)
        cpu.map(0x00000000, 0x80000)                    # RAM
        cpu.map(0x00800000, 0x80000)                    # expansion RAM
        cpu.map(0x00100000, 0x10000, fill=0xFF)         # data flash
        if name == 'sub':
            cpu.map(0x07000000, 0x400000)               # CS1: external RAM (framebuffer and fonts)
        self.p = Periph(cpu)
        self.p.big = name == 'main'
        cpu.set_mmio(self.p.read, self.p.write)
        cpu.reset()
        cpu.set_reg('pc', base)                         # the boot loader above the application is not in the .SFL
        cpu.lib.rxc_native_init(2)                         # PCLKB = ICLK / 2
        self.icu = ICU(cpu)
        self.now, self.events, self.seq = 0.0, [], 0
        self.ns_per_cycle = 1e9 / 96e6                     # 12 MHz x16 / 2 (SUB's 1 ms loop: 750 x PCLKB/64, PCLKB 48 MHz)
        self.insns = self.waits = 0
        self.running, self.c0 = False, 0
        cpu.lib.rxc_cycles.restype = C.c_uint64
        self.adc = ADC(self)
        self.rtc = RTC(self)
        self.timers = Timers(self, 48e6)
        self.p.mem[0x80000] = 1                         # MDMONR: MD pin high, single-chip mode
        self.lcd = LCD(self) if name == 'sub' else None
        if name == 'sub':
            self.exdma = EXDMA(self)
        if name == 'sub':
            self.p.forced[(1, 2)] = 1                   # supply sense: low for a second starts the power-down
        if name == "main":
            blank = bytearray(b'\xff' * 0x480)
            blank[0x47F] = self.peek(0xFFE8FE72, 1)[0]  # factory-programmed region; must match this build's or "Firm ERR"
            self.eeprom = EEPROM(self, eeprom or bytes(blank))
            self.p.forced[(0xC, 0)] = 1                 # power sense: low makes MAIN shut down at once
            self.p.forced[(3, 3)] = 1                   # power key / panel's power request, held
            self.p.forced[(7, 5)] = 1                   # high = nobody else asks to transmit (the data jack, most likely); low, Yaesu's code keeps the microphones shut
            self.front = FrontEnd(self)
            self.rf = RF(self)
            self.dsp = DSP(self)
            self.adc.values[(0, 6)] = self.adc.values[(0, 7)] = 4095    # body microphone socket: no button held
            self.adc.values[(1, 3)] = 3230                  # supply: 13.8 V, by the firmware's own reckoning
            self.p.mem[0x8C2A0] = backup                # backup register: 1 woken from deep standby, 2 software reset, else a cold plug-in
        self.end = 0.0
        self.ending = None                              # 'reset' (software reset) or 'off' (deep standby), once the firmware asks for it
        self.p.write_hooks[0x800C2] = lambda a, n, v: v == 0xA501 and self._ending('reset')
        self.p.write_hooks[0x8C2A0] = self._dpsbkr
        self.sci = {ch: SCI(self, ch) for ch in range(10)}
        self.sci.update({ch: SCIFA(self, ch) for ch in ((8, 9, 10, 11) if name == 'sub' else ())})

        self._fast(os.environ.get('RXC_FAST', '1') != '0')
        self.line = Line(self) if name == 'sub' and self.peek(HOOK[0], 1) == HOOK[1] else None

    def _fast(self, on):
        """Registers the core may answer itself (rxcore/PATCHES.md).  Not stable: read hooks with side effects or time in them."""
        L, p = self.cpu.lib, self.p
        C.c_int.in_dll(L, 'rxc_fast_on').value = int(on)
        L.rxc_run_time.argtypes = [C.c_double, C.c_uint64, C.c_double]
        L.rxc_skip_cycles.argtypes = [C.c_uint64]
        L.rxc_shorten.argtypes = [C.c_uint64]
        L.rxc_counter.argtypes = [C.c_int, C.c_uint32, C.c_int, C.c_double, C.c_double, C.c_double, C.c_int64]
        flags = (C.c_uint8 * 0x20000).in_dll(L, 'rxc_reg_stable')
        pure = set(range(0x8C040, 0x8C040 + 23)) | {b + 0x20 + 2 * ch for b in (0x89000, 0x89100) for ch in range(21)} | {0x8003C}
        for i in range(0x20000):
            a = 0x80000 + i
            flags[i] = 3 if L.rxc_native_reg(a) else a not in p.read_hooks or a in pure
        for ch in self.timers.tpu:
            flags[TPU_CH[ch] + 5 - 0x80000] = 2         # TSR: holds until the next compare match
        self.timers.native(L)

    def supply_lost(self):
        """MAIN's supply sense (PC0) falls; the same pin is IRQ14 (vector 78), whose handler saves the frequencies and stops."""
        self.p.forced[(0xC, 0)] = 0; self.icu.request(78)

    def _dpsbkr(self, a, n, v):
        m = self.p.mem
        m[a] = v & 0xFF
        if v == 1 and m.get(0x8000D, 0) & 0x80 and m.get(0x8C280, 0) & 0x80:   # SBYCR.SSBY, DPSBYCR.DPSBY: MAIN's last write before WAIT
            self._ending('off')

    def restarted(self):
        """This CPU after a software reset: same RAM and EEPROM, registers and peripherals from the start."""
        new = VM(self.name, bytes(self.eeprom.mem) if self.name == 'main' else None, self.p.mem.get(0x8C2A0, 0))
        for (base, size, ro), old, buf in zip(self.cpu._maps, self.cpu._bufs, new.cpu._bufs):
            if not ro:
                C.memmove(buf, old, size)
        new.now, new.insns = self.now, self.insns
        if self.name == 'main':
            new.eeprom.writes = self.eeprom.writes; new.rf.set(self.rf.stations)
        return new

    def _ending(self, how):
        self.ending = how
        if self.running:
            self.cpu.lib.rxc_shorten(1)

    def time(self):
        """Emulated ns, also inside a CPU slice."""
        return self.now + (self.cpu.lib.rxc_cycles() - self.c0) * self.ns_per_cycle if self.running else self.now

    def peek(self, a, n):
        for (base, size, ro), buf in zip(self.cpu._maps, self.cpu._bufs):
            if base <= a and a + n <= base + size:
                return bytes(memoryview(buf)[a - base:a - base + n])
        raise ValueError(f'peek {a:#x}+{n}')

    def poke(self, a, data):
        for i, b in enumerate(data):
            self.cpu.lib.rxc_write8(a + i, b)

    def at(self, t, fn):
        heapq.heappush(self.events, (t, self.seq, fn)); self.seq += 1
        if self.running and t < self.end:               # due inside the running slice: end the slice there
            self.end = t
            self.cpu.lib.rxc_shorten(max(1, int((t - self.now) / self.ns_per_cycle) + 1))

    def run_ms(self, ms, slice_ns=200_000):
        end = self.now + ms * 1e6
        while self.now < end:
            nxt = min(self.events[0][0] if self.events else end, end)
            self.c0, self.running = self.cpu.lib.rxc_cycles(), True
            self.end = min(nxt, self.now + slice_ns)
            self.cpu.lib.rxc_run_time(self.now, self.c0, self.ns_per_cycle)
            reason, done = self.cpu.run(max(1, int((self.end - self.now) / self.ns_per_cycle)))
            self.running = False
            self.insns += self.cpu.last_insns
            self.now += done * self.ns_per_cycle
            if self.ending:
                return 0
            if reason == 1:
                # asleep: on to the next event, ours or the core's
                self.waits += 1; nat = C.c_uint64.in_dll(self.cpu.lib, 'rxc_nat_next').value
                t = min(self.events[0][0] if self.events else end, end, self.now + (nat - self.cpu.lib.rxc_cycles()) * self.ns_per_cycle + 1)
                self.cpu.lib.rxc_skip_cycles(max(1, int((t - self.now) / self.ns_per_cycle))); self.now = max(self.now + 1, t)
            elif reason:
                return reason
            while self.events and self.events[0][0] <= self.now:
                t, _, fn = heapq.heappop(self.events); fn(t)
        return 0
