"""The sound on the panel's converter 0, input 1 (Yaesu's voice recorder), 16,000 samples a second, each with the converter's interrupt.  It is there only while the
panel's P21 is high, which Yaesu's body asks for while it records (on a real radio, 2026-12-26, the input followed something else without it).  Simulated: the sum of what both receivers put out while their mute lines are open, before the volume, as strong as fits 12 bits.
The microphones, worked out from the switches Yaesu sets for his recorder and VOX and not seen on a board: with P21 low, the front one while the panel's PC5 is high, the rear one
while the panel's P83 is high and the body lets it out (rxvm/rf.py).  `mic` says what is spoken into each.
Only with mods/level.py, for it costs time; Yaesu's own use, the recorder, needs a memory card the emulator does not have."""
import math, random
import voice
RATE, HOOK = 16000, (0xFFF36070, b'\x04')


def sounds():
    v = voice.samples(); top = max(map(abs, v)); rng = random.Random(16)
    tone = lambda f, a, n: [round(a * math.sin(math.tau * f * i / RATE)) for i in range(n)]
    dit = [1, 0] ; dah = [1, 1, 1, 0]; keyed = [u for c in ('-.-.', '--.-') for u in [x for m in c for x in (dit if m == '.' else dah)] + [0, 0]] + [0] * 4
    t = tone(700, 1000, RATE); n = RATE * 60 // 1000
    symbols = [rng.choice((-3, -1, 1, 3)) * 330 for _ in range(4800)]
    return {'voice': [x * 1500 // top for x in v], 'tone': tone(1000, 1000, RATE), 'morse': [t[i % RATE] * keyed[i // n] for i in range(n * len(keyed))],
            'hiss': [round(rng.gauss(0, 330)) for _ in range(RATE)], 'data': [symbols[i * 3 // 10] for i in range(RATE)]}


class Line:
    def __init__(self, vm):
        self.mic = {'front': 'voice', 'rear': 'voice'}
        self.vm, self.heard, self.n, self.sounds, self.on = vm, [], 0, sounds(), vm.now
        vm.at(vm.now + 1e9 / RATE, self._sample)

    def _sample(self, t):
        self.n += 1; v = 2048
        pin = lambda port, bit: self.vm.p.mem.get(0x8C020 + port, 0) >> bit & 1
        rear = any(w == 'rear mic' for w, _ in self.heard)
        for w, times in self.heard if pin(2, 1) else [(self.mic[m], 1) for m, on in (('front', pin(12, 5)), ('rear', pin(8, 3) and rear)) if on]:
            if s := self.sounds.get(w): v += round(s[self.n % len(s)] * times)
        self.vm.adc.values[(0, 1)] = max(0, min(4095, v))
        if self.vm.p.mem.get(0xC1A80, 0) & 0x40 and self.vm.p.mem.get(0x89001, 0) & 0x10: self.vm.timers.source_b(64)      # the sample timer (MTU6) runs and the converter's interrupt is on
        self.vm.at(self.on + (self.n + 1) * 1e9 / RATE, self._sample)
