"""The 510D's front panel as SUB sees it: 16 keys (ADC ladders and pins), 5 rotary knobs, resistive touch screen.

Found in SUB's scan code (0xFFF2C81C-0xFFF2D760):
  ladder input: 4095 idle, 1924-2334 key A, 2486-2858 key B, 1475-1871 both
  touch: ADC 7 = 288 + 11.4 x, ADC 6 = 384 + 14.9 y; ADC 7 at 255 or less = not touched
  knobs: an interrupt on both edges of pin A; the direction is A against B
"""
# number: ('adc', (unit, channel), 'A'|'B') or ('pin', port, bit) -- pins are low when pressed
KEYS = {0: ('adc', (1, 20), 'A'), 1: ('adc', (1, 20), 'B'), 2: ('adc', (1, 19), 'B'), 3: ('adc', (1, 19), 'A'),
        4: ('pin', 6, 1), 5: ('adc', (1, 18), 'A'), 6: ('adc', (0, 4), 'A'), 7: ('pin', 5, 5),
        8: ('adc', (0, 5), 'A'), 9: ('adc', (1, 18), 'B'), 10: ('adc', (0, 5), 'B'), 11: ('adc', (0, 4), 'B'),
        12: ('pin', 0x12, 3), 13: ('pin', 0x12, 5), 14: ('pin', 5, 6), 15: ('pin', 2, 4)}
# knob: (IRQ vector, pin A, pin B, count variable)
KNOBS = {0: (69, (1, 5), (1, 4), 0xE65A), 1: (78, (0xC, 0), (7, 3), 0xE65C), 2: (71, (1, 7), (2, 0), 0xE65E),
         3: (68, (0xF, 5), (0, 7), 0xE660), 4: (79, (6, 7), (7, 0), 0xE662)}
LEVEL = {'': 4095, 'A': 2130, 'B': 2672, 'AB': 1670}


class Panel:
    def __init__(self, vm):
        self.down, self.pos = set(), {k: 0 for k in KNOBS}
        self.rebind(vm)

    def rebind(self, vm):
        """Connect to SUB (again, after it has reset itself): whatever is held stays held."""
        self.vm, self.f, self.adc = vm, vm.p.forced, vm.adc.values
        for k, d in KEYS.items():
            self._apply(k)
        for v, a, b, _ in KNOBS.values():
            self.f[a] = self.f[b] = 1
        for ch in (0, 1, 2, 3):
            self.adc.setdefault((0, ch), 0x800)
        self.adc[(0, 3)] = self.adc[(0, 2)] = 4095      # hand microphone keypad lines; lower = a mic button is held
        self.release()

    def _apply(self, k):
        d = KEYS[k]
        if d[0] == 'pin':
            self.f[d[1:]] = 0 if k in self.down else 1
        else:
            self.adc[d[1]] = LEVEL[''.join(sorted(x[2] for n, x in KEYS.items() if n in self.down and x[1] == d[1] and x[0] == 'adc'))]

    def key(self, k, down=True):
        (self.down.add if down else self.down.discard)(k)
        self._apply(k)

    def tap(self, k, ms=120):
        self.key(k)
        self.vm.at(self.vm.now + ms * 1e6, lambda t: self.key(k, False))

    def touch(self, x, y):
        self.adc[(0, 7)], self.adc[(0, 6)] = round(288 + 11.4 * x + 6), round(384 + 14.9 * y + 8)

    def release(self):
        self.adc[(0, 7)], self.adc[(0, 6)] = 0, 0

    def tap_at(self, x, y, ms=150):
        self.touch(x, y)
        self.vm.at(self.vm.now + ms * 1e6, lambda t: self.release())

    def turn(self, knob, steps):
        """steps > 0 = clockwise.  One step = one edge of A, 6 ms apart."""
        vec, a, b, _ = KNOBS[knob]
        t0 = max(self.vm.now, getattr(self, 'busy', 0))
        for i in range(abs(steps)):
            self.vm.at(t0 + (i + 1) * 6e6, lambda t: self._edge(vec, a, b, steps > 0))
        self.busy = t0 + abs(steps) * 6e6

    def _edge(self, vec, a, b, cw):
        lvl = self.f[a] ^ 1
        self.f[a], self.f[b] = lvl, lvl if cw else lvl ^ 1
        self.vm.icu.request(vec)

    def mic(self, row=None, col=None):
        """Hand microphone keypad, a 5x5 resistor matrix (MAIN 0xFFF1C124); row/col 0-4, no arguments = released."""
        lv = lambda i: 4095 if i is None else (8, 53, 100, 147, 200)[i] * 16
        self.adc[(0, 3)], self.adc[(0, 2)] = lv(col), lv(row)
