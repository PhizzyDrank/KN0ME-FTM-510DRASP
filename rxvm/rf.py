"""The air: simulated FM and C4FM stations (those with a `call`), and what they do to the two receivers' analog outputs.  Not Yaesu firmware: this is the stand-in for
the antenna and the receiver chips.  Everything after it (squelch, S-meter, busy light, scope, scanning) is the firmware's own work.

Each receiver gives MAIN: signal strength (ADC 0/2, 0/4), discriminator noise (ADC 0/1, 0/3) and the synthesizer's lock pin (P02, PA1)."""
import math, random
from frontend import IF

RSSI, NOISE, LOCK = {1: (0, 2), 2: (0, 4)}, {1: (0, 1), 2: (0, 3)}, {1: (0, 2), 2: (0xA, 1)}
STATIONS = [dict(mhz=144.05, level=6, sound='voice'), dict(mhz=145.0, level=9, sound='tone'), dict(mhz=146.52, level=4, sound='morse'),
            dict(mhz=144.1, level=7, sound='voice', call='W1AW'), dict(mhz=430.1, level=6, sound='voice', call='W1AW'),
            dict(mhz=430.05, level=8, sound='morse'), dict(mhz=433.0, level=5, sound='voice'), dict(mhz=446.0, level=10, sound='tone')]


AMPLIFIER = 18.5                                         # dB behind the volume chips, for the window: at Yaesu's usual setting (84) a voice then plays at 0.15 of full. The real one is not known


class RF:
    def __init__(self, vm, stations=None):
        self.vm, self.stations, self.rng = vm, [dict(s) for s in (STATIONS if stations is None else stations)], random.Random(510)
        self.heard, self.line = {1: None, 2: None}, []       # line: what goes to the panel's sound input (rxvm/line.py)
        vm.front.tuned = self.apply
        for pin in LOCK.values(): vm.p.forced[pin] = 1  # without lock the firmware neither opens the squelch nor transmits
        self._tick(0)

    def set(self, stations):
        self.stations = [dict(s) for s in stations]
        for rx in (1, 2): self.apply(rx)

    def freq(self, rx):
        """What the receiver is tuned to (MHz).  UHF mixes from below, all else from above; 286-400 MHz is taken for UHF's image."""
        lo = self.vm.front.lo[rx]
        return None if lo is None else lo + IF[rx] if lo >= 343.2 else lo - IF[rx]

    def level(self, rx):
        """Strongest station inside the channel filter: (S-meter steps 0-10, station)."""
        f, best = self.freq(rx), (0, None)
        for s in self.stations if f else ():
            off = abs(f - s['mhz']) * 1000
            v = s['level'] - max(0, off - 6) * 0.9      # 12.5 kHz wide, then falling by one step a kHz
            if v > best[0]: best = (v, s)
        return best

    def apply(self, rx):
        vm, (lv, s) = self.vm, self.level(rx)
        self.heard[rx] = s if lv > 0.3 else None
        a = vm.adc.values
        a[RSSI[rx]] = int(620 + 105 * lv + self.rng.uniform(-25, 25))
        a[NOISE[rx]] = int(1900 * math.exp(-0.9 * lv) + 60 + self.rng.uniform(-15, 15))

    def _tick(self, t):
        for rx in (1, 2): self.apply(rx)
        self.line = [(what, 10 ** (db / 20)) for loud, what, _, db in self.outputs() if loud] if hasattr(self.vm, 'dsp') else []
        d = self.vm.p.mem.get(0x8C02D, 0)
        if d & 0x44 == 0x40: self.line.append(('rear mic', 1))         # PD6 high, PD2 low: the rear microphone goes to the panel (worked out from Yaesu's recorder and VOX, not seen on a board)
        self.n = getattr(self, 'n', 0) + 1
        d = getattr(self.vm, 'dsp', None)
        if d and self.n % 2:
            s = d.digital and self.heard[2] or {}; d.receive(s.get('call'), s.get('spare', ''))
        self.vm.at(self.vm.now + 50e6, self._tick)

    def audio(self):
        """outputs() for the loudspeaker: a station's own loudness (`db`, 0 = as recorded) is in the volume."""
        return [[round(min(1, loud * 10 ** ((db + AMPLIFIER) / 20)), 3) if loud else 0, what, mhz] for loud, what, mhz, db in self.outputs()]

    def outputs(self):
        """What the loudspeaker gets, upper band then lower: volume 0-1 as the firmware set the volume chips (0 while it mutes the band)
        and what to play.  The firmware's mute lines: P73 low = amplifier on, P93 = receiver 1, PD0 = receiver 2.  1 dB a step and 119 = 0 dB as in Yaesu's own table
        (0xFFE9032D) and what is known of the chip, an NJU72341 by its address; not measured on a board."""
        vm = self.vm; io = lambda port: vm.p.mem.get(0x8C020 + port, 0)
        on, low, vol = not io(7) & 8, vm.dsp.lower, vm.front.volume['B2'].regs
        out = []
        for band in (0, 1):
            rx = 2 if band == low else 1
            v, s = vol.get(3 - rx, 0), self.heard[rx]        # register 1 is receiver 2's: it follows the selected band's knob, whichever band that is
            loud = 10 ** ((min(v, 119) - 119) / 20) if v and on and (io(0xD) & 1 if rx == 2 else io(9) >> 3 & 1) else 0
            what = 'hiss' if not s else s['sound'] if not s.get('call') or rx == 2 and vm.dsp.digital else 'data'
            out.append((loud, what if loud else '', s['mhz'] if s and loud else 0, s.get('db', 0) if s else 0))
        return out
