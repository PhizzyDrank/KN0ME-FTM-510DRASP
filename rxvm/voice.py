"""A made-up voice for the simulated stations: 9 s of buzz with syllables, pauses and vowels, 16,000 samples a second.  No recording of anybody."""
import functools, io, math, random, struct, wave
RATE, SECONDS = 16000, 9
VOWELS = (700, 1200), (400, 2000), (300, 2300), (500, 900), (350, 800)


@functools.cache
def samples():
    rng, out = random.Random(510), []
    while len(out) < RATE * SECONDS:
        for _ in range(rng.randint(3, 6)):                                          # a word or two
            n, pitch, (f1, f2), loud = int(RATE * rng.uniform(.11, .24)), rng.uniform(105, 150), rng.choice(VOWELS), rng.uniform(.7, 1)
            parts = [(h, 1 / (1 + ((h * pitch - f1) / 130) ** 2) + .5 / (1 + ((h * pitch - f2) / 180) ** 2) + .04) for h in range(1, int(3200 / pitch))]
            for i in range(n):
                t = i / RATE; w = math.tau * pitch * (t + .1 * t * t); out.append(loud * math.sin(math.pi * i / n) ** .7 * sum(a * math.sin(h * w + 0.28 * h * h) for h, a in parts))
            out += [0.0] * int(RATE * rng.uniform(.015, .05))
        out += [0.0] * int(RATE * rng.uniform(.3, .6))
    out = out[:RATE * SECONDS]; top = max(map(abs, out)); return tuple(round(x * 26000 / top) for x in out)


@functools.cache
def wav():
    f = io.BytesIO()
    with wave.open(f, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(struct.pack(f'<{RATE * SECONDS}h', *samples()))
    return f.getvalue()
