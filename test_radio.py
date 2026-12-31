"""Checks against the radio's own firmware (about 1 min): sh r.sh test_radio.py"""
import math, hashlib, json, os, struct, sys, unittest, zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / 'rxvm'), str(ROOT / 'mods')]
import c4fm, looks
os.environ['RXC_ACCEL'] = '0'
os.environ['RXC_CLOCK'] = '2026-01-01T12:00:00'         # else runs differ when a minute passes between their starts
MEM = "(lambda h: ([h.update(bytes(memoryview(b)[:s])) for (x, s, ro), b in zip(m.cpu._maps, m.cpu._bufs) if not ro], " \
      "(h.hexdigest(), m.cpu.reg('pc'), m.insns, m.cpu.lib.rxc_cycles()))[1])(__import__('hashlib').md5())"


def play(job):
    """Boot, run a list of steps, return what each left: page type and screen hash; then memory, registers, undefined opcodes."""
    procs, fast, blank, steps = job
    os.environ['RXC_FAST'] = str(fast)
    from radio import Radio
    r = Radio(eeprom=None if blank else (ROOT / 'state/test-eeprom.bin').read_bytes(), procs=procs)
    r.run_ms(9500); p, out = r.panel, []
    look = lambda: out.append((r.sub.peek(0x5BFBC, 1).hex(), hashlib.md5(bytes(r.sub.lcd.fb)).hexdigest()))
    look()
    for s in steps:
        if s[0] == 'key': p.key(s[1]); r.run_ms(s[2]); p.key(s[1], False)
        elif s[0] == 'turn': p.turn(s[1], s[2])
        elif s[0] == 'touch': p.touch(s[1], s[2]); r.run_ms(200); p.release()
        r.run_ms(600); look()
    end = eval(MEM, {'m': r.sub}), r.main_do(MEM), r.sub.cpu.undef()[0], r.main_do('m.cpu.undef()[0]'), r.main_do('bytes(m.eeprom.mem[0x2C8:0x2D2])')
    r.close()
    return out, end


def on_air(_):
    """Simulated stations, the voice chip, transmit and switching off, in one session; returns what was seen on the way."""
    os.environ['RXC_FAST'] = '1'
    from radio import Radio
    from rf import STATIONS
    r = Radio(eeprom=(ROOT / 'state/test-eeprom.bin').read_bytes()); m, p, see = r.main, r.panel, {}
    STEP = {}
    m.rf.set(STATIONS)
    def key(k, ms=120): p.key(k); r.run_ms(ms); p.key(k, False); r.run_ms(700)
    def tune(mhz):
        """Turns DIAL until the selected band's receiver is there, whatever the step."""
        for _ in range(12):
            f = m.rf.freq(2); step = STEP.get(f > 300, 0.0125)
            if abs(f - mhz) < 0.001: break
            n = max(-40, min(40, round((mhz - f) / step))) or 1
            p.turn(0, n); r.run_ms(600); STEP[f > 300] = abs(m.rf.freq(2) - f) / abs(n) or step
        r.run_ms(2200)
    light = lambda y: int.from_bytes(bytes(r.sub.lcd.fb)[(y * 320 + 3) * 2:][:2], 'little')     # busy / transmit light: 80 upper, 210 lower half
    red, green = lambda v: v >> 11 > 20 and not v >> 5 & 63, lambda v: v >> 5 & 63 > 40 and v >> 11 < 8
    screen = lambda: hashlib.md5(bytes(r.sub.lcd.fb)).hexdigest()
    r.run_ms(10500)
    see['chip'] = [d[0] for t, d in m.dsp.got][:3], b'N0CALL' in b''.join(d for t, d in m.dsp.got)
    see['quiet'] = green(light(80)), m.rf.audio()
    tune(144.05); see['fm'] = green(light(80)), m.rf.audio()
    p.turn(4, 6); r.run_ms(400); see['louder'] = m.rf.audio()[0][0] > see['fm'][1][0][0]; p.turn(4, -6)
    p.key(15); r.run_ms(800); see['tx'] = red(light(80)), m.rf.audio()[0][0], round(m.front.lo[2], 3); p.key(15, False); r.run_ms(1000)
    see['tx end'] = red(light(80)), green(light(80))
    key(6); tune(144.1); see['digital'] = green(light(80)), m.rf.audio()[0][1], m.dsp.call and m.dsp.call[1]
    def name(call):
        """Pictures of the frequency's place on the screen while `call` is on the air."""
        m.rf.set([dict(mhz=144.1, level=7, sound='voice', call=call)]); r.run_ms(2500); got = set()
        for _ in range(8): r.run_ms(250); got.add(hashlib.md5(bytes(r.sub.lcd.fb)[82 * 640:126 * 640]).hexdigest())
        return got
    a, b, c = name('W1AW'), name('K9ZZZ'), name('W1AW'); see['callsign shown'] = a == c and a != b
    m.rf.set(STATIONS); r.run_ms(500)
    p.key(15); r.run_ms(800); see['digital tx'] = red(light(80)), m.dsp.sending; p.key(15, False); r.run_ms(1500)
    see['digital tx end'] = red(light(80)), m.dsp.sending, m.dsp.digital
    m.rf.set([]); r.run_ms(1500)                         # a clear channel: the radio waits for one
    p.key(6); on = []
    for i in range(40): r.run_ms(100); on.append(red(light(80))); i == 12 and p.key(6, False)
    see['wires'] = [any(on), on[-1]]; key(6, 1300); r.run_ms(800); m.rf.set(STATIONS)
    key(10); key(6); tune(430.1); see['lower'] = m.dsp.lower, m.dsp.call and m.dsp.call[1], [a[1] for a in m.rf.audio()]
    want = [round(m.rf.freq(i), 2) for i in (2, 1)]
    p.key(7)
    for _ in range(60):
        if r.off: break
        r.run_ms(100)
    see['off'] = r.off
    r = Radio(eeprom=bytes(r.main.eeprom.mem)); r.run_ms(10500)
    see['kept'] = want, [round(r.main.rf.freq(i), 2) for i in (2, 1)]
    return see


def colours(look):
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = look, '1'
    from radio import Radio
    r = Radio(eeprom=(ROOT / 'state/test-eeprom.bin').read_bytes()); r.run_ms(10500); f = bytes(r.sub.lcd.fb)
    return f[80 * 640:128 * 640], f[176 * 640:220 * 640], (r.sub.cpu.undef()[0], r.main.cpu.undef()[0])


def bars(look):
    """Whole screens: a strong station with the voltage in the strip, the scope, the function list, the setup menu and the keypad."""
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = look, '1'
    from radio import Radio
    r = Radio(eeprom=(ROOT / 'state/test-eeprom.bin').read_bytes()); p, out = r.panel, []
    def key(k, ms=120): p.key(k); r.run_ms(ms); p.key(k, False); r.run_ms(1500)
    p.key(1); p.key(11); r.run_ms(3500); p.key(1, False); p.key(11, False); r.run_ms(8000)
    r.main.rf.set([dict(mhz=round(r.main.rf.freq(2), 3), level=9, sound='tone')]); r.run_ms(2500); out.append(bytes(r.sub.lcd.fb)); r.main.rf.set([]); r.run_ms(1500)
    for go, back in (((4,), (4,)), ((1,), (9,)), ((1, 1300), (9,)), ((14, 1300), (9,))): key(*go); out.append(bytes(r.sub.lcd.fb)); key(*back); key(9)
    return out


def bright(look):
    """The brightness menu, two steps more than it has down, then up: stored number and backlight output each time; the strip's right end; the scope; the FUNC + GM flag."""
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = look, '1'
    from radio import Radio
    from probe import steps
    r = Radio(eeprom=(ROOT / 'state/test-eeprom.bin').read_bytes()); r.run_ms(10500); m, s, strip = r.main, r.sub, lambda: bytes(r.sub.lcd.fb)[:22 * 640]
    first = strip(); m.adc.values[(1, 3)] = 2700; r.run_ms(4000); low = strip(); flag = m.peek(0x809E8E, 1)[0] >> 3 & 1
    steps(r, 'k4 w2500'); scope = bytes(s.lcd.fb)[156 * 640:236 * 640]; steps(r, 'k4 w900 k9 w900 h1 w900 n3,1 w400 k1 w900'); see = []
    import dimmer; clicks = len(dimmer.STEPS) + 1
    for d in [0] + [-1] * clicks + [1] * clicks:
        if d: steps(r, f'n3,{d} w800')
        see.append((m.eeprom.mem[0x28F], s.p.mem.get(0x88042, 0) | s.p.mem.get(0x88043, 0) << 8))
    return see, first, low, scope, flag, (m.cpu.undef()[0], s.cpu.undef()[0])


def scopecolour(lines):
    """SCOPE COLOR: every colour by knob, both ends, sent to the panel; the bars in its shades and nothing else, Yaesu's own with BLUE; kept through a cut; wrong bytes.  lines: on a line of its own"""
    import release, scopemenu
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.PLAIN if lines else ',' * 10 + 'OCEAN,,,,,1', '1'
    from radio import Radio
    from probe import steps
    from scope import shade, TALL
    N = scopemenu.NAMES; E = named(0xA0); see = {}; colour = lambda r: scopemenu.stored({0xA3: r.main.peek(0x809EB7, 1)[0], 0xB2: r.main.peek(0x809EC6, 1)[0]}, scope='OCEAN'); wire = lambda r: r.sub.peek(0xE16A, 1)[0]
    def start(e): r = Radio(eeprom=bytes(e), cold=True); r.run_ms(10500); r.main.rf.set([dict(mhz=round(r.main.rf.freq(2) + d * .005, 4), level=l, sound='tone') for d, l in ((-9, 6), (0, 9), (5, 4), (12, 8))]); return r
    faults = lambda r: (r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0])
    r = start(E); see['first'] = colour(r); steps(r, 'h1 w900'); r.main.poke(0x809ABA, b'\2'); steps(r, 'n3,1 w300 n3,-1 w400' if lines else 'w300')
    for _ in range(6):
        if r.main.peek(0x809ABA, 1)[0] == 3 and (not lines or r.main.peek(0x4804, 1)[0] == 3 ^ 0xA5): break
        steps(r, 'n3,1 w400')
    steps(r, 'k1 w500'); wide = lambda: r.main.peek(0x809EF9 if r.main.peek(0x809EFD, 1)[0] & 64 else 0x809F09, 1)[0] >> 5 & 1; was = wide(); walk = []
    for d in [-1] * 17 + ([-1] if lines else []): steps(r, f'n3,{d} w250'); walk.append((colour(r), wire(r)))
    order = [k for k in N if k != 'BLUE']; number = lambda k: 1 if k == 'BLUE' else order.index(k) + 2
    see['walk'] = [w[0] for w in walk] == N[16::-1] + (N[:1] if lines else []); see['sent'] = all(w == number(k) for k, w in walk); see['width stays'] = wide() == was
    steps(r, 'n3,1 w300 ' * 12 + 'k9 w900 k9 w900'); see['chosen'] = colour(r); e = r.cut(); see['faults'] = faults(r); r = start(e); see['after a cut'] = colour(r), wire(r) == number(see['chosen'])
    steps(r, 'k4 w3500'); low = lambda: [struct.unpack_from('<320H', bytes(r.sub.lcd.fb), 640 * y) for y in range(156, 236)]; ground = {0, 0x3186}
    def bars(): p = low(); return {(len(p) - y, c) for y, l in enumerate(p) for x, c in enumerate(l) if x not in (159, 160, 161) and c}
    shades = {shade(scopemenu.COLOURS['NEON'], u) for u in range(TALL + 1)}; a = {c for _, c in bars()}; see['its shades'] = len(a & shades) > 20, len(a - shades) <= 3
    b = bytearray(e); b[0xA3], b[0xB2] = 0xFF, 0xFF; see['blank bytes'] = colour(start(b)); see['faults after'] = faults(r); return see


def scopespeed(part):
    """SCOPE SPEED (mods/scopemenu.py): its line in the menu by knob and by finger, both ends, how long a sweep then takes, the same bars, nothing else faster, and supply cuts."""
    import release
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.RADIO, '1'
    from radio import Radio
    from probe import steps
    def start(e): r = Radio(eeprom=bytes(e), cold=True); r.run_ms(10500); return r
    byte = lambda speed, low=0: (lambda e: (e.__setitem__(0xC6, (10 + speed) << 4 | low), bytes(e))[1])(bytearray(named(0xA1)))
    peek = lambda r, a: r.main.peek(a, 1)[0]; speed = lambda r: (peek(r, 0x809EDA) >> 4) % 10 if 10 <= peek(r, 0x809EDA) >> 4 <= 12 else 0; faults = lambda r: (r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0]); see = {}
    line = lambda r: (peek(r, 0x809ABA) + 1, (peek(r, 0x4804) ^ peek(r, 0x809ABA) ^ 0xA4) if peek(r, 0x4804) else 0); value = lambda r: bytes(r.sub.peek(0x5BFBC + 204, 32)[::2]).split(b' ')[0].decode()
    def tunings(r, ms, rx, do=''):                       # when a receiver was tuned to another frequency
        out, old = [], r.main.front.tuned
        def tuned(n):
            old(n); f = r.main.rf.freq(n)
            if n == rx and (not out or out[-1][1] != f): out.append((r.main.now / 1e6, f))
        r.main.front.tuned = tuned; steps(r, do) if do else r.run_ms(ms); r.main.front.tuned = old; return out
    step = lambda t: round(sorted(b[0] - a[0] for a, b in zip(t, t[1:]))[len(t) // 2], 1) if len(t) > 9 else None
    def bars(r):
        home = r.main.rf.freq(2); r.main.rf.set([dict(mhz=round(home + d * .025, 4), level=l, sound='tone') for d, l in ((-9, 4), (0, 9), (8, 6))]); r.run_ms(1500); return r.main.peek(0x8070CC, 61).hex()
    if part == 'menu':
        r = start(named(0xA1)); see['first'] = speed(r); steps(r, 'h1 w1200 n3,1 w500 n3,1 w500'); walk = []
        for _ in range(9):
            walk.append((*line(r), value(r)))
            if line(r) == (5, 0): break
            steps(r, 'n3,1 w500')
        see['down'] = [w[:2] for w in walk]; back = []
        for _ in range(4): steps(r, 'n3,-1 w500'); back.append(line(r))
        see['up'] = back; steps(r, 'n3,1 w500 ' * 2); see['at'] = line(r), value(r); steps(r, 'k1 w500'); turns = []
        for d in (-1, 1, 1, 1, -1): steps(r, f'n3,{d} w400'); turns.append((value(r), speed(r)))
        see['turns'] = turns; r.sub.lcd.png and open(os.environ['SHOT'], 'wb').write(r.sub.lcd.png()) if os.environ.get('SHOT') else None
        view = peek(r, 0x809EDA) & 15; see['others stay'] = view, peek(r, 0x809EB7) & 7, peek(r, 0x809EC6) >> 4 & 3; steps(r, 'k9 w600 k9 w900'); r = start(r.cut()); see['after a cut'] = speed(r); see['faults'] = faults(r)
    if part == 'touch':                                  # the three rows of SCOPE WIDTH, SCOPE COLOR and SCOPE SPEED, each by finger
        out = []
        for y in (54, 96, 138):
            r = start(named(0xA1)); steps(r, 'h1 w1200')
            for q in (1, -1):
                for _ in range(10):
                    if line(r) == ((5, 0) if q == 1 else (4, 0)): break
                    steps(r, f'n3,{q} w400')
            steps(r, f't160,{y} w600'); out.append(line(r)); see['faults'] = faults(r); r.close()
        see['rows'] = out
    if part == 'sweep':
        seen = []
        for n in range(3): r = start(byte(n)); steps(r, 'k4 w1500'); seen.append((step(tunings(r, 700, 1)), bars(r))); see['faults'] = faults(r); r.close()
        see['a channel'] = [s for s, _ in seen]; see['the same bars'] = len({b for _, b in seen}) == 1, sum(c != '0' for c in seen[0][1]) >= 3
    if part.startswith(('dial', 'scan')):                         # FASTEST against NORMAL: the dial, and scanning, without and with the scope
        got = []; scan, scope = 'scan' in part, 'scope' in part.split('+')
        for n in (0, 2):
            r = start(byte(n)); r.main.rf.set([]); steps(r, 'k4 w1500') if scope else None
            if scan: steps(r, 'h1 w1200'); r.main.poke(0x809ABA, bytes([50])); steps(r, 'n3,1 w500')      # START SCAN
            t = tunings(r, 0, 2, 'k1 w1500 k9 w1500' if scan else 'n0,1 w200 ' * 6); got.append((len(t), step(t), [round(a[1], 4) for a in t][:6])); see['faults'] = faults(r); r.close()
        see['same'] = got[0] == got[1]; see['tuned'] = got
    if part == 'transmit':                               # a call with the scope open, and the sweep goes on behind it
        r = start(byte(2)); steps(r, 'k4 w1500'); r.panel.key(15); r.run_ms(900); see['on'] = peek(r, 0x8009E0) >> 7 | peek(r, 0x8009F0) >> 7; r.panel.key(15, False); r.run_ms(1500); see['behind'] = step(tunings(r, 700, 1)); see['faults'] = faults(r)
    if part == 'cuts':                                   # the speed and the activity view share a byte: each stays when the other changes; blank and foreign bytes
        r = start(byte(2)); steps(r, 'h9 w600'); see['view on'] = speed(r), peek(r, 0x809EDA) & 1; r = start(r.cut()); see['kept'] = speed(r), peek(r, 0x809EDA) & 1; steps(r, 'h9 w600'); r = start(r.cut(0)); see['dead at once'] = speed(r) in (0, 2); see['faults'] = faults(r)
    if part == 'foreign':
        out = []
        for b in (0, 0xFF, 0xD1): e = bytearray(named(0xA1)); e[0xC6] = b; r = start(e); steps(r, 'k4 w1500'); out.append(step(tunings(r, 500, 1)))
        see['foreign'] = out; see['faults'] = faults(r)
    return see


def sharp(_):
    """The setup menu with and without the sharp letters: the same places, but no longer every point four times; the main screen, which has none of them, unchanged."""
    os.environ['RXC_FAST'] = '1'
    import numpy as np
    from radio import Radio
    from probe import steps
    def see(look):
        os.environ['FTM_LOOK'] = look; r = Radio(eeprom=(ROOT / 'state/test-eeprom.bin').read_bytes(), cold=True); r.run_ms(10500); shot = lambda: np.frombuffer(bytes(r.sub.lcd.fb)[:153600], '<u2').reshape(240, 320)
        a = shot(); steps(r, 'h1 w900 n3,1 w500'); return a, shot(), (r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0])
    (a, old, _), (b, new, faults) = see(''), see(',' * 16 + '1')
    def letters(p):                                      # of the third line, not selected: black ground
        q = p[121:154, 60:290] != 0; y, x = np.nonzero(q); return y.min(), y.max(), x.min(), x.max(), q
    coarse = lambda p: any(np.array_equal(q[i:i + 28:2], q[i + 1:i + 29:2]) for q in [letters(p)[4]] for i in (0, 1, 2, 3))
    return {'main screen': np.array_equal(a, b), 'coarse before, fine now': (coarse(old), coarse(new)), 'same places': max(abs(int(m) - int(n)) for m, n in zip(letters(old)[:4], letters(new)[:4])) <= 3, 'faults': faults}


def cuts(look):
    """The supply is cut without a POWER press: after changes, right after one, in the middle of a save, dead at once, and during the next start."""
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = look, '1'
    from radio import Radio
    from probe import steps
    E = (ROOT / 'state/test-eeprom.bin').read_bytes(); see = {}
    state = lambda r: ([round(r.main.rf.freq(i), 4) for i in (1, 2)], r.sub.p.mem.get(0x88042, 0) | r.sub.p.mem.get(0x88043, 0) << 8, bytes(r.sub.lcd.fb))
    def start(e): r = Radio(eeprom=e, cold=True); r.run_ms(10500); return r
    r = start(E); steps(r, 'n0,6 w300 n4,3 w300 n1,2 w300 k6 w900 k10 w900 h1 w900 n3,1 w400 k1 w900 n3,-1 w600 k9 w900 k9 w900 n0,1 w4000')
    a, e = state(r), r.cut(); r = start(e); see['kept'] = [x == y for x, y in zip(a, state(r))]; see['level'] = a[1]
    steps(r, 'n0,1 w1'); f = r.main.rf.freq(1), r.main.rf.freq(2); r.run_ms(5); r = start(r.cut()); see['just changed'] = max(abs(x - r.main.rf.freq(i)) for i, x in zip((1, 2), f)) < 1e-3
    good = r.cut(); r = start(good); r.panel.turn(0, 1); r.run_ms(300); see['dead at once'] = r.cut(0) == good
    r = start(good); steps(r, 'h1 w900 n3,-5 w400 n3,1 w400 k1 w900'); ee, m, o, was, n = r.main.eeprom, r.main, r.main.eeprom.rise, r.main.eeprom.mem[0x28F], [0]
    def rise(s):
        o(s); n[0] += 1
        if n[0] == 24: m.supply_lost()                   # inside the menu's own write
    ee.rise = rise; r.panel.turn(3, -1); r.run_ms(200); e = bytes(ee.mem); see['mid-save'] = r.off, e[0x28F] != was, [i for i in range(len(e)) if e[i] != good[i] and not 0x80 <= i < 0x100 and i not in (0x28F, 0x2EC)]
    for ms in (300, 900, 2000, 5000): r = Radio(eeprom=good, cold=True); r.run_ms(ms); see[ms] = r.cut() == good
    return see


def freqmenu(_):
    """FREQUENCY COLOR in the radio: the last of the 36, one back, shown on the panel, there again after a supply cut; the first three as Yaesu's; a wrong stored number is white."""
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = ',,,,,,,,,,,1', '1'
    from radio import Radio
    from probe import steps
    E = (ROOT / 'state/test-eeprom.bin').read_bytes(); see = {}
    def shades(v):
        e = bytearray(E); e[0xBC] = v; r = Radio(eeprom=bytes(e), cold=True); r.run_ms(10500); return r, bytes(r.sub.lcd.fb)[80 * 640:126 * 640]
    white = shades(0)[1]; see['wrong number is white'] = shades(200)[1] == white; see['own ones differ'] = len({white, shades(1)[1], shades(2)[1], shades(15)[1], shades(34)[1]})
    r = shades(0)[0]; steps(r, 'h1 w900 n3,1 w500 n3,1 w500 k1 w900 ' + 'n3,1 w120 ' * 37 + 'n3,-1 w300 k1 w1500')
    see['choice'] = r.main.peek(0x809ED0, 1)[0]; a = bytes(r.sub.lcd.fb)[80 * 640:126 * 640]; r = Radio(eeprom=r.cut(), cold=True); r.run_ms(10500)
    see['kept'] = r.main.peek(0x809ED0, 1)[0], bytes(r.sub.lcd.fb)[80 * 640:126 * 640] == a == shades(34)[1]
    return see


def two(_):
    """A colour for each receiver: chosen in the radio for the one on top, goes with its receiver on A/B and through other keys, dimmed below, kept when the supply goes."""
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = ',,,,,,,,,,,1', '1'
    from radio import Radio
    from probe import steps
    import freqmenu
    E = (ROOT / 'state/test-eeprom.bin').read_bytes(); N = [n for n, _ in freqmenu.choices()]; see = {}
    def start(e): r = Radio(eeprom=bytes(e), cold=True); r.run_ms(10500); return r
    sent = lambda r: (r.sub.peek(0xE168, 1)[0], r.sub.peek(0xE16B, 1)[0]); rows = lambda r, a, b: bytes(r.sub.lcd.fb)[a * 640:b * 640]
    r = start(E); plain = rows(r, 83, 125), rows(r, 176, 218); menu, back = 'h1 w900 n3,1 w500 n3,1 w500 k1 w900 ', ' k1 w900 k9 w900 k9 w900'
    steps(r, menu + 'n3,1 w120 ' * 5 + back); see['A chosen, B as it was'] = sent(r), rows(r, 176, 218) == plain[1], rows(r, 83, 125) != plain[0]
    steps(r, 'k10 w900 h1 w900 k1 w900 ' + 'n3,1 w120 ' * 7); r.run_ms(5); see['B chosen'] = sent(r); e = r.cut(); see['stored'] = [N.index(n) for n in freqmenu.stored(e)]
    r = start(e); see['after a cut'] = sent(r); steps(r, 'k10 w900'); see['swapped'] = sent(r); low = rows(r, 176, 218)
    see['dimmed colour'] = len({low, plain[1], start(freqmenu.stored(E, ('WHITE', 'WHITE'))).sub.lcd.fb.tobytes()[176 * 640:218 * 640]}) == 2
    out = []
    for q in ('h6', 'n0,1 w100 k0', 'k11', 'k11', 'k15', 'k12', 'k12', 'k5', 'k4', 'k4', 'k13', 'k13', 'k10', 'k6', 'k5', 'k15', 'k10'): steps(r, q + ' w900'); out.append(sent(r) == ((5, 7) if r.main.peek(0x809EFD, 1)[0] & 64 else (7, 5)))
    see['stay with their receivers'] = all(out); b = bytearray(E); b[0xBC], b[0xD6] = 9, 0x37; see['wrong byte: as A'] = sent(start(b)); see['faults'] = r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0]
    return see


def named(own, name='SUTRO TOWER 2M'):
    """The test settings with channel 003 = 144.075 MHz and a name; own = the byte for large names (bit 0) and the busy lock (bit 1)."""
    e = bytearray((ROOT / 'state/test-eeprom.bin').read_bytes()); e[0xB2] = own
    for at, v in {0x82: 129, 0x84: 7, 0xBD: 1, 0xC3: 2, 0xE3: 56, 0xE9: 128, 0xF3: 56, 0x2EC: 1, 0x820: 129, 0x822: 129, 0x824: 7, 0x4CB4: 0, 0x4CB5: 0}.items(): e[at] = v
    e[0x10020:0x10030] = name.ljust(16).encode(); return bytes(e)


def bignames(_):
    """MEMORY LIST MODE in the radio: OFF + BIG NAME; the named channel changes, the VFO and the nameless ones do not; all there again after a supply cut; a wrong stored byte is off."""
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = ',,,,,,,,,,,1,1', '1'
    from radio import Radio
    from probe import steps
    band = lambda r: bytes(r.sub.lcd.fb)[50 * 640:126 * 640]; own = lambda r: r.main.peek(0x809EC6, 1)[0]; see = {}
    def start(e): r = Radio(eeprom=e, cold=True); r.run_ms(10500); return r
    def three(o, name='SUTRO TOWER 2M'):
        r = start(named(o, name)); out = []
        for q in ('k10 w900', 'k12 w900', 'k12 w1100', 'k12 w1100'): steps(r, q); out.append(band(r))
        return r, out
    off = three(0)[1]; on = three(0xA1)[1]; see['VFO, name, VFO on its frequency, name again'] = [a == b for a, b in zip(off, on)], on[1] == on[3], on[1] != on[2]
    see['wrong byte'] = three(0xFF)[1] == off; see['no name'] = three(0xA1, '')[1] == three(0, '')[1]
    r = three(0)[0]; steps(r, 'h1 w900 ' + 'n3,1 w300 ' * 20 + 'n3,-1 w600 k1 w900 n3,1 w600 n3,1 w600 k1 w1500'); see['chosen'] = own(r), band(r) == on[1]
    r = start(r.cut()); see['after a cut'] = own(r), band(r) == on[1]
    def caller(o):
        r = start(named(o)); steps(r, 'k10 w900 k12 w900 k6 w900'); out = [band(r)]
        r.main.rf.set([dict(mhz=144.075, level=7, sound='voice', call='K9ZZZ')]); r.run_ms(2500); out.append(band(r)); r.main.rf.set([]); r.run_ms(12000); return out + [band(r)]
    off, on = caller(0), caller(0xA1); see["a caller's callsign, then the name again"] = on[1] == off[1] != off[0], on[0] == on[2] != off[0]
    return see


def busylock(_):
    """SQL EXPANSION in the radio: OFF + BUSY LOCK.  Off: transmits on a busy channel.  On: refused, also while the key stays down and the channel clears; at once again: transmits; after a cut: still on."""
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = ',,,,,,,,,,,,,1', '1'
    from radio import Radio
    from probe import steps
    busy = lambda f=144.0: [dict(mhz=f, level=7, sound='voice')]; see = {}
    r = Radio(eeprom=(ROOT / 'state/test-eeprom.bin').read_bytes(), cold=True); r.run_ms(10500); r.main.rf.set(busy()); r.run_ms(500)
    tx = lambda: r.main.peek(0x809E57, 1)[0] >> 1 & 1
    def key(ms=700, gap=2500): r.panel.key(15); r.run_ms(ms); v = tx(); r.panel.key(15, False); r.run_ms(gap); return v
    see['off'] = key(); steps(r, 'h1 w900 ' + 'n3,1 w300 ' * 46 + 'k1 w900 n3,1 w600 n3,1 w600 k1 w1500')
    r.panel.key(15); r.run_ms(3000); a = tx(); r.main.rf.set([]); r.run_ms(1500); see['held'] = a, tx(); r.panel.key(15, False); r.run_ms(2500)
    see['clear'] = key(); r.main.rf.set(busy(430.0)); r.run_ms(500); see['other band'] = key(); r.main.rf.set(busy()); r.run_ms(500)
    see['twice at once'] = key(200, 300), key(); see['twice slowly'] = key(200, 2300), key()
    r = Radio(eeprom=r.cut(), cold=True); r.run_ms(10500); r.main.rf.set(busy()); r.run_ms(500); see['after a cut'] = r.main.peek(0x809EC6, 1)[0], key()
    return see


def calls(_):
    """All 44 glyphs received with a call, and the one sent with ours; then a field that is no glyph, and none."""
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = ',,GHOST,1,1', '1'
    import numpy as np
    from radio import Radio
    r = Radio(eeprom=(ROOT / 'state/test-eeprom.bin').read_bytes()); r.run_ms(10500); m, p = r.main, r.panel
    p.key(6); r.run_ms(120); p.key(6, False); r.run_ms(900)
    sent = [d for t, d in m.dsp.got if d[0] == 8][-1]; see = {'sent': (sent[7:12], sum(sent[:31]) & 255 == sent[31])}
    f = round(m.rf.freq(2), 3); pic = lambda: np.frombuffer(bytes(r.sub.lcd.fb), '<u2').reshape(240, 320)[82:126, 24:]
    def heard(spare):
        m.rf.set([]); r.run_ms(1500); m.rf.set([dict(mhz=f, level=7, sound='voice', call='K9ZZZ', spare=spare)]); r.run_ms(2500); return pic().copy()
    see['wrong'] = []
    for g, n in enumerate(c4fm.NAMES, 1):
        a, want = heard(c4fm.field(g).decode()), np.frombuffer(c4fm.picture(n).tobytes(), '<u2').reshape(c4fm.ROWS, -1)
        h, w = want.shape
        if not any((a[y:y + h, x:x + w] == want).all() for y in range(a.shape[0] - h + 1) for x in range(60)): see['wrong'].append(n)
    plain = heard(''); see['others'] = [(heard(s) == plain).all() for s in ('GLAAA', 'HELLO', 'GLFHA')]
    see['undef'] = m.cpu.undef()[0], r.sub.cpu.undef()[0]
    return see


PLAINMENU = 'knob', 'touch', 'same', 'same without', 'back', 'time', 'time without', 'pages', 'pages without'


def plainmenu(part):
    """The setup menu in plain words (WORDS): our four settings on lines of their own, by knob and by touch, there again after a supply cut; Yaesu's settings beside them untouched; the words
    follow the line and the choice; the screens outside the menu as without it.  Each part on its own: 'knob', 'touch', 'same', 'back', 'time';
    'pages': the settings behind an item, three rows and an explanation; the message is as it was sent, the picture depends on it alone, and what is chosen is stored as without the words."""
    import release
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.NEW_SCREEN if part.endswith('without') else release.PLAIN, '1'
    from radio import Radio
    from probe import steps
    def start(e, cold=True): r = Radio(eeprom=e, cold=cold); r.run_ms(10500); return r
    E, see = named(0xA0), {}; peek = lambda r, a: r.main.peek(a, 1)[0]; screen = lambda r: bytes(r.sub.lcd.fb)
    def go(r, item):                                     # to an item of Yaesu's from the one before it, past a line of ours in between
        r.main.poke(0x809ABA, bytes([item - 2])); steps(r, 'n3,1 w500')
        if menu(r)[1]: steps(r, 'n3,1 w500')
    menu = lambda r: (peek(r, 0x809ABA) + 1, peek(r, 0x4804) == peek(r, 0x809ABA) ^ 0xA5, peek(r, 0x809AB9))      # item, on the line of ours behind it, 2 choosing or 3 changing
    faults = lambda r: (r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0])
    if part == 'knob':
        r = start(E); steps(r, 'h1 w900'); own = []; value = lambda: r.sub.peek(0x5BFBC + 203, 1 + 2 * r.sub.peek(0x5BFBC + 203, 1)[0]).hex()
        for item, turns in ((3, 1), (4, 2), (21, 1), (47, 1)):
            go(r, item); a = menu(r); t = value(); steps(r, 'n3,1 w400'); b = menu(r); steps(r, 'k1 w500 ' + 'n3,1 w300 ' * turns); own.append(peek(r, 0x809EEA if item == 3 else 0x809EC6)); c = menu(r)
            steps(r, 'k9 w600'); steps(r, 'n3,1 w400'); d = menu(r); steps(r, 'n3,-1 w400'); e = menu(r); steps(r, 'n3,-1 w400'); f = menu(r); see[item] = a, b, c, value() == t, d, e, f
        see['own'] = own; steps(r, 'k9 w900'); e = r.cut(); see['faults'] = faults(r); r = start(e); see['after a cut'] = peek(r, 0x809EC6); steps(r, 'h1 w900'); see['line after a cut'] = menu(r)[1]
    if part == 'touch':
        r = start(E); steps(r, 'h1 w900'); go(r, 21); out = []
        for y in (96, 54, 54, 138, 96):                  # always from item 21 in the first row: DIAL OPENS LIST, BIG CHANNEL NAME, PMG WATCH LIST; the last opens a page
            for q in (1, -1):                            # from below, so that it is in the first row
                for _ in range(12):
                    now = menu(r)[:2]
                    if now[0] >= 24 if q == 1 else now == (21, False): break
                    steps(r, f'n3,{q} w400')
            steps(r, f't160,{y} w600'); out.append(menu(r)[:2]); steps(r, 'k9 w700')
            if menu(r)[2] != 2: steps(r, 'k9 w900 h1 w900')
        r.close(); r = start(E); steps(r, 'h1 w900'); see['lines'] = out; go(r, 21); a = screen(r); steps(r, 't160,180 w600'); see['explanation is no key'] = screen(r) == a; 
        r.close(); r = start(E); steps(r, 'h1 w900 ' + 'n3,1 w30 ' * 120 + 'w500')      # walked: a number written into the memory leaves the body's own four lines behind
        while menu(r)[0] < 129: steps(r, 'n3,1 w300')
        steps(r, 'n3,-1 w500'); top = lambda: r.sub.peek(0x7DFF0, 1)[0]; was = top(), peek(r, 0x809ABA) + 1      # a finger that bounces and slides on the line above the last rows' FACTORY RESET
        for x, y, ms in ((160, 139, 100), (0, 0, 60), (160, 150, 150)): r.panel.touch(x, y) if x else r.panel.release(); r.run_ms(ms)
        r.panel.release(); r.run_ms(1200); see['bounce'] = was, (top(), peek(r, 0x809ABA) + 1); see['faults'] = faults(r)
    if part.startswith('same'):
        r = start(E); out = [screen(r)]
        for q in ('k10 w900', 'k12 w1100', 'k12 w1100', 'k6 w900', 'k6 w900', 'k10 w900'): steps(r, q); out.append(screen(r))
        r.panel.key(15); r.run_ms(1200); out.append(screen(r)); r.panel.key(15, False); r.run_ms(2500); out.append(screen(r)); return [hashlib.md5(x).hexdigest() for x in out]
    if part == 'back':                                   # nothing stays behind: what the body has sent, and which line is the first, decide on the picture, however it was reached
        r = start(E); steps(r, 'h1 w900'); seen, bad, again = {}, [], 0
        for first in (2, 9, 19, 44, 84):
            go(r, first)
            for q in (1, 1, 1, 1, -1, -1, -1, -1, 1, 1, 1, -1, -1, 1) * 2:      # twice: the first line depends on the direction too
                steps(r, f'n3,{q} w300'); sent = r.sub.peek(0x5BFBC + 199, 180).hex() + r.sub.peek(0x7DFF0, 1).hex(); again += sent in seen
                if seen.setdefault(sent, screen(r)) != screen(r): bad.append(menu(r))
        go(r, 10); steps(r, 'k1 w400'); a = screen(r); steps(r, 'n3,1 w300 n3,-1 w300'); see = {'again': again, 'bad': bad, 'choice': screen(r) == a, 'faults': faults(r)}
    if part.startswith('pages'):
        r = start(E); steps(r, 'h1 w900'); low = lambda: hashlib.md5(screen(r)[320 * 2 * 199:320 * 2 * 239]).hexdigest(); whole = lambda n: r.sub.peek(0x5BFBC + 232, 4 * n) == r.sub.peek(0xE0D1 + 280, 4 * n); see = {'rows': [], 'sent': [], 'choices': []}; seen = {}
        go(r, 24); steps(r, 'k1 w700')                   # BANDS IN USE: four rows
        for q in (0, 1, 1, 1, -1, -1, -1):
            if q: steps(r, f'n3,{q} w400')
            see['rows'].append((r.sub.peek(0x5BFBC + 195, 1)[0], low())); see['sent'].append(whole(22) and seen.setdefault(see['rows'][-1][0], screen(r)) == screen(r))
        steps(r, 'n3,1 w300 n3,1 w300 n3,1 w300 k1 w400 n3,1 w400 k9 w400 k9 w700'); go(r, 18); steps(r, 'k1 w700 k1 w400')           # OTHER left out; SPEAKER SOUND, whose second row is empty at first
        for q in range(4): see['choices'].append(low()); steps(r, 'n3,1 w400')
        steps(r, 'k9 w400 n3,1 w400 n3,1 w400 n3,1 w400'); see['last row'] = r.sub.peek(0x5BFBC + 195, 1)[0], whole(22), low(); steps(r, 'k9 w500 k9 w900'); e = r.cut(); see['faults'] = faults(r); see['stored'] = hashlib.md5(e).hexdigest(), e != E
    if part.startswith('time'):                          # from one line to the next until the last point is drawn, ms
        r = start(E); steps(r, 'h1 w900'); out = []
        for item in (2, 10, 24, 53):
            go(r, item); a = screen(r); r.panel.turn(3, 1); last = 0
            for t in range(1, 50):
                r.run_ms(8); b = screen(r)
                if a != b: last, a = 8 * t, b
            out.append(last)
        return out
    return see


def glyphmenu(part):
    """The menu GLYPH.  'walk': every detent moves one line, GLYPH where LANGUAGE was.  'menu': all 45 choices in both directions, kept through a supply cut together with large names, busy lock and
    picture.  A name: start-up screen, top strip and the field sent with a call."""
    import looks, glyphmenu as g
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = ',,UFO,1,1' + ',' * 7 + '1,1,1,,1,1,1', '1'
    from radio import Radio
    from probe import steps
    E = bytearray((ROOT / 'state/test-eeprom.bin').read_bytes()); see = {}; strip = lambda r: bytes(r.sub.lcd.fb)[:22 * 640]; own = lambda r: tuple(r.main.peek(a, 1)[0] for a in (0x809EB7, 0x809EC6))
    def start(e, ms=10500): r = Radio(eeprom=bytes(e), cold=True); r.run_ms(ms); return r
    if part in ('walk', 'menu'):
        E[0xA3], E[0xB2] = 0xA3, 0xA3; r = start(E); see['first'] = r.sub.peek(0xE169, 1)[0] >> 1; at = lambda: (r.main.peek(0x809ABA, 1)[0], r.main.peek(0x809AE0, 4)[r.main.peek(0x809ACD, 1)[0]])
        steps(r, 'h1 w900 ' + 'n3,1 w60 ' * 126 + 'w600'); see['walk'] = [at()]
        if part == 'walk':
            for d in (1, 1, 1, -1, -1, -1, -1, -1, 1): steps(r, f'n3,{d} w500'); see['walk'].append(at())
            return see
        steps(r, 'k1 w900'); seen = []
        for d in (1, -1):
            for _ in range(45): steps(r, f'n3,{d} w70'); seen.append(r.sub.peek(0xE169, 1)[0] >> 1)
        see['round'] = seen; steps(r, 'n3,-1 w300 n3,-1 w300 k1 w900 k9 w900 k9 w1500'); see['chosen'] = own(r); a = strip(r); e = r.cut(); faults = r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0]
        r = start(e); see['kept'] = own(r) == see['chosen'], strip(r) == a, r.sub.peek(0xE169, 1)[0], r.sub.peek(0xE16A, 1)[0]; see['faults'] = faults, (r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0])
        return see
    n = g.CHOICES.index(part); c = n + 1; E[0xA3], E[0xB2] = 0x80 | ((c & 7) ^ 2) << 4 | (c & 8), 0xA0 | (c >> 2 & 12); r = start(E, 3000); see['logo'] = hashlib.md5(bytes(r.sub.lcd.fb)[8 * 640:122 * 640]).hexdigest()
    r.run_ms(7500); see['strip'] = hashlib.md5(strip(r)).hexdigest(); steps(r, 'k6 w900'); sent = [d for t, d in r.main.dsp.got if d[0] == 8][-1]
    see['sent'] = sent[7:12], sum(sent[:31]) & 255 == sent[31]; see['faults'] = r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0]; return see


def glyphs_chosen(part):
    """MY GLYPH in the radio's own look.  'pictures': every one of the 44 stands beside the explanation while the knob turns, up and down, none for OFF or on another item.  'upper', 'lower': what is
    sent with the first transmission after a choice, without a new start, once and not again; OFF; chosen twice; PTT with the menu still open; after a supply cut."""
    import release, glyphmenu as g, outline, numpy as np
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.RADIO, '1'
    from radio import Radio
    from probe import steps
    r = Radio(eeprom=named(0xA1), cold=True); r.run_ms(10500); m, see = r.main, {}; faults = lambda r: (r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0])
    title = lambda: m.peek(0x809ABA, 1)[0] == g.ITEM - 1 and m.peek(0x4804, 1)[0] == g.ITEM - 1 ^ 0xA5      # the line behind TRANSMIT POWER
    def menu():
        steps(r, 'h1 w900')                              # it opens where it was left
        for _ in range(30):
            if title(): return
            steps(r, f'n3,{1 if m.peek(0x809ABA, 1)[0] < g.ITEM else -1} w200')
        raise AssertionError('MY GLYPH not reached')
    if part == 'pictures':
        beside = lambda: np.frombuffer(bytes(r.sub.lcd.fb), '<u2').reshape(240, 320)[160:203, 230:].copy(); shapes, see['wrong'] = outline.glyphs(), []
        def want(i):
            a = np.zeros((43, 90), int)
            if i: n, s = shapes[g.CHOICES[i]]; w = 2 * n; x = 48 - n; a[3:41, x:x + w] = outline.fill(s, 2 * 2048, 2 * 2048, w, 38)
            return ((31 * a + 32 >> 6) << 11 | (63 * a + 32 >> 6) << 5 | (31 * a + 32 >> 6)).astype('<u2')
        def look(i, why):
            if not (beside() == want(i)).all(): see['wrong'].append((why, g.CHOICES[i]))
        menu(); i = g.CHOICES.index('UFO'); look(i, 'first'); steps(r, 'k1 w700')
        for d in (1, -1):
            for _ in range(46): steps(r, f'n3,{d} w250'); i = (i + d) % len(g.CHOICES); look(i, d)
        steps(r, 'k9 w600 n3,-1 w600'); see['another item'] = not title(), len(np.unique(beside()[:, 50:])) == 1; steps(r, 'n3,1 w600'); look(i, 'back')
    else:
        steps(r, 'k6 w900' if part == 'upper' else 'k10 w900 k6 w900'); seen = [len(m.dsp.got)]
        def sent():
            r.panel.key(15); r.run_ms(1200); r.panel.key(15, False); r.run_ms(1500); d = [d for _, d in m.dsp.got[seen[0]:]]; seen[0] = len(m.dsp.got); ops = [x[0] for x in d if x[0] in (8, 0x19)]
            return ops, [(x[7:12], sum(x[:31]) & 255 == x[31]) for x in d if x[0] == 8]
        i = g.CHOICES.index('UFO'); field = lambda i: (c4fm.field(i), True); see['unchanged'] = sent() == ([0x19], [])
        def choose(d, end='k1 w600 k9 w900 k9 w1500'):
            nonlocal i
            menu(); steps(r, 'k1 w600 ' + f'n3,{1 if d > 0 else -1} w200 ' * abs(d) + end); i = (i + d) % len(g.CHOICES)
        choose(3); see['chosen'] = sent() == ([8, 0x19], [field(i)]); see['again'] = sent() == ([0x19], [])
        choose(2); choose(-3); see['twice'] = sent() == ([8, 0x19], [field(i)])
        choose(-i); see['OFF'] = sent() == ([8, 0x19], [(b' ' * 5, True)]), sent() == ([0x19], [])
        choose(9, ''); a = sent(); steps(r, 'k9 w900 k9 w900 k9 w1500'); see['menu open'] = (a[1] or sent()[1]) == [field(i)]
        choose(4); a, e = faults(r), r.cut(); r = Radio(eeprom=e, cold=True); r.run_ms(10500); m = r.main; see['after a cut'] = a, [x[7:12] for _, x in m.dsp.got if x[0] == 8] == [c4fm.field(i)]; seen[0] = len(m.dsp.got); see['and then'] = sent() == ([0x19], [])
    see['faults'] = faults(r); r.close(); return see


def name_size():
    """MEMORY LIST MODE (menu 21) decides on the new main screen too: without BIG NAME the frequency stays large; chosen in the radio, the name is; the same after a supply cut."""
    from radio import Radio
    from probe import steps
    def start(e): r = Radio(eeprom=e, cold=True); r.run_ms(10500); return r
    band = lambda: bytes(r.sub.lcd.fb)[50 * 640:98 * 640]; r = start(named(0xA0)); see = {}
    steps(r, 'k10 w900'); vfo = band(); steps(r, 'k12 w1100'); see['frequency large'] = band() == vfo
    steps(r, 'h1 w900 ' + 'n3,1 w100 ' * 19 + 'k1 w900 n3,1 w600 n3,1 w600 k1 w1500'); big = band(); see['chosen'] = r.main.peek(0x809EC6, 1)[0], big != vfo
    r = start(r.cut()); see['after a cut'] = band() == big; see['faults'] = r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0]; r.close(); return see


def mainscreen(part):
    """The new main screen.  After every change the screen must be what a full repaint gives, so nothing stays behind and nothing is left out; it comes back as it was after transmitting, A/B and a call."""
    import release, freqmenu
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.NEW_SCREEN, '1'
    if part == 'cuts': return cuts(release.NEW_SCREEN)
    if part == 'menu 21': return name_size()
    from radio import Radio
    from probe import steps
    r = Radio(eeprom=freqmenu.stored(named(0xA1), ('SUNSET', 'NEON')), cold=True); r.run_ms(10500); see = {'wrong': []}; pic = lambda: bytes(r.sub.lcd.fb)
    def same(name):
        a = pic(); r.sub.poke(0xDFEF, b'\1'); r.run_ms(150); b = pic(); bad = [i // 640 for i in range(0, len(a), 2) if a[i:i + 2] != b[i:i + 2]]
        if bad: see['wrong'].append((name, min(bad), max(bad)))
        return b
    def air(**k): r.main.rf.set([dict(mhz=round(r.main.rf.freq(2), 4), level=7, sound='voice', **k)] if k is not None else [])
    def ptt(): r.panel.key(15); r.run_ms(900); b = same('transmitting'); r.panel.key(15, False); r.run_ms(2500); return b
    steps(r, 'k10 w900')
    if part == 'keys':
        first = same('start'); on = ptt(); see['red'] = sum(on[i:i + 2] == b'\x43\xf9' for i in range(52 * 640, 94 * 640, 2)) > 1000; see['after transmitting'] = same('received') == first
        steps(r, 'k10 w900'); low = same('A/B'); steps(r, 'k10 w900'); see['A/B twice'] = same('A/B again') == first != low
        for q in ('n0,1 w300', 'n0,1 w300', 'n0,-2 w300', 'n1,3 w100', 'w2500', 'n2,3 w100', 'w2500', 'n3,3 w100', 'w2500', 'k12 w1100', 'k10 w900', 'k10 w900', 'k12 w1100', 'k5 w900', 'k5 w900', 'k1 w900 k9 w900', 'k4 w1500', 'n0,1 w500', 'k4 w900'): steps(r, q); q.startswith('k4 w1500') or same(q)
        steps(r, 'k12 w1100 k10 w900'); same('name below'); steps(r, 'k10 w900'); same('name above'); ptt()
    else:
        steps(r, 'k6 w900'); first = same('digital'); f = round(r.main.rf.freq(2), 3)
        for call, g in {'calls': (('K9ZZZ', 'GHOST'), ('W1ABC/MM', 'DEADAIR')), 'more calls': (('KD9ABC-10', 'UFO'), ('K9ZZZ', None))}[part]:
            r.main.rf.set([dict(mhz=f, level=7, sound='voice', call=call, spare=c4fm.field(c4fm.NAMES.index(g) + 1).decode() if g else '')]); r.run_ms(2500); same(call); r.main.rf.set([]); r.run_ms(11000); see['after ' + call + ' ' + str(g)] = same('after ' + call) == first
        r.main.rf.set([dict(mhz=f, level=9, sound='voice')]); r.run_ms(1500); steps(r, 'k10 w900'); same('busy below'); r.main.rf.set([]); r.run_ms(1500); same('quiet below')
    see['faults'] = r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0]; r.close(); return see


def leveler(part):
    """LEVEL (mods/level.py).  'on', 'off': one voice at five loudnesses, how loud each is heard in the end.  'hold': when it must not learn, or must leave the volume alone.  'modes': AM, C4FM, and
    B's colour in the same byte.  'list', 'groups': the menu item in both views, switched, kept through a supply cut.  'with', 'without': the hidden DG-ID page behind the list."""
    import release, numpy as np
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.RADIO if part == 'line' else ',AMBER,UFO,1,1,LED,NAVY,1,1,1,OCEAN,1,1,1,KEYS,1,1,1' + (',,1' if part != 'without' else ''), '1'
    from radio import Radio
    from probe import steps
    E = bytearray((ROOT / 'state/test-eeprom.bin').read_bytes()); see = {}
    if part in ('on', 'hold', 'modes'): E[0xD6] = 0x40
    if part == 'groups': E[0xFB] |= 0x40
    r = Radio(eeprom=bytes(E), cold=True); r.run_ms(10500); m, s = r.main, r.sub; faults = lambda: (r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0])
    volume = lambda: tuple(m.front.volume['B2'].regs[i] for i in (1, 2)); same = lambda: m.front.volume['A6'].regs == m.front.volume['B2'].regs
    mhz = lambda rx: round(m.rf.freq(rx), 3); air = lambda *a: m.rf.set([dict(mhz=mhz(rx), level=9, sound='voice', db=db, **k) for rx, db, k in a]); learned = lambda: m.peek(0x48C0 + 18, 4)      # both receivers' gain
    if part in ('on', 'off'):
        v = np.array(s.line.sounds['voice'], float); see['heard'] = []
        for db in (0, -14, 6, -6, 0):
            air((2, db, {})); r.run_ms(900); power = []
            for _ in range(72):
                r.run_ms(50); x = v[np.arange(s.line.n - 800, s.line.n) % len(v)].std()
                if x > 20: power.append(10 ** ((20 * math.log10(x) + db + volume()[0] - 84) / 10))
            see['heard'].append(10 * math.log10(np.mean(power)))
        see['input'] = m.peek(0x809E8B, 1)[0] >> 3 & 1; see['both chips'] = same()
    if part == 'hold':
        air((2, 6, {})); r.run_ms(2500); see['loud'] = volume(); air(); r.run_ms(600); see['silence'] = volume()
        air((1, -12, {})); r.run_ms(2500); see['weak, other receiver'] = volume(); air((1, -12, {}), (2, 6, {})); r.run_ms(200); a = learned(); r.run_ms(1500); see['both open'] = learned() == a, volume()[0] < 84 < volume()[1]
        air((2, 6, {})); r.run_ms(700); r.panel.key(15); r.run_ms(700); a = learned(); r.run_ms(600); see['transmitting'] = learned() == a, volume(), m.peek(0x809E8B, 1)[0] >> 3 & 1
        r.panel.key(15, False); r.run_ms(900); see['after it'] = volume()[0] < 84
    if part == 'modes':
        air((2, -6, {})); r.run_ms(900); steps(r, 'n4,-20 w500'); see['knob at 0'] = m.peek(0x808756, 1)[0], volume()[0]; steps(r, 'n4,3 w500'); see['and up'] = m.peek(0x808756, 1)[0] > 0, volume()[0] - m.peek(0x808756, 1)[0] == int.from_bytes(m.peek(0x48C0 + 23, 1), signed=True) != 0; steps(r, 'n4,3 w400')
        steps(r, 'k6 w900'); air((2, -20, {'call': 'W1AW'})); r.run_ms(3500); see['C4FM, 20 dB weaker'] = volume()[0] - m.peek(0x808756, 1)[0]
        steps(r, 'k6 w700 k6 w700 k5 w700 k5 w700 k5 w700'); air((2, 8, {})); r.run_ms(2000); see['AM'] = m.peek(0x8009E0, 1)[0] >> 4 & 1, volume() == tuple(m.peek(0x808756, 2))
        steps(r, 'k5 w900 h1 w900 n3,1 w300 n3,1 w500 k1 w700 n3,1 w300 n3,1 w500 k1 w700 k9 w900 k9 w900'); see['colours'] = m.peek(0x809ED0, 1)[0], m.peek(0x809EEA, 1)[0]
    if part in ('list', 'groups'):
        at = lambda: (m.peek(0x809ABA, 1)[0], list(m.peek(0x809AE0, 4)))
        if part == 'groups': m.poke(0x80006C, m.peek(0xFFE80433, 18)); steps(r, 'h1 w900 ' + 'n3,1 w90 ' * 18 + 'n3,-1 w300 n3,-1 w500 k1 w900 ' + 'n3,1 w300 ' * 7)      # his routine for the starts, 0xFFEB60F0, runs when the view is chosen
        else: steps(r, 'h1 w900 ' + 'n3,1 w20 ' * 128 + 'w600')
        see['walk'] = [at()]
        for d in (1, 1, -1, -1, -1, 1, 1, 1): steps(r, f'n3,{d} w400'); see['walk'].append(at())
        text = lambda: 'VOICE LEVELER'.encode('utf-16-be') in m.peek(0x8070C6, 0x100); on = lambda: m.peek(0x809EEA, 1)[0]; see['switch'] = [(on(), text())]
        steps(r, 'k1 w700')
        for d in (1, 1, -1): steps(r, f'n3,{d} w500'); see['switch'].append((on(), text()))
        steps(r, 'k1 w700 k9 w900 k9 w900'); a = faults(); e = r.cut(); r = Radio(eeprom=e, cold=True); r.run_ms(10500); m = r.main; see['kept'] = e[0xD6], on(), a
    if part == 'line':                                   # in the radio's own look: a line of its own behind RECEIVE MODE, 16
        see['walks'] = []
        for mode in ('', 'k6 w900 '):                    # FM; digital
            line = lambda: (m.peek(0x809ABA, 1)[0] + 1, m.peek(0x4804, 1)[0] == m.peek(0x809ABA, 1)[0] ^ 0xA5); on = lambda: m.peek(0x809EEA, 1)[0] & 64; value = lambda: bytes(s.peek(0x5BFBC + 204, 32)[::2]).split(b' ')[0].decode()
            steps(r, mode + 'h1 w900')
            for _ in range(40):                          # by the knob: a number written into the memory leaves the value of the line before
                if line() == (16, False): break
                steps(r, f'n3,{1 if line()[0] < 16 else -1} w250')
            steps(r, 'w300'); a = line(), value(); fm = m.peek(0x8009E0, 16); steps(r, 'n3,1 w400'); w = [a[0], (line(), value(), on())]; steps(r, 'k1 w500')
            for d in (1, 1, -1): steps(r, f'n3,{d} w400'); w.append((value(), on()))
            steps(r, 'k9 w500 n3,-1 w400'); w.append((line(), value() == a[1], m.peek(0x8009E0, 16) == fm)); steps(r, 'n3,1 w400 n3,1 w400'); w.append(line()); steps(r, 'n3,-1 w400 k1 w500 n3,1 w400 k9 w500 k9 w900'); see['walks'].append((w, on()))      # it ends OFF, for the next mode
        e = r.cut(); r = Radio(eeprom=e, cold=True); r.run_ms(9500); m = r.main; see['kept'] = e[0xD6] & 64, m.peek(0x809EEA, 1)[0] & 64
    if part in ('with', 'without'):
        steps(r, 'h1 w900 ' + 'n3,1 w60 ' * 5 + 'w500'); m.poke(0x809ABA, bytes([129] * 3)); see['pages'] = []
        for q in ('k1 w900', 'n3,1 w500', 'k1 w700', 'n3,1 w500', 'k1 w700'): steps(r, q); see['pages'].append(hashlib.md5(bytes(s.lcd.fb)).hexdigest())
    see['faults'] = faults(); r.close(); return see


LEVEL_PARTS = 'list', 'groups', 'line', 'modes', 'on', 'off', 'hold', 'with', 'without'      # the longest first
GLYPH_PARTS = 'walk', 'menu', 'OFF', 'UFO', 'EYE', 'FROGWIZ'
STEPS = [('key', 1, 120), ('key', 9, 120), ('turn', 0, 4), ('key', 14, 120), ('turn', 0, 2), ('key', 4, 120), ('key', 4, 120)]
SIGN = [('key', 1, 120), ('touch', 112, 128), ('touch', 144, 84), ('key', 1, 1300)]
JOBS = {'two': (2, 1, False, STEPS), 'one': (1, 1, False, STEPS), 'plain': (1, 0, False, STEPS), 'first': (1, 1, True, SIGN)}


ACTIVITY_PARTS = 'keys', 'menu', 'cuts', 'names', 'gaps', 'lower', 'elsewhere', 'long'


def activity(part):
    """The activity view (mods/activity.py): the ways to it and back, what it lists, and that a supply cut keeps the choice."""
    import release
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.RADIO, '1'
    from radio import Radio
    from probe import steps
    def start(e): r = Radio(eeprom=e, cold=True); r.run_ms(10500); return r
    r = start((ROOT / 'state/test-eeprom.bin').read_bytes()); m, see = r.main, {}; peek = lambda a: r.main.peek(a, 1)[0]
    now = lambda: (peek(0x809F0F) >> 3 & 1, r.sub.peek(0xE16A, 1)[0] >> 7)    # the scope screen is open; the view is in its place
    def rows():                                          # as the panel has them: (who, being heard, bars)
        code = r.sub.peek(0xFFC0190B, 256); kinds = ' ', 'FM', 'AM', 'C4FM'; r.run_ms(400); out = []
        for i in range(4):
            q = r.sub.peek(0x7B901 + 61 * i, 61); k = q[1] & 15
            if k: out.append((bytes(code[c] for c in q[3:13]).decode().strip() if k == 4 else kinds[k], q[1] >> 4, [q[13 + (j >> 1)] >> 4 * (j & 1) & 15 for j in range(q[2])]))
        return out
    air = lambda ms, level=7, call=None: (m.rf.set([dict(mhz=round(m.rf.freq(2), 4), sound='voice', level=level, **({'call': call} if call else {}))] if level else []), r.run_ms(ms))
    who = lambda: [x[:2] for x in rows()]
    if part == 'keys':
        first = bytes(r.sub.lcd.fb); see['ways'] = []
        for q in ('h9', 'h9', 'k4', 'h9', 'h9', 'h4', 'k4', 'h9', 'k4', 'k4', 'k4', 'h9', 'k11', 'k9', 'h9'):
            steps(r, q + ' w600'); see['ways'].append(now())
            if len(see['ways']) == 2: see['as before'] = bytes(r.sub.lcd.fb) == first
        steps(r, 'h9 w600'); r.panel.key(15); r.run_ms(700); steps(r, 'h9 w300'); see['not while transmitting'] = now()[0]; r.panel.key(15, False); r.run_ms(1500); see['but then'] = now()
        steps(r, 'k9 w900'); r.run_ms(500); steps(r, 'h9 w600') if now()[1] else None; steps(r, 'h6 w700 h9 w700'); see['not while a mode is chosen'] = now()       # as the scope key
    if part == 'menu':
        value = lambda: bytes(r.sub.peek(0x5BFBC + 204, 32)[::2]).split(b' ')[0].decode(); line = lambda: (peek(0x809ABA) + 1, peek(0x4804) != 0)
        steps(r, 'h1 w1200' + ' n3,1 w500' * 10); see['line'] = line(), value(); steps(r, 'k1 w500 n3,1 w600'); see['on'] = value(), peek(0x809F0F) >> 3 & 1; steps(r, 'k9 w500 n3,1 w500'); see['next'] = line(); steps(r, 'n3,-1 w500 n3,-1 w500'); see['before'] = line(), value()
        steps(r, 'k9 w900'); see['left'] = now(); steps(r, 'h1 w1200 n3,1 w500'); see['again'] = line(), value(); steps(r, 'k1 w500 n3,1 w600'); see['off'] = value(); steps(r, 'k9 w500 k9 w900'); see['left again'] = now()
    if part == 'cuts':
        steps(r, 'h9 w600'); r = start(r.cut()); see['kept'] = now(); steps(r, 'h9 w600'); see['back'] = now(); steps(r, 'h1 w1200' + ' n3,1 w400' * 10 + ' k1 w400 n3,1 w400'); see['in the menu'] = peek(0x809F0F) >> 3 & 1; r = start(r.cut()); r.run_ms(800); see['then'] = now()
    if part == 'names':                                  # the sign of the call before stays in Yaesu's memory: it must not go to the FM signal behind it
        steps(r, 'k6 w900 h9 w600'); see['empty'] = rows(); air(2500, 5, 'K7ABC'); see['heard'] = who(); air(1800, 0); air(2500, 9); air(1800, 0); air(2500, 3, 'K7ABC'); air(2500, 7, 'W1TST'); air(1800, 0); x = rows(); see['list'] = [a[:2] for a in x]; see['strength'] = [a[2][0] for a in x]
    if part == 'gaps':
        steps(r, 'h9 w600'); air(1500); air(500, 0); air(1500); see['a dropout'] = who(); air(1800, 0); see['over'] = who(); air(150); air(1500, 0); see['a click'] = who(); r.panel.key(15); r.run_ms(1500); r.panel.key(15, False); r.run_ms(1500); see['my own'] = who(); air(1500); see['the next'] = who()
    if part == 'lower':                                  # the other band, and A/B: each its own list
        steps(r, 'k6 w900 h9 w600'); air(1500, 7, 'K9ZZZ'); air(1500, 0); steps(r, 'k10 w1200'); see['B'] = who(); steps(r, 'k6 w900'); air(2500, 6, 'KD9ABC-10'); air(1500, 0); see['B heard'] = who(); steps(r, 'k10 w1200'); see['A'] = who()
    if part == 'elsewhere':                              # it goes on in a menu; and by frequency
        steps(r, 'h9 w600 h1 w1000'); air(2500); air(1500, 0); steps(r, 'k9 w900'); see['in the menu'] = who(); steps(r, 'n0,1 w900'); see['next channel'] = who(); steps(r, 'n0,-1 w900'); see['back'] = who()
    if part == 'long':                                   # a row that is nearly full: 49 bars of 4 and 8 in turn
        steps(r, 'h9 w600'); air(1200); at = 0x491C + 68 * m.peek(0x4905, 1)[0]; assert m.peek(at, 4) == b'\x01' + m.peek(0x8009E1, 3)
        m.poke(at + 5, bytes([49])); m.poke(at + 17, bytes([4, 8] * 24 + [4])); r.run_ms(3500); x = rows()[0]; see['drawn together'] = x[2][:24], len(x[2]) in (25, 26), m.peek(at + 6, 1)[0]; p = bytes(r.sub.lcd.fb); see['on the screen'] = p[640 * 167 + 2 * 112:][:2] != b'\0\0'
    see['faults'] = r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0]; return see


class Radio510D(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ProcessPoolExecutor(max(5, min(10, (os.cpu_count() or 5) - 6))) as ex:
            air, heard = ex.submit(on_air, 0), ex.submit(calls, 0)
            # all handed over at once, so that no worker waits; collected below
            played, looked, barred, cut = ex.map(play, JOBS.values()), ex.map(colours, ['', 'EMBER,AMBER']), ex.map(bars, ['', ',,,,,LED,NAVY']), ex.map(cuts, ['', 'EMBER,AMBER,UFO,1,1,LED,NAVY,1,1,1,OCEAN,1,1,1,KEYS,1,1,1'])
            single = [ex.submit(f, 0) for f in (freqmenu, bignames, busylock, two, sharp)]; tint = [ex.submit(scopecolour, x) for x in (True, False)]; plain, lit = ex.map(plainmenu, PLAINMENU), ex.map(bright, ['', ',,,,,,,,1,1,PLASMA'])
            cls.r = dict(zip(JOBS, played)); cls.air, cls.calls = air.result(), heard.result(); cls.looks, cls.bars, cls.cuts = list(looked), list(barred), list(cut)
            cls.freqmenu, cls.bignames, cls.busylock, cls.two, cls.sharp = [j.result() for j in single]; cls.scopecolour = [j.result() for j in tint]; cls.plainmenu = dict(zip(PLAINMENU, plain)); cls.bright = list(lit)

    def test_meter_and_strip_looks(self):
        import numpy as np, looks, meter, strip
        rom = (ROOT / 'firmware/sub.bin').read_bytes()
        for m in meter.LOOKS:
            for t in strip.LOOKS: looks.apply(rom, looks.runs(f'CYAN-VIOLET,AMBER,UFO,1,1,{m},{t}'))    # nothing overlaps
        pic = lambda b: np.frombuffer(b, '<u2').reshape(240, 320); a, b = (list(map(pic, x)) for x in self.bars)
        self.assertGreater((a[0][:22] == 0x3186).mean(), .9); self.assertFalse((b[0][:22] == 0x3186).any(), 'no grey left in the strip')
        self.assertTrue((a[0][137:146, 24:160] != b[0][137:146, 24:160]).any(), 'the bars')
        x, y = a[0].copy(), b[0].copy()
        for f in (x, y): f[:22] = 0; f[137:146, 20:180] = 0
        self.assertTrue((x == y).all(), 'the rest is as it was')
        for m, n in zip(a[1:], b[1:]):                   # other screens: only the strip, where there is one
            if (m[:21, 100:200] == 0x3186).all(): m, n = m[22:], n[22:]
            self.assertTrue((m == n).all())

    def test_dimmer_voltage_scope(self):
        import looks, dimmer, scope
        (a, a1, a2, a3, *a4), (b, b1, b2, b3, *b4) = self.bright
        self.assertEqual({n for n, _ in a}, {3, 5, 6}); self.assertEqual({n for n, _ in b}, {n for n, _ in dimmer.STEPS}); self.assertNotIn(0, [n for n, _ in b], 'never off')
        want = [(n, 64 * l) for n, l in dimmer.STEPS][::-1]; self.assertEqual(b, want + want[-1:] * 2 + want[::-1][1:] + want[:1] * 2)
        self.assertEqual({n: v for n, v in b if n in (3, 5, 6)}, dict(a), "Yaesu's three are where they were")
        self.assertEqual(a1, a2, 'no voltage in the strip'); self.assertNotEqual(b1, a1); self.assertNotEqual(b1, b2, 'it follows the supply'); self.assertEqual((a4, b4), ([0, (0, 0)],) * 2)
        self.assertNotEqual(a3, b3)
        for o in scope.LOOKS: looks.apply((ROOT / 'firmware/sub.bin').read_bytes(), looks.runs(f'CYAN-VIOLET,AMBER,UFO,1,1,GLOW,NAVY,1,1,1,{o},1'))
        looks.apply((ROOT / 'firmware/main.bin').read_bytes(), looks.main_runs(',,UFO,,1,,,1,1,1,'), 0xFFE80000)

    def test_supply_cut(self):
        for see, level in zip(self.cuts, (1920, 320)):
            self.assertEqual(see, {'kept': [True] * 3, 'level': level, 'just changed': True, 'dead at once': True, 'mid-save': (True, True, []), 300: True, 900: True, 2000: True, 5000: True})

    def test_frequency_colour_menu(self):
        self.assertEqual(self.freqmenu, {'wrong number is white': True, 'own ones differ': 5, 'choice': 34, 'kept': (34, True)})

    def test_colour_for_each_receiver(self):
        self.assertEqual(self.two, {'A chosen, B as it was': ((5, 0), True, True), 'B chosen': (7, 5), 'stored': [5, 7], 'after a cut': (7, 5), 'swapped': (5, 7), 'dimmed colour': True, 'stay with their receivers': True, 'wrong byte: as A': (9, 9), 'faults': (0, 0, 0)})

    def test_glyph_menu(self):
        with ProcessPoolExecutor(6) as ex: w, m, off, *some = ex.map(glyphmenu, GLYPH_PARTS)
        self.assertEqual(m['first'], c4fm.NAMES.index('UFO') + 1, "until one is chosen: the build's own")
        self.assertEqual(w['walk'], [(p, p) for p in (126, 127, 128, 128, 127, 126, 125, 124, 123, 124)], 'the bright line is the chosen item'); self.assertEqual(m['walk'], [(126, 126)])
        u = m['first']; self.assertEqual(m['round'], [(u + i) % 45 for i in range(1, 46)] + [(u - i) % 45 for i in range(1, 46)])
        self.assertEqual(m['kept'], (True, True, 44 << 1 | 1, 5), 'glyph, large names and scope colour (ORANGE) side by side'); self.assertEqual(m['faults'], ((0, 0, 0),) * 2)
        self.assertEqual(off['sent'], (b' ' * 5, True)); self.assertEqual([s['sent'] for s in some], [(c4fm.field(c4fm.NAMES.index(n) + 1), True) for n in GLYPH_PARTS[3:]])
        for k in ('logo', 'strip'): self.assertEqual(len({s[k] for s in (off, *some)}), 4, k)
        for s in (off, *some): self.assertEqual(s['faults'], (0, 0, 0))

    def test_large_memory_names(self):
        self.assertEqual(self.bignames, {'VFO, name, VFO on its frequency, name again': ([True, False, True, False], True, True), 'wrong byte': True, 'no name': True, 'chosen': (0xA1, True), 'after a cut': (0xA1, True), "a caller's callsign, then the name again": (True, True)})

    def test_busy_lock(self):
        self.assertEqual(self.busylock, {'off': 1, 'held': (0, 0), 'clear': 1, 'other band': 1, 'twice at once': (0, 1), 'twice slowly': (0, 0), 'after a cut': (0xA2, 0)})

    def test_everything_together(self):
        """All that can be switched, at once: no change spoils another."""
        import looks; every = 'EMBER,AMBER,UFO,1,1,LED,NAVY,1,1,1,OCEAN,1,1,1,%s,1,1,1'
        for tag, f, rs, base in ((t, *x) for t in ('KEYS', 'COLOR') for x in (('sub', looks.runs(every % t), looks.BASE), ('main', looks.main_runs(every % t), 0xFFE80000))):
            rom = (ROOT / f'firmware/{f}.bin').read_bytes(); looks.apply(rom, rs, base)      # refuses a place that is not as the change expects it

    def test_scope_colours(self):
        import scopemenu
        for lines, s in zip((True, False), self.scopecolour):
            self.assertEqual(s, {'first': 'OCEAN', 'walk': True, 'sent': True, 'width stays': True, 'chosen': 'NEON', 'after a cut': ('NEON', True), 'its shades': (True, True), 'blank bytes': 'OCEAN', 'faults': (0, 0, 0), 'faults after': (0, 0, 0)}, lines)
        e = bytes(256)
        for own in ('', 'OCEAN'): self.assertEqual([scopemenu.stored(scopemenu.stored(e, n, own), scope=own) for n in scopemenu.NAMES], scopemenu.NAMES)

    def test_boxes(self):
        """The FTX-1's keys: only pictures and the VFO tags' own palette change; every header still points into the pictures' own room."""
        import looks, tags; from pictures import BASE, find
        rom = (ROOT / 'firmware/sub.bin').read_bytes(); pics = {p.addr: p for p in find(rom)}; ours = {0xFFF00000 + a for q in tags.TAGS + [m[0] for m in tags.MODES] for a in q if a}
        self.assertEqual({p.addr for p in pics.values() if p.format == 17} - ours, set(), 'nobody else uses the palette')
        data = [range(p.data, p.data + p.w * p.h * (1 if p.format else 2)) for a, p in pics.items() if a in ours]
        for look in tags.LOOKS:
            rs = tags.runs(rom, look); self.assertEqual(len({p.addr for p in find(looks.apply(rom, rs, BASE)) if p.format == 17}), len(ours))
            taken = sorted((a, a + len(n)) for a, _, n in rs); self.assertTrue(all(x[1] <= y[0] for x, y in zip(taken, taken[1:])), 'no two overlap')
            for a, _, n in rs: self.assertTrue(a in ours or len(n) == 512 or any(a in d and a + len(n) <= d.stop for d in data), hex(a))

    def test_menu_names(self):
        import looks, names
        rom = (ROOT / 'firmware/main.bin').read_bytes(); rs = looks.main_runs(',,UFO,,1,,,1'); new = looks.apply(rom, rs, 0xFFE80000)
        self.assertEqual(looks.main_runs(',,,,,LED,NAVY,'), [], "Yaesu's names unless asked")
        text = lambda b, a, n: b[a - 0xFFE80000:][:2 * n].decode('utf-16-be').rstrip()
        for table, n, want in ((names.LONG, 16, names.MENU), (names.SHORT, 10, names.LIST)):
            for i in range(129):
                a = table + names.STEP * i; self.assertEqual(text(new, a, n), want.get(text(rom, a, n), text(rom, a, n)))
                self.assertEqual(rom[a - 0xFFE80000 + 2 * n:][:names.STEP - 2 * n], new[a - 0xFFE80000 + 2 * n:][:names.STEP - 2 * n], 'the Japanese half')

    def test_operating_screen_and_controls(self):
        out, _ = self.r['two']
        self.assertEqual(out[0][0], 'f1', 'boots to the VFO screen')
        self.assertEqual(out[1][0], 'f3', 'FUNC opens the function list')
        self.assertEqual(out[2][0], 'f1', 'DISP goes back')
        self.assertNotEqual(out[3][1], out[2][1], 'DIAL tunes')

    def test_first_boot_stores_the_callsign(self):
        out, end = self.r['first']
        self.assertEqual((out[0][0], out[1][0]), ('f0', 'f3'))
        self.assertEqual(end[4][:2], b'NE')

    def test_two_processes_give_the_same_run_as_one(self):
        self.assertEqual(self.r['two'], self.r['one'])

    def test_core_shortcuts_change_nothing(self):
        self.assertEqual(self.r['plain'], self.r['one'])

    def test_no_undefined_instructions(self):
        for name, (_, end) in self.r.items():
            self.assertEqual(end[2:4], (0, 0), name)

    def test_receive_fm(self):
        a = self.air
        self.assertEqual(a['quiet'], (False, [[0, '', 0], [0, '', 0]]))
        self.assertEqual((a['fm'][0], a['fm'][1][0][1:], a['fm'][1][1][0]), (True, ['voice', 144.05], 0))
        self.assertTrue(a['louder'])

    def test_transmit(self):
        a = self.air
        self.assertEqual(a['tx'], (True, 0, 144.05)); self.assertEqual(a['tx end'], (False, True))
        self.assertEqual(a['digital tx'], (True, True)); self.assertEqual(a['digital tx end'], (False, False, True))

    def test_voice_chip_and_digital_calls(self):
        a = self.air
        self.assertTrue(a['chip'][1], 'the callsign goes to the chip')
        self.assertEqual(a['digital'], (True, 'voice', 'W1AW')); self.assertTrue(a['callsign shown'])
        self.assertEqual((a['lower'][:2], a['lower'][2][1]), ((1, 'W1AW'), 'voice'))

    def test_wires_x_search_ends_its_transmission(self):
        self.assertEqual(self.air['wires'], [True, False])

    def test_colours(self):
        """New digits and accent: the selected frequency changes, the other band's does not, the patch fits Yaesu's bytes, the radio runs as before."""
        rom = (ROOT / 'firmware/sub.bin').read_bytes()
        for d in [*looks.SOLID, *looks.GRADIENT]: looks.apply(rom, looks.runs(d + ','))
        for a in looks.ACCENT: looks.apply(rom, looks.runs(',' + a))
        plain, new = self.looks
        self.assertEqual(plain[1], new[1]); self.assertNotEqual(plain[0], new[0]); self.assertEqual(plain[2], new[2])

    def test_glyphs_on_calls(self):
        """The code of the FTX-1 project's make_main_c4fm_glyph.py: ours is sent with its sum right, every other is shown, anything else leaves the '>'."""
        c = self.calls
        self.assertEqual(c4fm.field(1), b'GLABK'); self.assertEqual(c['sent'], (c4fm.field(c4fm.NAMES.index('GHOST') + 1), True))
        self.assertEqual(c['wrong'], []); self.assertEqual(c['others'], [True] * 3); self.assertEqual(c['undef'], (0, 0))

    def test_icons(self):
        rom = (ROOT / 'firmware/sub.bin').read_bytes(); spans = sorted((a, a + len(n)) for a, _, n in looks.runs('EMBER,AMBER,UFO,1,1'))
        self.assertTrue(all(a[1] <= b[0] for a, b in zip(spans, spans[1:])), 'patches do not overlap')
        for g in c4fm.NAMES: looks.apply(rom, looks.runs(f',,{g},1,1'))

    def test_seal(self):
        """Yaesu's two files: seal right, repacked the same byte for byte.  A modified one opens again to exactly the patched image; one wrong byte is refused."""
        sys.path.insert(0, str(ROOT / 'firmware')); import seal, sfl510d
        for f, name, base, runs in (('MAIN_EXP', 'main', 0xFFE80000, looks.main_runs(',,UFO,1,1')), ('SUB', 'sub', looks.BASE, looks.runs('EMBER,AMBER,UFO,1,1'))):
            raw = (ROOT / f'firmware/FTM-510D_{f}_V0110.SFL').read_bytes(); self.assertEqual(seal.pack(raw, seal.unpack(raw)), raw)
            mod, _ = seal.patch(raw, runs); lo, _, image = sfl510d.to_bin(seal.unpack(mod)); rom = (ROOT / f'firmware/{name}.bin').read_bytes()
            self.assertEqual(lo, base); self.assertTrue(bytes(image[:-4]) == looks.apply(rom, runs, base)[:-4]); self.assertEqual(*seal.inner(seal.unpack(mod).split(b'\r\n')))   # the last four: the check value inside
            with self.assertRaises(ValueError): seal.unpack(mod[:5000] + bytes([mod[5000] ^ 1]) + mod[5001:])

    def test_update_files(self):
        """The files for a real radio: both check values right, the second one also after a change; the typo adds no records; the panel's names every byte, so that it is right over
        an earlier build of ours whatever the updater empties; the four balancing bytes keep Yaesu's own check value whatever stays in the gap."""
        import release, seal, tempfile
        def rows(f):
            t = seal.unpack(Path(f).read_bytes()).split(b'\r\n'); t[0] = t[0][t[0].index(b'S3'):]; return [(int(l[4:12], 16), bytes.fromhex(l[12:-2].decode())) for l in t if l[:2] == b'S3']
        with tempfile.TemporaryDirectory() as d:
            made = release.write(Path(d)); self.assertEqual({k: v[1] > 0 for k, v in made.items()}, {('1-typo', 'main'): False, ('3-full', 'main'): False, ('3-full', 'sub'): True})
            for name, part in made:
                f = Path(d) / release.folder(name) / release.FILES[part]; t = seal.unpack(f.read_bytes()).split(b'\r\n'); self.assertEqual(*seal.inner(t)); self.assertNotEqual(seal.inner(t)[0].hex(), {'main': 'd63366b3', 'sub': '3c43942d'}[part])
                q = rows(f); self.assertTrue(all(a + len(x) == b for (a, x), (b, _) in zip(q, q[1:])) and (part == 'main' or max(len(x) for _, x in q) <= 16))
            new = rows(Path(d) / release.FILES['sub'])
        self.assertEqual(release.GAP, (0xFFF83A26, 0xFFFD7F78))
        base, size = new[0][0], sum(len(x) for _, x in new); image = b''.join(x for _, x in new); crc = lambda b: zlib.crc32(b[:-4], 0xFFFFFFFF).to_bytes(4, 'little'); now = bytearray(b'\xff' * size)
        for a, x in rows(ROOT / 'firmware' / release.FILES['sub']) + [(release.GAP[0], zlib.decompress((ROOT / 'mods/gap.bin').read_bytes()))]: now[a - base:a - base + len(x)] = x      # Yaesu's, and in the gap what the first build left
        self.assertEqual(crc(now), now[-4:]); a, b = (x - base for x in release.GAP); self.assertTrue(image[a:b] == now[a:b])      # the gap: nothing new over what is there
        for block in (8192, 32768, 65536):                       # flash: emptied by blocks, then only cleared bits
            left = bytearray(now)
            for b in {(a + k) // block for a, x in new for k in (0, len(x) - 1)}: i, j = max(b * block - base, 0), min((b + 1) * block - base, size); left[i:j] = b'\xff' * (j - i)
            self.assertTrue(bytes(x & y for x, y in zip(left, image)) == image)
        self.assertTrue(looks.apply((ROOT / 'firmware/sub.bin').read_bytes(), looks.runs(release.RADIO))[a:b] == b'\xff' * (b - a))      # and nothing of the build needs it
        stock = (ROOT / 'firmware/sub.bin').read_bytes(); g = slice(*(x - looks.BASE for x in release.GAP)); self.assertEqual(crc(stock[:g.start] + image[g] + stock[g.stop:]).hex(), '3c43942d')

    def test_glyph_files(self):
        """The files with the GLYPH menu: nothing new in the gap, everything of the glyphs in pictures that Yaesu never shows, and the outlines truer to the drawings than 16 samples a unit are."""
        import numpy as np, release, room, shapes, outline, glyphs
        from PIL import Image
        rom = (ROOT / 'firmware/sub.bin').read_bytes(); g = slice(*(x - looks.BASE for x in release.GAP)); gap = zlib.decompress((ROOT / 'mods/gap.bin').read_bytes())
        self.assertTrue(looks.apply(rom, release.kept(rom, looks.runs(release.WITH_GLYPHS)))[g] == gap)
        for at, d in shapes.place()[0]: room.check(rom, at, len(d))
        for look in (',,UFO,1,1', ',,UFO,1' + ',' * 14 + '1', ',,UFO,1,1' + ',' * 13 + '1'): looks.apply(rom, looks.runs(look))      # calls alone, the menu alone, both without sharp letters
        fine, G = outline.drawings(), outline.glyphs(); self.assertEqual(list(G), glyphs.NAMES)
        for n in ('UFO', 'EYE', 'AXOLOTL', 'FROGWIZ'):
            w, s = G[n]; k = outline.fill(s, 12288, 12288, 6 * w, 114) / 64; self.assertLess(np.abs(k - np.asarray(fine[n]().resize((6 * w, 114), Image.BOX), float) / 255).max(), .3, n)

    def test_plain_menu(self):
        import release, plainwords, helptext, menuwords
        k, t, a, b, back, time, before, pages, other = (self.plainmenu[n] for n in PLAINMENU); no = (0, 0, 0)
        for item in (3, 4, 21, 47): self.assertEqual(k[item], ((item, False, 2), (item, True, 2), (item, True, 3), True, (item + (item != 4), False, 2), (item, True, 2), (item, False, 2)))      # behind 4 comes a second line of ours, SCOPE SPEED: ScopeSpeed510D
        self.assertEqual((k['own'], k['after a cut'], k['line after a cut'], k['faults']), ([0x81, 0xA0, 0xA1, 0xA3], 0xA3, False, no))
        self.assertEqual(t, {'lines': [(21, True), (21, False), (21, False), (22, False), (21, True)], 'explanation is no key': True, 'bounce': ((140, 128), (140, 129)), 'faults': no}); self.assertEqual(a, b)
        self.assertEqual((back['bad'], back['choice'], back['faults'], back['again'] > 25), ([], True, no, True)); self.assertLess(max(time), max(before) + 60)
        sub, main = ((ROOT / f'firmware/{n}.bin').read_bytes() for n in ('sub', 'main')); release.kept(sub, looks.runs(release.PLAIN)); looks.apply(main, looks.main_runs(release.PLAIN), release.MAIN)
        with self.assertRaises(ValueError): looks.main_runs(',' * 20 + '1')
        words = menuwords.table(); self.assertEqual(len(words), 128 + 17)
        self.assertEqual(([c for c, _ in pages['rows']], pages['sent'], pages['last row'][:2], pages['faults']), ([0, 1, 2, 3, 2, 1, 0], [True] * 7, (3, True), no)); self.assertEqual(len({l for _, l in pages['rows']}), 4)
        self.assertEqual((len(set(pages['choices'])), pages['stored']), (4, other['stored'])); self.assertTrue(pages['stored'][1])

    def test_sharp_text(self):
        self.assertEqual(self.sharp, {'main screen': True, 'coarse before, fine now': (True, False), 'same places': True, 'faults': (0, 0, 0)})

    def test_power_off_keeps_frequencies(self):
        self.assertTrue(self.air['off']); self.assertEqual(*self.air['kept'])

class Activity510D(unittest.TestCase):
    """The activity view alone: sh r.sh test_radio.py Activity510D"""
    @classmethod
    def setUpClass(cls):
        with ProcessPoolExecutor(8) as ex: cls.see = dict(zip(ACTIVITY_PARTS, ex.map(activity, ACTIVITY_PARTS)))

    def test_ways(self):
        k = self.see['keys']; self.assertEqual(k['ways'], [(1, 1), (0, 0), (1, 0), (1, 1), (1, 0), (1, 0), (0, 0), (1, 1), (0, 0), (1, 0), (0, 0), (1, 1), (0, 1), (0, 0), (1, 1)]); self.assertEqual((k['as before'], k['not while transmitting'], k['not while a mode is chosen']), (True, 1, (0, 0)))

    def test_menu(self): self.assertEqual({k: v for k, v in self.see['menu'].items() if k != 'faults'}, {'line': ((5, True), 'OFF'), 'on': ('ON', 0), 'next': (6, False), 'before': ((5, False), 'COMPASS'), 'left': (1, 1), 'again': ((5, True), 'ON'), 'off': 'OFF', 'left again': (0, 0)})

    def test_supply_cuts(self): self.assertEqual({k: v for k, v in self.see['cuts'].items() if k != 'faults'}, {'kept': (1, 1), 'back': (0, 0), 'in the menu': 0, 'then': (1, 1)})

    def test_names(self):
        n = self.see['names']; self.assertEqual((n['empty'], n['heard'], n['list']), ([], [('K7ABC', 1)], [('W1TST', 0), ('K7ABC', 0), ('FM', 0), ('K7ABC', 0)])); a = n['strength']; self.assertTrue(a[2] > a[0] > a[3] > a[1], a)

    def test_gaps(self):
        g = self.see['gaps']; self.assertEqual([g[k] for k in ('a dropout', 'over', 'a click', 'my own', 'the next')], [[('FM', 1)], [('FM', 0)], [('FM', 0)], [('FM', 0)], [('FM', 1), ('FM', 0)]])

    def test_by_frequency(self):
        l, e = self.see['lower'], self.see['elsewhere']; self.assertEqual((l['B'], l['B heard'], l['A']), ([], [('KD9ABC-10', 0)], [('K9ZZZ', 0)])); self.assertEqual((e['in the menu'], e['next channel'], e['back']), ([('FM', 0)], [], [('FM', 0)]))

    def test_long_row(self): self.assertEqual((self.see['long']['drawn together'], self.see['long']['on the screen']), (([6] * 24, True, 1), True))

    def test_no_faults(self): self.assertEqual({k: x['faults'] for k, x in self.see.items()}, dict.fromkeys(ACTIVITY_PARTS, (0, 0, 0)))

    def test_builds(self):
        import release, activity as view
        rom = (ROOT / 'firmware/sub.bin').read_bytes(); main = (ROOT / 'firmware/main.bin').read_bytes()
        without = release.RADIO[:-4]; release.kept(rom, looks.runs(release.RADIO)); looks.apply(main, looks.main_runs(release.RADIO), view.MAIN)
        self.assertEqual((looks.runs(without + ','), looks.main_runs(without + ',')), (looks.runs(without), looks.main_runs(without)))
        with self.assertRaises(ValueError): looks.runs(',' * 23 + '1')


SPEED_PARTS = 'menu', 'touch', 'sweep', 'dial', 'dial+scope', 'scan', 'scan+scope', 'transmit', 'cuts', 'foreign'


class ScopeSpeed510D(unittest.TestCase):
    """SCOPE SPEED alone: sh r.sh test_radio.py ScopeSpeed510D"""
    @classmethod
    def setUpClass(cls):
        with ProcessPoolExecutor(5) as ex: cls.see = dict(zip(SPEED_PARTS, ex.map(scopespeed, SPEED_PARTS)))

    def test_menu(self):
        m = self.see['menu']; self.assertEqual((m['first'], m['down'], m['up']), (0, [(3, 0), (3, 1), (4, 0), (4, 1), (4, 2), (4, 3), (5, 0)], [(4, 3), (4, 2), (4, 1), (4, 0)]))
        self.assertEqual((m['at'], m['turns']), (((4, 2), 'NORMAL'), [('NORMAL', 0), ('FAST', 1), ('FASTEST', 2), ('FASTEST', 2), ('FAST', 1)])); self.assertEqual((m['others stay'], m['after a cut']), ((0, 0, 2), 1))

    def test_touch(self): self.assertEqual(self.see['touch']['rows'], [(4, 0), (4, 1), (4, 2)])

    def test_sweep(self): self.assertEqual((self.see['sweep']['a channel'], self.see['sweep']['the same bars']), ([5.0, 3.0, 2.0], (True, True)))

    def test_nothing_else_is_faster(self):               # with the scope open Yaesu's own program does not scan either
        self.assertEqual({k: self.see[k]['same'] for k in ('dial', 'dial+scope', 'scan', 'scan+scope')}, dict.fromkeys(('dial', 'dial+scope', 'scan', 'scan+scope'), True))
        self.assertGreater(self.see['scan']['tuned'][0][0], 20); self.assertEqual(self.see['dial']['tuned'][0][0], 6); t = self.see['transmit']; self.assertEqual((t['on'], t['behind']), (1, 2.0))

    def test_supply_cuts(self):
        c = self.see['cuts']; self.assertEqual((c['view on'], c['kept'], c['dead at once']), ((2, 1), (2, 1), True)); self.assertEqual(self.see['foreign']['foreign'], [5.0] * 3)

    def test_no_faults(self): self.assertEqual({k: x['faults'] for k, x in self.see.items()}, dict.fromkeys(SPEED_PARTS, (0, 0, 0)))


class Leveler510D(unittest.TestCase):
    """LEVEL alone, about 1 min: sh r.sh test_radio.py Leveler510D"""
    @classmethod
    def setUpClass(cls):
        with ProcessPoolExecutor(6) as ex: cls.see = dict(zip(LEVEL_PARTS, ex.map(leveler, LEVEL_PARTS)))

    def test_equally_loud(self):
        on, off = (self.see[k] for k in ('on', 'off')); spread = lambda x: max(x['heard']) - min(x['heard'])
        self.assertGreater(spread(off), 18); self.assertLess(spread(on), 3); self.assertEqual((on['input'], off['input'], on['both chips']), (1, 0, True))

    def test_stands_still(self):
        h = self.see['hold']; self.assertLess(h['loud'][0], 80); self.assertEqual(h['loud'][1], 84); self.assertEqual(h['silence'], (84, 84)); self.assertGreater(h['weak, other receiver'][1], 90); self.assertEqual(h['weak, other receiver'][0], 84)
        self.assertEqual((h['both open'], h['transmitting'], h['after it']), ((True, True), (True, (84, 84), 0), True))

    def test_modes_and_colour(self):
        m = self.see['modes']; self.assertTrue(13 <= m['C4FM, 20 dB weaker'] <= 18, m); self.assertEqual((m['AM'], m['knob at 0'], m['and up']), ((1, True), (0, 0), (True, True))); a, b = m['colours']; self.assertEqual((b & 0xC0, b & 63 != a), (0xC0, True), m)

    def test_menu(self):
        for part in ('list', 'groups'):
            x = self.see[part]; top = [126, 127, 128, 130]; self.assertEqual(x['walk'], [(128, [125, 126, 127, 128])] + [(p, top) for p in (130, 130, 128, 127, 126, 127, 128, 130)], part)
            self.assertEqual((x['switch'], x['kept']), ([(0, True), (64, True), (0, True), (64, True)], (64, 64, (0, 0, 0))), part)
        self.assertEqual(self.see['with']['pages'], self.see['without']['pages'], 'DG-ID SETUP is as it was')

    def test_line_in_receive(self):
        x = self.see['line']; walk = ([(16, False), ((16, True), 'OFF', 0), ('ON', 64), ('OFF', 0), ('ON', 64), ((16, False), True, True), (17, False)], 0); self.assertEqual((x['walks'], x['kept']), ([walk, walk], (0, 0)))

    def test_no_faults(self): self.assertEqual({k: x['faults'] for k, x in self.see.items()}, dict.fromkeys(LEVEL_PARTS, (0, 0, 0)))

    def test_tables(self):
        import looks, level
        rom = (ROOT / 'firmware/main.bin').read_bytes(); look = ',,,,,,,,,,,,,,,1,,1'; a, b = (looks.apply(rom, looks.main_runs(l), level.MAIN) for l in (look, look + ',,1')); at = level.MENU
        for k, (old, n, rows, _) in level.TABLES.items():
            o = [a[old - level.MAIN + n * i:][:n] for i in range(rows)]; new = [b[at - level.MAIN + n * i:][:n] for i in range(131)]; at = at + 131 * n + 3 & ~3
            if k == 'place': self.assertEqual([x[0] + (x[0] >= level.SORTED) for x in o], [x[0] for x in new[:130]])
            else: del new[level.SORTED if k in ('order', 'line by group') else 130]; self.assertEqual(o, new[:rows], k)
        with self.assertRaises(ValueError): looks.runs(',' * 19 + '1')
        import release, room
        stock = (ROOT / 'firmware/sub.bin').read_bytes(); room.check(stock, level.PANEL, level.PANEL_END - level.PANEL); release.kept(stock, looks.runs(release.LEVELER))      # it refuses new bytes in the flash gap


LIST_PARTS = 'groups 9', 'groups 12', 'groups 0', 'groups 3', 'groups 6', 'groups 15', 'digits A', 'digits B', 'bars'


def menulist(part):
    """The setup menu's list, all of it (release.RADIO).  'groups N': by the second knob to the Nth group, on by single lines through four groups and back: the lines number on without a gap, the
    chosen one is there, and no row stays empty that has a line (until 2026-12-27 a group of two, arrived at from below, had lost its first: Yaesu leaves the group before in the lines he
    does not show).  'digits', 'bars': every colour has its sample beside the explanation, and only the lines with a colour have one."""
    import release, menuwords, numpy as np
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.RADIO, '1'
    from radio import Radio
    from probe import steps
    r = Radio(eeprom=named(0xA0), cold=True); r.run_ms(10500); steps(r, 'h1 w900'); place = lambda: r.main.peek(0x809ABA, 1)[0]; bad, seen, shown = [], [], {}
    screen = lambda: np.frombuffer(bytes(r.sub.lcd.fb), '<u2').reshape(-1, 320)[:240]; faults = lambda: (r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0])
    if part.startswith('groups'):
        behind, first = {n: len(k) for n, k in menuwords.OWN.items()}, int(part.split()[1])
        def look():
            m = r.sub.peek(0x5BFBC + 199, 190); lines = []
            for k in range(4):
                tens, units, flags = m[37 + 36 * k:40 + 36 * k]; n = (0 if tens == 100 else 10 * tens) + units
                if flags & 64 or units > 9: continue
                lines += [n + sum(v for i, v in behind.items() if i < n) + j for j in range(1 + behind.get(n, 0))]
            ours = r.main.peek(0x4804, 1)[0] ^ place() ^ 0xA4; ours = ours if 0 < ours < 8 else 0; rows = [len(np.unique(screen()[44 + 42 * j:70 + 42 * j, 8:48])) > 2 for j in range(3)]; top = r.sub.peek(0x7DFF0, 1)[0]; mine = place() + (place() < 126); seen.append(mine)      # LANGUAGE's place, 126, has no number
            for j in range(min(3, len(lines))):          # how each number looks: test_numbers
                x = screen()[44 + 42 * j:70 + 42 * j, 8:48].astype(int) >> 5 & 63
                if top + j != mine + ours + sum(v for i, v in behind.items() if i < mine): shown.setdefault(top + j, set()).add(hashlib.md5((2 * x > x.max()).tobytes()).hexdigest())
            if lines != list(range(lines[0], lines[0] + len(lines))) or top not in lines or sum(rows) != min(3, len(lines)) or mine + ours + sum(v for i, v in behind.items() if i < mine) not in range(top, top + 3): bad.append((mine, top, lines, rows))
        steps(r, 'n2,1 w300 ' * first)
        begin = place(); titles = [r.sub.peek(0x5BFBC + 199, 1)[0]]; n = 0
        while len(titles) < 5 and n < 60:
            was = seen[-1] if seen else 0; steps(r, 'n3,1 w260'); look(); n += 1; t = r.sub.peek(0x5BFBC + 199, 1)[0]
            if t != titles[-1]: titles.append(t)
            if place() == 128: break
        for _ in range(n): steps(r, 'n3,-1 w260'); look()
        out = {'bad': bad, 'from': begin, 'to': max(seen), 'back': place() == begin, 'shown': shown}
    else:
        side = lambda: screen()[162:202, 230:320].copy(); turns = {'digits A': 2, 'digits B': 3, 'bars': 5}[part]; empty = []
        for q in range(7):
            if q in (0, 1, 4, 6): empty.append(not (side()[:, 3:] > 0).any() or q == 0)
            if q == turns: break
            steps(r, 'n3,1 w400')
        steps(r, 'k1 w500'); steps(r, 'n3,-1 w120 ' * (17 if part == 'bars' else 3) + 'w200'); got = [side()]
        for _ in range(35 if part != 'bars' else 17): steps(r, 'n3,1 w200'); got.append(side())
        steps(r, 'n3,1 w300'); out = {'different': len({x.tobytes() for x in got}), 'the last stays': (side() == got[-1]).all(), 'brightest': [int(x.max()) for x in got], 'colours': [set(np.unique(x).tolist()) for x in got], 'empty': empty}
    out['faults'] = faults(); r.close(); return out


class MenuList510D(unittest.TestCase):
    """The setup menu's list from end to end, and the samples of the colours"""
    @classmethod
    def setUpClass(cls):
        with ProcessPoolExecutor(6) as ex: cls.see = dict(zip(LIST_PARTS, ex.map(menulist, LIST_PARTS)))
    def test_no_line_lost(self):
        parts = [self.see[f'groups {n}'] for n in (0, 3, 6, 9, 12, 15)]; self.assertEqual([p['bad'] for p in parts], [[]] * 6); self.assertTrue(all(p['back'] for p in parts))
        self.assertEqual((parts[0]['from'], parts[-1]['to']), (1, 128)); self.assertTrue(all(b['from'] <= a['to'] for a, b in zip(parts, parts[1:])), 'no item left out')
    def test_numbers(self):
        """each number has a picture of its own (until 2026-12-27 140 to 143 looked like 100 to 103)"""
        got = {}
        for n in (0, 3, 6, 9, 12, 15):
            for k, v in self.see[f'groups {n}']['shown'].items(): got.setdefault(k, set()).update(v)
        self.assertEqual({k: len(v) for k, v in got.items()}, dict.fromkeys(got, 1)); self.assertEqual(len({x for v in got.values() for x in v}), len(got)); self.assertTrue({1, 29, 100, 103, 140, 141, 142} <= set(got), sorted(got))
    def test_samples(self):
        import freqmenu, scopemenu; from looks import SOLID
        for part in ('digits A', 'digits B'):
            x = self.see[part]; self.assertEqual((x['different'], x['the last stays'], all(x['empty'])), (36, True, True), part)
            for (name, _), c in zip(freqmenu.choices(), x['colours']):
                if name in SOLID and name not in ('WHITE', 'BLUE', 'PINK'): self.assertTrue(any(abs((v >> 11) - (SOLID[name] >> 11)) < 2 and abs((v >> 5 & 63) - (SOLID[name] >> 5 & 63)) < 2 and abs((v & 31) - (SOLID[name] & 31)) < 2 for v in c), (part, name))
        x = self.see['bars']; self.assertEqual((x['different'], x['the last stays'], all(x['empty'])), (18, True, True))
        for name, c in zip(scopemenu.NAMES, x['colours']):
            if name != 'BLUE': self.assertTrue({scopemenu.shade(scopemenu.COLOURS[name], u) for u in (0, scopemenu.TALL)} <= c, name)
    def test_no_faults(self): self.assertEqual({k: x['faults'] for k, x in self.see.items()}, dict.fromkeys(LIST_PARTS, (0, 0, 0)))


def light(part):
    """The light above the dial (mods/ledmenu.py), by the three pins it hangs on; MY GLYPH and the darkest brightness beside it.  'yaesu', 'as yaesu': his firmware and ours with nothing chosen; 'chosen': a
    colour for each situation; 'menu A', 'menu B': every line, every colour, the light itself while choosing; 'cuts', 'foreign': kept at once, wrong bytes; 'dark': the brightness of before."""
    import release, ledmenu
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = '' if part == 'yaesu' else release.RADIO, '1'
    from radio import Radio
    from probe import steps
    C, F = ledmenu.COLOURS, ledmenu.FIELDS; see = {}; faults = lambda r: (r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0]); io = lambda a, b: r.sub.p.mem.get(a, 0) >> b & 1
    pins = lambda: C[io(0x8C02C, 1) | io(0x8C028, 2) << 1 | io(0x8C028, 0) << 2]; kept = lambda e=None: ledmenu.stored(e or bytes(r.main.eeprom.mem))
    def start(e): r = Radio(eeprom=bytes(e), cold=True); r.run_ms(9500); return r
    E = bytearray(named(0xA1))
    for i, f in enumerate((145.5, 146.525)): k = round(f * 1000); E[0x5600 + 16 * i:0x5610 + 16 * i] = bytes([0x81, 0xC1, k // 100000 | (k % 10 == 5) << 7, k // 1000 % 100 // 10 << 4 | k // 1000 % 10, k // 100 % 10 << 4 | k // 10 % 10]) + bytes.fromhex('040000000c000f000c0000')       # two PMG channels: without one the page does not open
    E = bytes(E); TEST = dict(VFO='PURPLE', ALL='WHITE', BANDS='CYAN', GROUP='RED', PMG='GREEN', HEARING='ORANGE', SENDING='BLUE')
    if part in ('yaesu', 'as yaesu', 'chosen', 'only modes'):
        r = start(ledmenu.stored(E, {k: c for k, c in TEST.items() if part == 'chosen' or k not in ('HEARING', 'SENDING')}) if part[0] in 'co' else E); r.main.rf.set([]); out = [pins()]
        for q in ('k10', 'k12', 'k5', 'k5', 'k10', 'k10', 'k12', 'k13', 'k13'): steps(r, q + (' w1500' if q == 'k13' else ' w900')); out.append(pins())
        see['modes'] = out; a, b = (round(r.main.rf.freq(n), 4) for n in (1, 2)); out = []
        for f in (a, b): r.main.rf.set([dict(mhz=f, level=9, sound='voice')]); r.run_ms(900); out.append(pins()); r.main.rf.set([]); r.run_ms(900)
        r.panel.key(15); r.run_ms(700); out.append(pins()); r.panel.key(15, False); r.run_ms(1200); see['heard, sent, after'] = out + [pins()]
    if part.startswith('menu'):
        r = start(E); steps(r, 'h1 w900'); own = lambda: r.main.peek(0x4804, 1)[0] ^ r.main.peek(0x809ABA, 1)[0] ^ 0xA4; lines = range(1, 5) if part[-1] == 'A' else range(5, 8); see['turns'], see['shown'] = {}, []
        for n in lines:
            for _ in range(20):
                if (r.main.peek(0x809ABA, 1)[0], own()) == (ledmenu.ITEM - 1, n): break
                steps(r, 'n3,1 w200')
            steps(r, 'k1 w400'); first = kept()[F[n - 1]]; got = []
            for _ in range(8): steps(r, 'n3,1 w250'); got.append(pins()); see['shown'].append(kept()[F[n - 1]] == got[-1] or n > 5 and kept()[F[n - 1]] == 'OFF')
            back = kept()[F[n - 1]] == first; steps(r, 'n3,-1 w300 n3,-1 w300'); see['turns'][F[n - 1]] = got, back, kept()[F[n - 1]]; steps(r, 'k9 w400')
            if r.main.peek(0x809AB9, 1)[0] != 2: steps(r, 'h1 w900')
    if part == 'cuts':                                   # with nothing in the capacitors; a factory reset is in 'reset'
        r = start(E); steps(r, 'h1 w900 ' + 'n3,1 w200 ' * 11 + 'k1 w400 n3,1 w300'); a = kept()['VFO']; r = start(r.cut(0)); see['dead at once'] = a, pins(), kept()['VFO']; steps(r, 'k12 w900'); r = start(r.cut()); see['then'] = pins(), kept()['VFO']
    if part == 'reset':
        r = start(ledmenu.stored(E, TEST)); a = pins(); steps(r, 'h1 w900 ' + 'n3,1 w30 ' * 150 + 'w500 n3,-1 w400 k1 w900 n3,1 w500 k1 w3000'); see['cleared'] = a, kept() == ledmenu.stored(bytes(1024)); r = start(r.cut()); r.run_ms(3000); see['then'] = pins(), kept() == ledmenu.stored(bytes(1024))      # as with Yaesu's: dark until it asks for a callsign
    if part == 'foreign':
        out = []
        for b in (b'\xff' * 3, b'\x20\0\0'): e = bytearray(E); e[ledmenu.EEPROM:ledmenu.EEPROM + 3] = b; r = start(e); out.append(pins())
        see['pins'] = out
    if part == 'dark':                                   # the three steps that looked like off, and the darkest there is now
        out = []
        for n in (1, 2, 7, 8): e = bytearray(E); e[0x28F] = n; r = start(e); a = r.sub.p.mem; now = lambda: r.sub.p.mem.get(0x88042, 0) | r.sub.p.mem.get(0x88043, 0) << 8; v = [now()]; steps(r, 'h1 w900 k1 w400 n3,-1 w300'); v.append(now()); steps(r, 'n3,1 w300'); out.append(v + [now()])
        see['levels'] = out
    see['faults'] = faults(r); r.close(); return see


def start_up(call):
    """The callsign on the start-up screen: large, whole, in the middle, below the red line; and gone from the main screen"""
    import release, numpy as np
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.RADIO, '1'
    from radio import Radio
    e = bytearray(named(0xA1)); e[0x2C8:0x2D2] = call.encode().ljust(10, b'\xff'); r = Radio(eeprom=bytes(e), cold=True); r.run_ms(2500); a = np.frombuffer(bytes(r.sub.lcd.fb), '<u2').reshape(-1, 320)[:240]; b = a[135:] > 0; x, y = np.flatnonzero(b.any(0)), np.flatnonzero(b.any(1))
    logo = bool((a[8:122] > 0).any()); r.run_ms(3000); out = {'left, right': (int(x[0]), int(319 - x[-1])) if len(x) else None, 'rows': (int(y[0]) + 135, int(y[-1]) + 135) if len(y) else None, 'pieces': int((np.diff(np.concatenate([[0], b.any(0).astype(int)])) == 1).sum()), 'logo': logo, 'faults': (r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0])}; r.close(); return out


def volume_bar(pair):
    """The volume bar is in its receiver's frequency colour, red with it while transmitting; the squelch stays amber"""
    import release, freqmenu, numpy as np
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.RADIO, '1'
    from radio import Radio
    from probe import steps
    e = bytearray(named(0xA1)); a, b = pair; e[0xBC], e[0xD6] = a, 0x80 | b;      # B is the upper one
    r = Radio(eeprom=bytes(e), cold=True); r.run_ms(9500); see = {}; own = {n: (c,) * 4 for n, c in freqmenu.OWN.items()}
    rgb = lambda c: c[0] >> 3 << 11 | c[1] >> 2 << 5 | c[2] >> 3; screen = lambda: np.frombuffer(bytes(r.sub.lcd.fb), '<u2').reshape(-1, 320)[:240]
    def want(n, up):
        name, c = freqmenu.choices()[n]
        if not n: return [0xFFFF if up else rgb((150, 154, 162))] * 4
        c = c or own[name]; m = 20 if up else 13; out = []
        for j in range(4): v = j * 41 // 3; k = 2 * (v >= 21); v -= 21 * (k > 0); out.append(rgb([m * (c[k][i] * (20 - v) + c[k + 1][i] * v) // 400 for i in range(3)]))
        return out
    bars = lambda: [[int(screen()[y + j, 40]) for j in range(4)] for y in (125, 225)]
    see['bars'] = bars() == [want(b, 1), want(a, 0)]; see['differ'] = bars()[0] != bars()[1]
    if os.environ.get('SHOT'): open(os.environ['SHOT'] + f'{a}-{b}.png', 'wb').write(r.sub.lcd.png())
    r.panel.key(15); r.run_ms(900); see['sending'] = bars() == [[rgb((255, 40, 24))] * 4, want(a, 0)]; r.panel.key(15, False); r.run_ms(1500); see['after'] = bars() == [want(b, 1), want(a, 0)]
    steps(r, 'n2,2 w250'); see['another knob'] = bars()[1] == want(a, 0); see['faults'] = r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0]; r.close(); return see


BARS = (0, 0), (3, 7), (1, 2), (28, 35), (33, 27)
LIGHT_PARTS = 'yaesu', 'as yaesu', 'chosen', 'only modes', 'menu A', 'menu B', 'cuts', 'reset', 'foreign', 'dark'
SIGNS = 'KN0ME', 'N0CALL', 'W1W', 'KD9ABC/MM', 'WWWWWWWWWW', 'KN0ME-9'


class Light510D(unittest.TestCase):
    """The light above the dial, the start-up callsign, the volume bar and the darkest brightness.  Alone: sh r.sh test_radio.py Light510D"""
    @classmethod
    def setUpClass(cls):
        with ProcessPoolExecutor(5) as ex: a, b = ex.map(light, LIGHT_PARTS), ex.map(start_up, SIGNS); c = ex.map(volume_bar, BARS); cls.see, cls.signs, cls.volume = dict(zip(LIGHT_PARTS, a)), dict(zip(SIGNS, b)), dict(zip(BARS, c))
    def test_as_yaesu(self):
        a, b = self.see['yaesu'], self.see['as yaesu']; self.assertEqual(a, b); self.assertEqual(a['modes'], ['BLUE', 'BLUE', 'GREEN', 'RED', 'BLUE', 'BLUE', 'BLUE', 'BLUE', 'ORANGE', 'BLUE']); self.assertEqual(set(a['heard, sent, after']), {'BLUE'})
    def test_chosen(self):
        modes = ['PURPLE', 'PURPLE', 'WHITE', 'CYAN', 'RED', 'PURPLE', 'RED', 'PURPLE', 'GREEN', 'PURPLE']; a, b = self.see['chosen'], self.see['only modes']; self.assertEqual((a['modes'], b['modes']), (modes, modes))
        self.assertEqual((a['heard, sent, after'], b['heard, sent, after']), (['ORANGE', 'ORANGE', 'BLUE', 'PURPLE'], ['PURPLE'] * 4))
    def test_menu(self):
        import ledmenu; C = ledmenu.COLOURS; t = self.see['menu A']['turns'] | self.see['menu B']['turns']; self.assertEqual(list(t), list(ledmenu.FIELDS))
        for (f, (got, back, two)), y in zip(t.items(), ledmenu.YAESU): self.assertEqual((got[:7], back, two), ([C[(y + i) & 7] for i in range(1, 8)], True, C[(y - 2) & 7]), f)
        self.assertTrue(all(self.see['menu A']['shown'] + self.see['menu B']['shown']), 'the light shows what is being chosen')
    def test_supply_cuts(self): self.assertEqual((self.see['cuts']['dead at once'], self.see['cuts']['then'], self.see['foreign']['pins']), (('CYAN',) * 3, ('GREEN', 'CYAN'), ['BLUE', 'BLUE']))
    def test_factory_reset(self): self.assertEqual((self.see['reset']['cleared'], self.see['reset']['then']), (('PURPLE', True), ('BLUE', True)))
    def test_volume_bar(self): self.assertEqual(self.volume, {k: {'bars': True, 'differ': True, 'sending': True, 'after': True, 'another knob': True, 'faults': (0, 0, 0)} for k in BARS})
    def test_darkest(self): self.assertEqual(self.see['dark']['levels'], [[3200, 3200, 2880]] * 4)
    def test_start_up_callsign(self):
        for c, x in self.signs.items():
            with self.subTest(c): l, r = x['left, right']; top, foot = x['rows']; self.assertTrue(x['logo']); self.assertLessEqual(abs(l - r), 6); self.assertGreaterEqual(min(l, r), 4); self.assertTrue(135 <= top < foot < 238, (top, foot)); self.assertGreaterEqual(foot - top, 24 if c == 'W' * 10 else 28)
        self.assertGreaterEqual(min(self.signs[c]['rows'][1] - self.signs[c]['rows'][0] for c in ('KN0ME', 'N0CALL')), 58)
    def test_no_faults(self): self.assertEqual({k: x['faults'] for k, x in (self.see | self.signs).items()}, dict.fromkeys((*LIGHT_PARTS, *SIGNS), (0, 0, 0)))


STYLE_PAGES = 'w1', 'k4 w2500', 'k4 w700', 'k1 w900', 'n3,1 w400', 'k9 w700', 'h1 w1500', 'n3,1 w400', 'k1 w500', 'k1 w500', 'k9 w900', 'k12 w1500', 'h12 w1500', 'k9 w900', 'k13 w2000', 'k13 w900', 'h9 w1500', 'h9 w900'


def styled(part):
    """STYLE (mods/style.py).  part: a look's name, or what is tried"""
    import ctypes, release, style, numpy as np
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.RADIO, '1'
    from radio import Radio
    from probe import steps
    E = bytes(named(0xA1)); see = {}; kept = lambda r: style.stored(r.main_do('bytes(m.eeprom.mem)'))
    def start(e): r = Radio(eeprom=e, cold=True); r.run_ms(9500); return r
    shown = lambda r: np.frombuffer(bytes(r.sub.lcd.fb), '<u2').astype('u4'); painted = lambda r: np.frombuffer(r.sub.peek(0x704B000, 153600), '<u2').astype('u4')
    page = lambda r: int(np.bincount(shown(r)[320 * 30:320 * 230]).argmax()); dark = lambda r: bool((shown(r) == painted(r)).all())
    square = lambda v: v.reshape(240, 320); weight = lambda a: ((a >> 11) * 2 + (a >> 5 & 63) + (a & 31) * 2).astype(int)
    if part in style.NAMES:                              # a point like its neighbours has one colour for each painted one; a soft edge lies between its two sides, not lighter than the page or as dark as the letter
        r = start(style.stored(E, part)); m, twice, edges, outside = {}, 0, 0, 0
        for s in STYLE_PAGES:
            steps(r, s)
            d, a = square(painted(r)), square(shown(r)); w = d[1:-1, 1:-1]; flat = (w == d[1:-1, :-2]) & (w == d[1:-1, 2:]) & (w == d[:-2, 1:-1]) & (w == d[2:, 1:-1])
            for p in np.unique((w << 16 | a[1:-1, 1:-1])[flat]): c, v = int(p) >> 16, int(p) & 0xFFFF; twice += m.setdefault(c, v) != v
            d, a = weight(d), weight(a); k, p, q = d[:, 1:-1], d[:, :-2], d[:, 2:]; e = ((p < k) != (q < k)) & (p != k) & (q != k) & (abs(p - q) >= 24) & (k > 7); edges += int(e.sum())
            outside += int((e & ((a[:, 1:-1] < np.minimum(a[:, :-2], a[:, 2:]) - 6) | (a[:, 1:-1] > np.maximum(a[:, :-2], a[:, 2:]) + 6))).sum())
        rgb = lambda v: ((v >> 11) / 31, (v >> 5 & 63) / 63, (v & 31) / 31); lum = lambda v: sum(k * (((x + .055) / 1.055) ** 2.4 if x > .04 else x / 12.92) for k, x in zip((.2126, .7152, .0722), rgb(v)))
        con = lambda a, b: (max(lum(a), lum(b)) + .05) / (min(lum(a), lum(b)) + .05)
        see['colours'] = len(m) > 10, twice; see['edges'] = edges > 5000, outside < edges / 200; see['same as painted'] = all(c == v for c, v in m.items()); see['light'] = lum(m[0]) > .5
        see['letters'] = con(m[0xFFFF], m[0]) >= 7; see['chosen'] = con(m[0xFE00], m[0]) >= 4.5; see['second picture used'] = any(r.sub.peek(0x70C0000, 153600))
    if part == 'left over':                              # after a copy of everything each point is as it was from the small copies before
        r = start(style.stored(E, 'CERAMIC')); see['points'] = []
        for s, more in (('n0,1 w500 n0,1 w500', 'n0,1 w500'), ('h1 w1500 n3,1 w300 n3,1 w400', 'n3,1 w500'), ('k9 w900 k9 w900 k12 w1500', 'n0,1 w500')):
            steps(r, s); a, d = square(shown(r)), square(painted(r)); r.sub.poke(0x7BF00, bytes(4)); steps(r, more); b, new = square(shown(r)), square(painted(r)) != d; near = new.copy()
            for i in range(1, 7): near[i:] |= new[:-i]; near[:-i] |= new[i:]
            new = near.copy()
            for i in range(1, 7): near[:, i:] |= new[:, :-i]; near[:, :-i] |= new[:, i:]
            see['points'].append((r.sub.peek(0x7BF00, 4) != bytes(4), int((~near).sum()) > 30000, int((a != b)[~near].sum())))
    if part == 'menu':                                   # each turn changes the whole screen at once, round and round
        r = start(E); steps(r, 'h1 w1200 n3,1 w300 k1 w400'); see['turns'], pages = [], []
        for _ in range(10): steps(r, 'n3,1 w250'); see['turns'].append(style.NAMES[r.main.peek(0x800033, 1)[0] & 15]); pages.append(page(r))
        see['DARK again'] = dark(r); steps(r, 'n3,-1 w250'); see['back'] = style.NAMES[r.main.peek(0x800033, 1)[0] & 15], page(r) == pages[8] != 0; see['five light'] = sum((p >> 5 & 63) > 45 for p in pages)
    if part == 'cuts':                                   # with nothing in the capacitors: Yaesu's settings come back as they were; else it is kept
        r = start(E); steps(r, 'h1 w1200 n3,1 w300 k1 w400' + ' n3,1 w250' * 6); r = start(r.cut(0)); see['dead at once'] = kept(r) in ('DARK', 'STRATA'), page(r) == 0 if kept(r) == 'DARK' else page(r) > 0
        r = start(style.stored(E, 'DARK')); steps(r, 'h1 w1200 n3,1 w300 k1 w400' + ' n3,1 w250' * 6 + ' k9 w600 k9 w900'); a = page(r); r = start(r.cut()); see['then'] = kept(r), page(r) == a != 0
    if part == 'foreign':
        see['dark'] = []
        for b in (0xFF, 0x00, 0xAA, 0xAF, 0x05): e = bytearray(E); e[style.EEPROM] = b; r = start(bytes(e)); see['dark'].append(dark(r))
    if part == 'reset':
        r = start(style.stored(E, 'STRATA')); a = page(r); steps(r, 'h1 w900 ' + 'n3,1 w30 ' * 150 + 'w500 n3,-1 w400 k1 w900 n3,1 w500 k1 w3000'); r = start(r.cut()); r.run_ms(3000); see['light, then dark'] = a != 0, dark(r), kept(r)
    if part == 'sending':                                # red digits; painting them does not lose the look
        r = start(style.stored(E, 'STRATA')); a = page(r); r.panel.key(15); r.run_ms(900); v = shown(r)[320 * 50:320 * 95]
        see['red'] = int(((v >> 11 > 18) & ((v >> 5 & 63) < 12) & ((v & 31) < 6)).sum()) > 1500, page(r) == a; r.panel.key(15, False); r.run_ms(1500); see['after'] = page(r) == a
    if part == 'start-up':                               # light from the first picture on, not black first
        r = Radio(eeprom=style.stored(E, 'STRATA'), cold=True); seen = []
        for _ in range(60): r.run_ms(50); seen.append((page(r), int((shown(r) != 0).sum())))
        pictures = [p for p, n in seen if n > 500]; see['pictures'] = len(pictures) > 5, set(pictures) == {pictures[-1]} != {0}
    if part == 'small chip':                             # half of the external RAM, which then is there twice: DARK, as without it
        r = Radio(eeprom=style.stored(E, 'STRATA'), cold=True); c = r.sub.cpu; half = c._bufs[[m[0] for m in c._maps].index(0x7000000)]
        for i in range(8): c.lib.rxc_map(0x7000000 + 0x80000 * i, 0x80000, ctypes.addressof(half), 0)
        r.run_ms(9500); see['dark'] = [dark(r)]
        for s in ('k4 w2500', 'k4 w700', 'k1 w900', 'k9 w700', 'h1 w1500', 'k9 w900'): steps(r, s); see['dark'].append(dark(r))
    if part == 'glyph':                                  # light with a line round it on a light look, filled on a dark one; changes with the look
        import c4fm, outline
        os.environ['FTM_LOOK'] = release.RADIO.replace('UFO', 'FROGWIZ'); n, o = outline.glyphs()['FROGWIZ']; r = start(style.stored(E, 'CERAMIC')); see['kinds'] = []
        def kind(k, box):                                # what is painted where the glyph covers a point, and beside it, against the ground
            d = weight(square(painted(r)))[box]; h, w = k.shape; best = None; K = np.pad(k, 1); full, none = K == 64, K == 0; ring = none & np.logical_or.reduce([np.roll(K, a, b) == 64 for a in (1, -1) for b in (0, 1)])
            for y in range(d.shape[0] - h - 1):
                for x in range(d.shape[1] - w - 1): p = d[y:y + h + 2, x:x + w + 2]; v = float(p[ring].mean() - p[full].mean()); best = v if best is None or abs(v) > abs(best) else best
            return 'lined' if best > 80 else 'filled' if best < -80 else round(best)
        small = outline.fill(o, 2048, 2048, n, 19); strip = lambda: kind(small, np.s_[0:23, 4:n + 10]); see['kinds'].append(strip())
        steps(r, 'k6 w900'); r.main.rf.set([dict(mhz=round(r.main.rf.freq(2), 3), level=7, sound='voice', call='K9ZZZ', spare=c4fm.field(c4fm.NAMES.index('FROGWIZ') + 1).decode())]); r.run_ms(2500); see['call'] = kind(outline.fill(o, 4096, 4096, 2 * n, 38), np.s_[44:100, 0:120]); see['shot'] = r.sub.lcd.png()
        r.main.rf.set([]); steps(r, 'w1500 h1 w1200 n3,1 w300 k1 w400 n3,1 w300 n3,1 w300'); see['DARK'] = dark(r); steps(r, 'k9 w600 k9 w1500'); see['kinds'].append(strip())
        steps(r, 'h1 w1200 k1 w400 n3,-1 w300'); see['light again'] = not dark(r); steps(r, 'k9 w600 k9 w1500'); see['kinds'].append(strip())
    see['faults'] = r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0]; r.close(); return see


STYLE_PARTS = 'menu', 'cuts', 'foreign', 'reset', 'sending', 'start-up', 'small chip', 'left over', 'glyph'


class Style510D(unittest.TestCase):
    """The ten looks of the screen.  Alone: sh r.sh test_radio.py Style510D"""
    @classmethod
    def setUpClass(cls):
        import style; cls.names = style.NAMES; jobs = (*STYLE_PARTS, *style.NAMES)
        with ProcessPoolExecutor(5) as ex: cls.see = dict(zip(jobs, ex.map(styled, jobs)))
    def test_looks(self):
        for i, n in enumerate(self.names):
            with self.subTest(n): x = self.see[n]; self.assertEqual((x['colours'], x['same as painted'], x['light'], x['letters'], x['chosen'], x['second picture used'], x['edges']), ((True, 0), i == 0, i > 4, True, True, i > 0, (True, True)))
    def test_glyph(self): g = self.see['glyph']; self.assertEqual((g['kinds'], g['call'], g['DARK'], g['light again']), (['lined', 'filled', 'lined'], 'lined', True, True))
    def test_nothing_left_over(self): self.assertEqual(self.see['left over']['points'], [(True, True, 0)] * 3)
    def test_menu(self): m = self.see['menu']; self.assertEqual((m['turns'], m['back'], m['DARK again'], m['five light']), (self.names[1:] + ['DARK'], ('DRIFT', True), True, 5))
    def test_supply_cuts(self): c = self.see['cuts']; self.assertEqual((c['dead at once'], c['then']), ((True, True), ('STRATA', True)))
    def test_dark_unless_chosen(self): self.assertEqual((self.see['foreign']['dark'], self.see['reset']['light, then dark'], self.see['small chip']['dark']), ([True] * 5, (True, True, 'DARK'), [True] * 7))
    def test_sending(self): self.assertEqual((self.see['sending']['red'], self.see['sending']['after']), ((True, True), True))
    def test_start_up(self): self.assertEqual(self.see['start-up']['pictures'], (True, True))
    def test_no_faults(self): self.assertEqual({k: x['faults'] for k, x in self.see.items()}, dict.fromkeys(self.see, (0, 0, 0)))


def visualized(part):
    """VISUALIZER (mods/visual.py).  part: a picture's name, or what is tried"""
    import release, visual, numpy as np
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.RADIO, '1'
    from radio import Radio
    from probe import steps
    E = bytes(named(0xA1)); see = {}; kept = lambda r: visual.stored(r.main_do('bytes(m.eeprom.mem)'))
    def start(e): r = Radio(eeprom=e, cold=True); r.run_ms(9500); return r
    def air(r, sound): r.main.rf.set([dict(mhz=round(r.main.rf.freq(2), 4), level=8, sound=sound)] if sound else []); r.run_ms(1500)
    lower = lambda r: np.frombuffer(bytes(r.sub.lcd.fb), '<u2').reshape(240, 320)[150:].copy(); wire = lambda r: r.sub.peek(0xE16A, 1)[0] // 20; lit = lambda a: (a >> 5 & 63).astype(int)
    if part in visual.NAMES[1:]:                         # 1 kHz stands where it belongs; nothing moves without sound, on the air or under the menu
        r = start(visual.stored(E, part)); steps(r, 'k4 w1200'); air(r, None); still = lower(r); r.run_ms(300); see['still'] = (lower(r) == still).all(); air(r, 'tone'); a = lower(r); v = lit(a); high = np.where((v > 12).any(0), 91 - np.argmax(v > 12, 0), 0)
        if part in ('BARS', 'LINE', 'MIRROR'): see['at'] = 80 <= np.argmax(high[8:312]) + 8 <= 100
        if part == 'WAVE': m = np.array([np.argmax(v[4:, x]) for x in range(8, 312)]) > 41; see['at'] = 36 <= int((m[1:] != m[:-1]).sum()) <= 40      # 19 ms of it: 38 times through the middle
        air(r, 'voice'); n = [lower(r)]
        for _ in range(8): r.run_ms(150); n.append(lower(r))
        see['moves'] = len({x.tobytes() for x in n}) > 5; drawn = [0]; old = r.sub.lcd.fb; was = b''
        for _ in range(100): r.run_ms(10); b = lower(r).tobytes(); drawn[0] += b != was; was = b
        see['a second'] = drawn[0]
        r.panel.key(15); r.run_ms(1200); b = lower(r); see['sending'] = (b == still).all(); r.panel.key(15, False); r.run_ms(2500)
        f = r.main.rf.freq(1), r.main.rf.freq(2), r.main.peek(0x809A9B, 1)[0]; steps(r, 't60,200 w900 t250,190 w900 t160,225 w900'); see['finger'] = (r.main.rf.freq(2), r.main.peek(0x809A9B, 1)[0]) == f[1:]
        r = start(r.cut()); see['after a cut'] = kept(r), wire(r)
    if part == 'menu':
        r = start(E); steps(r, 'h1 w1200' + ' n3,1 w400' * 7 + ' k1 w400'); side = lambda: np.frombuffer(bytes(r.sub.lcd.fb), '<u2').reshape(240, 320)[162:203, 230:].tobytes(); see['turns'], samples = [], [side()]
        for _ in range(5): steps(r, 'n3,1 w400'); see['turns'].append((visual.NAMES[r.main.peek(0x800032, 1)[0] & 15], wire(r))); samples.append(side())
        see['samples'] = len(set(samples[:5])), samples[5] == samples[0]; steps(r, 'n3,-1 w400'); see['back'] = kept(r); steps(r, 'k9 w600 k9 w900 k4 w1200'); air(r, 'voice'); a = lower(r); r.run_ms(150); see['shown'] = wire(r) == 4 and bool((lower(r) != a).any())
    if part == 'cuts': r = start(E); steps(r, 'h1 w1200' + ' n3,1 w400' * 7 + ' k1 w400 n3,1 w400'); r = start(r.cut(0)); see['dead at once'] = kept(r) in ('BAND SCOPE', 'BARS')
    if part == 'foreign': see['scope'] = []; [see['scope'].append(wire(r := start(bytes(e)))) for b in (0xFF, 0x00, 0xA5, 0xAF, 0x03) for e in [bytearray(E)] if e.__setitem__(visual.EEPROM, b) is None]
    if part == 'reset': r = start(visual.stored(E, 'WAVE')); a = wire(r); steps(r, 'h1 w900 ' + 'n3,1 w30 ' * 150 + 'w500 n3,-1 w400 k1 w900 n3,1 w500 k1 w3000'); r = start(r.cut()); r.run_ms(3000); see['then'] = a, kept(r)
    if part.startswith('slow'):                          # a panel that needs 60 ms for each picture (a real radio, 2026-12-29: the page stood still): its own clock, the count of samples, runs ahead at every copy
        r = start(visual.stored(E, part[5:])); steps(r, 'k4 w1200'); air(r, None); x = r.sub.exdma; begin = x._start; n = [0]; page = lambda: np.frombuffer(bytes(r.sub.lcd.fb), '<u2').reshape(240, 320)[45:100].copy()
        def late(): n[0] += 1; r.sub.poke(0x78004, (int.from_bytes(bytes(r.sub.peek(0x78004, 4)), 'little') + 960 & 0xFFFFFFFF).to_bytes(4, 'little')); begin()
        x._start = late; r.run_ms(500); see['follows'] = []
        for turn in ('n0,1', 'n0,1', 'n0,-1'): a = page(); r.run_ms(300); still = (page() == a).all(); steps(r, turn + ' w300'); see['follows'].append(bool(still and (page() != a).any()))
        m = n[0]; r.run_ms(1000); see['pictures'] = n[0] - m > 5
    if part == 'others':                                 # the activity view goes before it, and leaves it as it was; without a picture the sound is not asked for; the band scope is as ever
        r = start(visual.stored(E, 'BARS')); asked = lambda: r.sub.peek(0xE191, 1)[0] >> 3 & 1; see['closed'] = asked(); steps(r, 'k4 w1200'); air(r, 'voice'); see['open'] = asked(), wire(r); steps(r, 'h9 w1200'); see['activity'] = asked(), wire(r)
        steps(r, 'h9 w1500'); see['again'] = asked(), wire(r); steps(r, 'k12 w1500'); see['memories'] = asked(), wire(r), int((lower(r)[84:88] == 0xFFFF).sum()) > 500; steps(r, 'k12 w900 k4 w900'); see['closed again'] = asked()
        r.close(); r = start(E); steps(r, 'k4 w1500'); f = r.main.peek(0x809A9B, 1)[0]; steps(r, 't100,200 w1500'); see['a bar can be touched'] = f, r.main.peek(0x809A9B, 1)[0]
    see['faults'] = r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0]; r.close(); return see


VISUAL_PARTS = 'menu', 'cuts', 'foreign', 'reset', 'others', 'slow BARS', 'slow LINE', 'slow MIRROR', 'slow WAVE'


class Visual510D(unittest.TestCase):
    """The pictures of the sound.  Alone: sh r.sh test_radio.py Visual510D"""
    @classmethod
    def setUpClass(cls):
        import visual; cls.names = visual.NAMES; jobs = (*visual.NAMES[1:], *VISUAL_PARTS)
        with ProcessPoolExecutor(5) as ex: cls.see = dict(zip(jobs, ex.map(visualized, jobs)))
    def test_pictures(self):
        for i, n in enumerate(self.names[1:]):
            with self.subTest(n): x = self.see[n]; self.assertEqual({k: x[k] for k in ('still', 'at', 'moves', 'sending', 'finger', 'after a cut')}, {'still': True, 'at': True, 'moves': True, 'sending': True, 'finger': True, 'after a cut': (n, i + 1)}); self.assertGreater(x['a second'], 25)
    def test_menu(self): m = self.see['menu']; self.assertEqual((m['turns'], m['samples'], m['back'], m['shown']), ([(n, i) for i, n in enumerate(self.names)][1:] + [('BAND SCOPE', 0)], (5, True), 'WAVE', True))
    def test_band_scope_unless_chosen(self): self.assertEqual((self.see['cuts']['dead at once'], self.see['foreign']['scope'], self.see['reset']['then']), (True, [0] * 5, (4, 'BAND SCOPE')))
    def test_slow_panel(self): self.assertEqual({k: (x['follows'], x['pictures']) for k, x in self.see.items() if k.startswith('slow')}, {'slow ' + n: ([True] * 3, True) for n in self.names[1:]})
    def test_others(self):
        x = self.see['others']; self.assertEqual({k: x[k] for k in x if k != 'faults'}, {'closed': 0, 'open': (1, 1), 'activity': (0, 7), 'again': (1, 1), 'memories': (1, 1, True), 'closed again': 0, 'a bar can be touched': (7, 8)})
    def test_no_faults(self): self.assertEqual({k: x['faults'] for k, x in self.see.items()}, dict.fromkeys(self.see, (0, 0, 0)))


def held_call(kind):
    """A C4FM call on a named channel, 0.25 s a letter, the shortest DIGITAL POPUP: C the callsign is on the screen, n the channel's name, ? something else; | the call ends.
    'damaged': from the thirtieth message on half of the data arrives broken, 'lost position' and 'gaps' likewise; 'next station': half a second after it another one, without a callsign, in FM"""
    import dsp, release
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.RADIO, '1'
    from radio import Radio
    from probe import steps
    old, n = dsp.DSP.send, [0]
    def send(self, op, body=b'', size=32):
        body = bytearray(body)
        if 0xA5 <= op <= 0xA9:
            n[0] += 1
            if kind == 'damaged' and n[0] > 30 and n[0] // 40 % 2: body[5] |= 0xC0
            if kind == 'late' and n[0] > 30 and n[0] // 40 % 2: body[4] |= 0xC0
            if kind == 'lost position' and op == 0xA9 and n[0] > 30: return
        old(self, op, bytes(body), size)
    dsp.DSP.send = send; low = kind == 'other receiver'
    r = Radio(eeprom=named(0xA1), cold=True); r.run_ms(10500); steps(r, ('' if low else 'k10 w900 ') + 'k12 w900 k6 w900'); r.main.poke(0x80005B, b'\1'); f = round(r.main.rf.freq(2), 4)
    on = lambda level, **k: r.main.rf.set([dict(mhz=f, level=level, sound='voice', **k)]); call = dict(call='W1TST', spare='GLABK'); look = lambda: bytes(r.sub.lcd.fb)[640 * 50:640 * 98]
    name = look(); on(7, **call); r.run_ms(2500); there = look(); out = ''
    for i in range(56):
        if kind == 'gaps' and i < 36: on(0 if i % 10 == 0 else 7, **call)
        if i == 36: r.main.rf.set([]); out += '|'
        if i == 38 and kind == 'next station': on(7)
        r.run_ms(250); s = look(); out += 'C' if s == there else 'n' if s == name else '?'
    return out, there != name, (r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0])


def transmits(job):
    """(with TXRANGE, sales region, frequencies): tuned on the keypad, then PTT; those it transmits on"""
    wide, region, freqs = job; import release; from probe import steps; from radio import Radio
    look = release.RADIO.split(','); look[22] = '1' if wide else ''; os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = ','.join(look), '1'
    r = Radio(eeprom=named(0xA1), cold=True); r.run_ms(10500); m = r.main; at = lambda d: (32 + 64 * ((int(d) - 1) % 5), 85 if d in '12345' else 130); out = []
    for f in freqs:
        steps(r, 'k1 w900 t80,18 w900 ' + ' '.join('t%d,%d w200' % at(d) for d in f'{f * 1000:.0f}') + ' w1200'); assert abs(m.rf.freq(2) - f) < 0.01, (f, m.rf.freq(2))
        m.poke(0x809EB4, bytes([m.peek(0x809EB4, 1)[0] & 0xF0 | region])); r.panel.key(15); r.run_ms(700)
        if (m.peek(0x8009E0, 1)[0] | m.peek(0x8009F0, 1)[0]) >> 7: out.append(f)
        r.panel.key(15, False); r.run_ms(1500)
    return out


CALLS_HELD = 'plain', 'damaged', 'late', 'lost position', 'gaps', 'next station', 'other receiver'
RANGE = (136.9, 137.0, 150.0, 174.0), (174.1, 223.0, 400.0), (446.0, 462.5, 480.0, 480.1)


def receives(part):
    """RXRANGE (mods/rxrange.py): every frequency either receiver is tuned to, by keypad, knob, scanning, scope, memories, on the other receiver, and after supply cuts.  'low': the same below 108 MHz."""
    import release
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.RADIO, '1'
    from probe import steps
    from radio import Radio
    from frontend import IF
    bcd = lambda f: bytes.fromhex(f'{round(f * 100):05d}'.zfill(6)); e = bytearray(named(0xA1)); see, log, osc = {}, [], set()
    for n, f in enumerate((27.2, 21.0, 51.0, 146.52) if part.startswith('low') else (146.52, 850.0, 840.0, 927.5, 880.0, 446.0)): e[0x800 + 16 * n] = 0x81; e[0x802 + 16 * n:0x805 + 16 * n] = bcd(f)
    def start(e):
        r = Radio(eeprom=bytes(e), cold=True); old = r.main.front.tuned
        def tuned(n): old(n); lo = r.main.front.lo[n]; log.append((n, round(lo + IF[n] if lo > 342 else lo - IF[n], 4))); d = r.main.front.syn[n].get(6, 0xA00) >> 8; osc.add(round(lo * ((4 + (d & 3)) << (d >> 2 & 3))))
        r.main.front.tuned = tuned; r.run_ms(10500); return r
    r = start(e); at = lambda d: (32 + 64 * ((int(d) - 1) % 5), 85 if d in '12345' else 130)
    def do(s, n=2):                                      # where the receiver went, one after the other
        i = len(log); steps(r, s); out = [f for k, f in log[i:] if k == n]; return [f for i, f in enumerate(out) if not i or f != out[i - 1]]
    tune = lambda f, n=2: do('k1 w900 t80,18 w900 ' + ' '.join('t%d,%d w200' % at(d) for d in f'{f * 1000:06.0f}') + ' w1500', n)
    def sends(): r.panel.key(15); r.run_ms(700); on = (r.main.peek(0x8009E0, 1)[0] | r.main.peek(0x8009F0, 1)[0]) >> 7; r.panel.key(15, False); r.run_ms(1500); return on
    if part.startswith('typed'): see['at'] = [tune(f)[-1:] for f in ((550.1, 700.0, 823.95, 849.0) if part == 'typed' else (868.95, 894.0, 927.5, 999.9))]
    if part == 'refused': tune(850.0); see['back to'] = [(tune(f)[-1:], do('k9 w900'))[0] for f in (824.0, 880.0)]
    if part == 'sends': see['on'] = [(tune(f), sends())[1] for f in (600.0, 850.0, 927.5, 146.52)]
    if part == 'knob':
        see['up'], see['down'] = [], []
        for f in (823.95, 868.95): tune(f); see['up'].append(do('n0,5 w900')[-1:]); see['down'].append(do('n0,-3 w900')[-1:])
        tune(999.9); see['end'] = do('n0,9 w900 n0,3 w600')[-1:]; tune(549.95); see['over 550'] = do('n0,8 w900')[-1:]; tune(146.52); see['2 m'] = do('n0,1 w600')[-1:]
    if part == 'filter':
        out = []
        for f in (420.0, 548.0, 600.0, 850.0): tune(f); out.append(r.main.front.dac[5])
        see['voltage'] = out[0] != out[1], out[1:].count(out[1])
    if part == 'memories': see['at'] = [do('k12 w1500')] + [do('n0,1 w900') for _ in range(5)]
    if part.startswith('scan'):
        do('k12 w1500') if part == 'scan memories' else tune(823.8); steps(r, 'h1 w1200'); r.main.poke(0x809ABA, bytes([50])); see['over'] = do('n3,1 w500 k1 w5000 k9 w1000')
    if part == 'scope': tune(823.8); see['sweep'] = (lambda s: (min(s), max(s), len(set(s))))(do('k4 w5000', 1))
    if part == 'low': see['at'] = [tune(f)[-1:] for f in (21.0, 27.2, 50.125, 88.5, 107.9)]; see['filter'] = r.main.front.dac[5]
    if part == 'low edge': tune(21.05); see['down'] = do('n0,-9 w900 n0,-3 w600')[-1:]; tune(27.2); see['refused'] = [(tune(f)[-1:], do('k9 w900'))[0] for f in (20.9, 5.0)]; tune(107.95); see['over 108'] = do('n0,5 w900')[-1:]
    if part == 'low sends': see['on'] = [(tune(f), sends())[1] for f in (27.2, 50.125, 107.9, 146.52)]
    if part == 'low step':                               # TUNING STEP at 5 kHz, kept for each band: the CB channels are 10 kHz apart and end in 5
        tune(27.2); steps(r, 'h1 w1200'); r.main.poke(0x809ABA, bytes([31])); steps(r, 'n3,1 w500 k1 w700 n3,1 w500 k1 w1500'); see['at'] = tune(27.185)[-1:], do('n0,2 w900')[-1:]
    if part == 'low memories': see['at'] = [do('k12 w1500')] + [do('n0,1 w900') for _ in range(3)]; steps(r, 'h1 w1200'); r.main.poke(0x809ABA, bytes([50])); see['over'] = do('n3,1 w500 k1 w5000 k9 w1000')
    if part == 'low scope': tune(27.2); see['sweep'] = (lambda s: (min(s), max(s), len(set(s))))(do('k4 w5000', 1))
    if part == 'low other': do('k10 w900'); see['at'] = tune(27.2)[-1:]; r.run_ms(500); b = r.cut(); log.clear(); r = start(b); see['after'] = [f for n, f in log if n == 2][-1]
    if part == 'other': do('k10 w900'); see['at'] = tune(850.0)[-1:], tune(840.0)[-1:]
    if part == 'cut':
        tune(850.0); b = r.cut(); log.clear(); r = start(b); see['after'] = [f for n, f in log if n == 2][-1]; at_ = [i for i in range(len(b)) if b[i:i + 3] == bcd(850.0) and not 0x800 <= i < 0x900]; see['places'] = len(at_) > 0
        b = bytearray(b)
        for i in at_: b[i:i + 3] = bcd(840.0)            # as if another program had left one there
        log.clear(); r = start(b); r.run_ms(500); see['planted'] = [f for n, f in log if n == 2][-1:]
    see['oscillator'] = [f for f in osc if f and not 4300 <= f <= 5376]; see['telephones'] = [(n, f) for n, f in log if 824 <= f < 849 or 869 <= f < 894]; see['faults'] = r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0]; return see


RANGE_PARTS = 'typed', 'typed 2', 'refused', 'sends', 'knob', 'filter', 'memories', 'scan', 'scan memories', 'scope', 'other', 'cut', 'low', 'low edge', 'low sends', 'low step', 'low memories', 'low scope', 'low other'


class Range510D(unittest.TestCase):
    """The wider receive range.  Alone: sh r.sh test_radio.py Range510D"""
    @classmethod
    def setUpClass(cls):
        with ProcessPoolExecutor(8) as p: cls.see = dict(zip(RANGE_PARTS, p.map(receives, RANGE_PARTS)))

    def test_never_the_telephones(self):
        self.assertEqual({k: (v['telephones'], v['oscillator'], v['faults']) for k, v in self.see.items()}, dict.fromkeys(RANGE_PARTS, ([], [], (0, 0, 0))))

    def test_typed(self):
        s = self.see; self.assertEqual(s['typed']['at'] + s['typed 2']['at'], [[550.1], [700.0], [823.95], [849.0], [868.95], [894.0], [927.5], [999.9]]); self.assertEqual(s['refused']['back to'], [[850.0], [850.0]]); self.assertEqual(s['other']['at'], ([850.0], [850.0]))

    def test_transmits_as_before(self): self.assertEqual(self.see['sends']['on'], [0, 0, 0, 1]); self.assertEqual(self.see['low sends']['on'], [0, 0, 0, 1])

    def test_low(self):
        s = {k: v for k, v in self.see.items() if k.startswith('low')}; print(s)
        self.assertEqual((s['low']['at'], s['low']['filter']), ([[21.0], [27.2], [50.125], [88.5], [107.9]], 0)); self.assertEqual((s['low edge']['down'], s['low edge']['refused']), ([21.0], [[27.2], [27.2]]))
        self.assertTrue(108 < s['low edge']['over 108'][0] < 108.1); self.assertEqual(s['low step']['at'], ([27.185], [27.195])); self.assertEqual(s['low memories']['at'], [[27.2], [21.0], [51.0], [146.52]]); self.assertTrue({27.2, 21.0, 51.0, 146.52} <= set(s['low memories']['over']))
        w = s['low scope']['sweep']; self.assertTrue(w[0] < 27.1 and w[1] > 27.3); self.assertEqual((s['low other']['at'], s['low other']['after']), ([27.2], 27.2))

    def test_knob_and_scan(self):
        s = self.see; k = s['knob']; print(k, s['scan']['over'][:3], s['scope']['sweep'], s['filter'], s['cut'])
        self.assertTrue(849 <= k['up'][0][0] < 849.1 and 894 <= k['up'][1][0] < 894.1 and 823.9 < k['down'][0][0] < 824 and 868.9 < k['down'][1][0] < 869 and 999.9 < k['end'][0] < 1000 and 550 < k['over 550'][0] < 551, k)
        o = s['scan']['over']; self.assertTrue(min(o) < 824 and max(o) >= 849); self.assertTrue(s['scope']['sweep'][0] < 824 and s['scope']['sweep'][1] >= 849)

    def test_memories(self):
        s = self.see; self.assertEqual(s['memories']['at'], [[146.52], [850.0], [865.0], [927.5], [905.0], [446.0]]); self.assertEqual(s['scan memories']['over'][:5], [850.0, 865.0, 927.5, 905.0, 446.0])

    def test_filter_and_cut(self): self.assertEqual(self.see['filter']['voltage'], (True, 3)); self.assertEqual(self.see['cut']['after'], 850.0); self.assertTrue(self.see['cut']['places'])


def full_scope(part):
    """The band scope with memories (mods/scopewindow.py): which ones it shows, where the mark is, what a finger opens, on both receivers."""
    import io, release
    from PIL import Image
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.RADIO, '1'
    from probe import steps
    from radio import Radio
    count = {'few': 8, 'exact': 21}.get(part.split()[0], 60); f = lambda n: round(144 + .2 * (n - 1), 4); e = bytearray(named(0xA1)); see = {'views': [], 'right': [], 'mark': []}; heard = [n for n in (1, 3, 8, 21, 31, 52, 60) if n <= count]
    for n in range(120): e[0x800 + 16 * n] = 0x81 if n < count else 0; e[0x802 + 16 * n:0x805 + 16 * n] = bytes.fromhex(f'{round(f(n + 1) * 100):06d}')
    r = Radio(eeprom=bytes(e), cold=True); r.run_ms(9000); p = r.main.peek; r.main.rf.set([dict(mhz=f(n), level=8, sound='tone') for n in heard])
    if part.endswith('B'): steps(r, 'k10 w800')
    b = lambda: 16 if p(0x809EFD, 1)[0] & 64 else 0; now = lambda: int.from_bytes(p(0x80A238 + 5 * b(), 2), 'big') + 1
    def go(n):
        for _ in range(90):
            if now() == n: break
            steps(r, f'n0,{1 if n > now() else -1} w60')
        steps(r, 'w800'); m = p(0x8070CC, 62); wide = m[61] == 2; lo, w, pitch, x0 = (20, 21, 15, 2) if wide else (25, 11, 29, 0); first, last = (now() - 30 + x for x in p(0x800ABC + b(), 2)); red = Image.open(io.BytesIO(r.sub.lcd.png())).convert('RGB')
        see['views'].append((now(), first, last)); see['right'].append([first + i for i in range(w) if m[lo + i] > 3] == [n for n in heard if first <= n <= last])
        see['mark'].append([x for x in range(320) if red.getpixel((x, 157)) == (255, 0, 0)] == [x0 + pitch * (now() - first) + (7 if wide else 14) + i for i in (-1, 0, 1)])
    steps(r, 'k12 w800 k4 w1200'); beside = p(0x80A29E, 40)
    if part == 'narrow': b0 = 0x809F09; r.main.poke(b0, bytes([p(b0, 1)[0] ^ 32])); r.main.poke(0x809EF9, bytes([p(0x809EF9, 1)[0] ^ 32]))
    if part in ('ends A', 'ends B'): [go(n) for n in (2, 1, 11, 12, 60, 50, 49)]
    if part in ('few', 'exact'): [go(n) for n in (2, 1, count)]
    if part == 'narrow': [go(n) for n in (2, 1, 6, 7, 60, 54)]
    if part == 'both': go(1); steps(r, 'k10 w800 k12 w800'); go(59); steps(r, 'k10 w900'); go(2); steps(r, 'k10 w900'); go(60)
    if part == 'activity':                               # its rows travel in the same bytes
        text = lambda: sum(sum(x) > 200 for x in Image.open(io.BytesIO(r.sub.lcd.png())).convert('RGB').crop((0, 152, 320, 236)).getdata()); go(2)
        steps(r, 'h9 w1500'); see['nothing heard'] = text(); steps(r, 'n0,1 w4000'); see['a row'] = text(); see['row byte'] = p(0x8070CC, 1)[0] >> 4; steps(r, 'h9 w1500'); go(2)
    if part == 'cut':
        go(60); c = r.cut(); r = Radio(eeprom=bytes(c), cold=True); p = r.main.peek; r.run_ms(10500); r.main.rf.set([dict(mhz=f(n), level=8, sound='tone') for n in heard]); steps(r, 'w800'); go(59)
    if part == 'finger':
        opened = lambda: next(n for n in range(1, count + 1) if p(0x8009E0 + b(), 5)[2:4] == bytes.fromhex(f'{round(f(n) * 100):06d}')[1:]); see['opened'] = []
        for n, bar in (1, 3), (1, 21), (60, 52): go(n); first = see['views'][-1][1]; steps(r, f't{9 + 15 * (bar - first)},200 w900'); see['opened'].append(opened()); steps(r, 't159,200 w900')
    see['beside'] = p(0x80A29E, 40) == beside; see['faults'] = r.resets, r.sub.cpu.undef()[0], r.main.cpu.undef()[0]; return see


FULL_PARTS = 'ends A', 'ends B', 'few', 'exact', 'narrow', 'both', 'cut', 'finger', 'activity'


class FullScope510D(unittest.TestCase):
    """The band scope with memories fills its picture.  Alone: sh r.sh test_radio.py FullScope510D"""
    @classmethod
    def setUpClass(cls):
        with ProcessPoolExecutor(8) as p: cls.see = dict(zip(FULL_PARTS, p.map(full_scope, FULL_PARTS)))

    def test_full_at_both_ends(self):
        for k in 'ends A', 'ends B', 'both', 'cut', 'exact', 'few', 'narrow', 'finger':
            n, half = {'few': 8, 'exact': 21}.get(k, 60), 5 if k == 'narrow' else 10
            for now, first, last in self.see[k]['views']: a = max(1, min(now - half, n - 2 * half)); self.assertEqual((first, last), (a, min(n, a + 2 * half)), (k, now))
        self.assertEqual([v[0] for v in self.see['ends A']['views']], [2, 1, 11, 12, 60, 50, 49]); self.assertEqual([v[0] for v in self.see['ends B']['views']], [2, 1, 11, 12, 60, 50, 49])

    def test_bars_and_mark(self):
        for k, v in self.see.items(): self.assertTrue(v['views'] and all(v['right']) and all(v['mark']), (k, v))

    def test_activity_view(self): a = self.see['activity']; self.assertTrue(a['nothing heard'] > 100 and a['a row'] > 100 and a['nothing heard'] != a['a row'] and a['row byte'] == 5, a)

    def test_finger(self): self.assertEqual(self.see['finger']['opened'], [3, 21, 52])

    def test_nothing_else_touched(self): self.assertEqual({k: (v['beside'], v['faults']) for k, v in self.see.items()}, dict.fromkeys(FULL_PARTS, (True, (0, 0, 0))))


class Faults510D(unittest.TestCase):
    """What was met on the real radio on 2026-12-26, and the transmit range.  Alone: sh r.sh test_radio.py Faults510D"""
    @classmethod
    def setUpClass(cls):
        jobs = [(w, g, f) for w, g in ((True, 1), (True, 3), (False, 1)) for f in RANGE]
        with ProcessPoolExecutor(8) as ex: a, b = ex.map(held_call, CALLS_HELD), ex.map(transmits, jobs); cls.held = dict(zip(CALLS_HELD, a)); cls.range = {}; [cls.range.setdefault(j[:2], []).extend(x) for j, x in zip(jobs, b)]

    def test_glyph_chosen(self):
        """Met on the radio, 2026-12-26: the picture did not show while choosing, and the first glyph went on being sent until the next start."""
        ok = {'unchanged': True, 'chosen': True, 'again': True, 'twice': True, 'OFF': (True, True), 'menu open': True, 'after a cut': ((0, 0, 0), True), 'and then': True, 'faults': (0, 0, 0)}
        with ProcessPoolExecutor(3) as ex: p, *both = ex.map(glyphs_chosen, ('pictures', 'upper', 'lower'))
        self.assertEqual(p, {'wrong': [], 'another item': (True, True), 'faults': (0, 0, 0)}); self.assertEqual(both, [ok, ok])

    def test_callsign_stays(self):
        for k, (s, shown, faults) in self.held.items():
            during, after = s.split('|'); self.assertEqual((during, shown, faults), ('C' * 36, True, (0, 0, 0)), k)
            if k != 'gaps': self.assertRegex(after, '^C{1,10}n+$', k)      # then the name again, and no callsign for the next station

    def test_transmit_range(self):
        inside = [137.0, 150.0, 174.0, 400.0, 446.0, 462.5, 480.0]
        self.assertEqual(self.range, {(True, 1): inside, (True, 3): inside, (False, 1): [446.0]})


class MainScreen510D(unittest.TestCase):
    """Alone: sh r.sh test_radio.py MainScreen510D"""
    @classmethod
    def setUpClass(cls):
        with ProcessPoolExecutor(5) as ex: cls.keys, cls.heard, more, cls.cuts, cls.names = ex.map(mainscreen, ('keys', 'calls', 'more calls', 'cuts', 'menu 21'))
        cls.heard = {**more, **cls.heard, 'wrong': cls.heard['wrong'] + more['wrong'], 'faults': tuple(map(sum, zip(cls.heard['faults'], more['faults'])))}

    def test_keys_and_knobs(self): self.assertEqual(self.keys, {'wrong': [], 'red': True, 'after transmitting': True, 'A/B twice': True, 'faults': (0, 0, 0)})

    def test_name_size(self): self.assertEqual(self.names, {'frequency large': True, 'chosen': (0xA1, True), 'after a cut': True, 'faults': (0, 0, 0)})

    def test_calls(self): self.assertEqual(self.heard, {'wrong': [], **{f'after {c}': True for c in ('K9ZZZ GHOST', 'W1ABC/MM DEADAIR', 'KD9ABC-10 UFO', 'K9ZZZ None')}, 'faults': (0, 0, 0)})

    def test_supply_cuts(self): self.assertEqual(self.cuts, {'kept': [True] * 3, 'level': 320, 'just changed': True, 'dead at once': True, 'mid-save': (True, True, []), 300: True, 900: True, 2000: True, 5000: True})

    def test_switched_off_changes_nothing(self):
        import release
        rom = (ROOT / 'firmware/sub.bin').read_bytes(); self.assertEqual(looks.runs(release.WITH_GLYPHS + ','), looks.runs(release.WITH_GLYPHS)); self.assertEqual(looks.main_runs(release.NEW_SCREEN), looks.main_runs(release.WITH_GLYPHS))
        for look in (',' * 18 + '1', release.NEW_SCREEN): looks.apply(rom, looks.runs(look))


SCREENS = {     # mods/skin.py: keys and touches over the restyled pages
    'function list': 'k1 w900 t240,60 w700 t240,60 w700 k1 w500 n3,1 w300 n3,1 w300 k1 w500 n3,1 w400 k1 w900 k9 w600', 'its pages': 'k1 w700 t160,222 w700 t80,60 w700 t160,222 w700 t240,100 w700 k9 w500 k1 w700 h1 w700 k9 w600',
    'keypad': 'k1 w900 t80,18 w900 t32,85 w300 t224,85 w300 t288,85 w300 t96,130 w300 t288,170 w300 t160,130 w300 t288,130 w300 t288,130 w1500', 'memory list': 'h12 w1200 n3,-1 w300 k1 w800 n3,1 w300 k1 w1200 k9 w600',
    'touch in it': 'h12 w1200 t160,109 w900 t160,29 w900 k9 w700', 'band skip': 'h5 w900 t60,135 w500 t250,177 w500 t250,177 w500 k9 w800', 'DG-ID': 'h11 w900 k1 w500 n3,1 w300 n3,1 w300 k1 w600 k9 w800', 'letters': 'h12 w900 k1 w600 h1 w900 t60,100 w300 t100,150 w300 k9 w900',
    'GM': 'k11 w900 k1 w900 n0,1 w500 k9 w900'}


def screens(look):
    """what the radio is left with after each of SCREENS, and the colours seen on the way"""
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'], os.environ['RXC_ACCEL'] = look, '1', '0'
    from radio import Radio
    from probe import steps
    r = Radio(eeprom=named(0xA1), cold=True); r.run_ms(10500); kids, out = {}, {}
    for k, v in SCREENS.items():
        a, b = os.pipe(); kids[k] = a
        if os.fork() == 0:
            try:
                r_ = r; steps(r_, v.split(' ', 2)[0] + ' w1200'); seen = bytes(r_.sub.lcd.fb); steps(r_, ' '.join(v.split(' ')[1:]) + ' w1500'); m = r_.sub.peek(0x5BFBC, 212)
                os.write(b, json.dumps([m[:3].hex(), m[159:194].hex(), m[180:200].hex(), r_.main.rf.freq(1), r_.main.rf.freq(2), hashlib.md5(r_.main_do('bytes(m.eeprom.mem)')).hexdigest(), sum(seen[i:i + 2] == b'\x3f\x63' for i in range(0, len(seen), 2)), r_.sub.cpu.undef()[0], r_.main.cpu.undef()[0], r_.resets]).encode())
            finally: os._exit(0)
        os.close(b)
        if len(kids) % 4 == 0 or k == list(SCREENS)[-1]:
            for q in [q for q in kids if q not in out]: out[q] = json.loads(b''.join(iter(lambda: os.read(kids[q], 65536), b'')) or 'null'); os.close(kids[q])
    return out


def pmg(part):
    """The PMG page (mods/pmg.py, mods/skin.py) with five channels.  Parts: 'take out', 'touch', 'full', 'stays', 'follows', 'menu', 'cut'."""
    import release
    os.environ['FTM_LOOK'], os.environ['RXC_FAST'] = release.SCREENS, '1'
    from radio import Radio
    from probe import steps
    e, M = bytearray(named(0xA1)), (145.5, 146.525, 446.0, 147.375, 433.5)
    for i, f in enumerate(M):                            # as Yaesu stores them
        k = round(f * 1000); e[0x5600 + 16 * i:0x5610 + 16 * i] = bytes([0x81, 0xC1 if f < 200 else 0, k // 100000 | (k % 10 == 5) << 7, k // 1000 % 100 // 10 << 4 | k // 1000 % 10, k // 100 % 10 << 4 | k // 10 % 10]) + bytes.fromhex('040000000c000f000c0000')
    r = Radio(eeprom=bytes(e), cold=True); r.run_ms(10500); m, see = r.main, {}
    go = lambda q: steps(r, q); peek = lambda a, n=1: bytes(m.peek(a, n)); page = lambda: peek(0x8070C4, 3).hex(); state = lambda: tuple(peek(0x8070C7, 4)); asks = lambda: peek(0x809E71)[0] >> 6 & 1 and peek(0x809C20)[0] == 200
    store = lambda: [peek(0x8008D8 + 16 * i, 5).hex() for i in range(5) if peek(0x8008D8 + 16 * i)[0] & 128]; call = lambda *f: m.rf.set([dict(mhz=q, level=l, sound='voice') for q, l in f])      # state: how many, the chosen one, follows, transmits
    keys = {str((i + 1) % 10): (32 + 64 * (i % 5), 85 + 45 * (i // 5)) for i in range(10)}; tune = lambda d: go('k1 w900 t32,20 w900 ' + ' '.join('t%d,%d w250' % keys[c] for c in d) + ' w1200')
    go('k13 w1500'); see['page'] = page(), state(); full = store()
    if part == 'take out':
        go('h13 w900'); see['asked'] = asks(), store() == full; go('k14 w900'); see['DIAL is cancel'] = asks(), store() == full; go('h13 w900 k9 w900'); see['back is cancel'] = asks(), store() == full, page()
        go('h13 w900 n0,-1 w300 k14 w1500'); see['taken out'] = asks(), store() == full[1:], state()[0]
    if part == 'touch':
        go('t160,220 w600'); see['row 5'] = state(); go('t160,12 w600'); see['strip'] = state(), page(); go('h13 w900 t10,100 w500'); see['beside'] = bool(asks()); go('t220,160 w900'); see['cancel'] = bool(asks()), store() == full, state()[1]
        go('h13 w900 t100,160 w1500'); see['take out'] = bool(asks()), store() == full[:4]
    if part == 'full':
        go('k13 w900'); tune('147000'); go('h13 w900'); see['asked'] = bool(asks()), store() == full; go('k9 w900'); see['cancel'] = bool(asks()), store() == full; go('h13 w900 n0,-1 w300 k14 w1800'); see['replaced'] = store()[:4] == full[1:], len(store()), page()
    if part in ('stays', 'follows'):
        if part == 'follows': go('h14 w1500')
        call((446.0, 7)); r.run_ms(3000); see['call'] = state(), peek(0x80715B)[0]; e = r.main_do('bytes(m.eeprom.mem)'); call((433.5, 1)); r.run_ms(2500); see['weak call'] = state(), peek(0x80715B)[0]
        see['nothing stored for a call'] = e == r.main_do('bytes(m.eeprom.mem)'); r.panel.key(15); r.run_ms(800); see['PTT'] = state(); r.panel.key(15, False); r.run_ms(500)
    if part == 'cut':
        go('n0,1 w400 n0,1 w1000'); a = state(); r2 = Radio(eeprom=r.cut(0), cold=True); r2.run_ms(11500); see['channel'] = a == tuple(r2.main.peek(0x8070C7, 4)), a[1]
        r2.panel.key(14); r2.run_ms(1300); r2.panel.key(14, False); e = r2.cut(0); r2 = Radio(eeprom=e, cold=True); r2.run_ms(11500); see['mode'] = r2.main.peek(0x8070C7, 4)[2]; see['faults 2'] = r2.sub.cpu.undef()[0], r2.main.cpu.undef()[0]
    if part == 'menu':
        go('k13 w900 h1 w900'); m.poke(0x809ABA, bytes([19]))
        for _ in range(8):
            if peek(0x809ABA)[0] == 21 and peek(0x4804)[0] != 21 ^ 0xA5: break
            go('n3,1 w500')
        go('k1 w500 ' + 'n3,1 w250 ' * 4); see['row'] = peek(0x809ABB)[0]; go('k1 w300 n3,1 w300'); see['on'] = peek(0x809F0F)[0] >> 2 & 1, r.main_do('m.eeprom.mem[0xFB]') >> 2 & 1; go('n3,-1 w300'); see['off'] = peek(0x809F0F)[0] >> 2 & 1, r.main_do('m.eeprom.mem[0xFB]') >> 2 & 1
    see['faults'] = r.sub.cpu.undef()[0], m.cpu.undef()[0]
    return see


class Screens510D(unittest.TestCase):
    """Alone: sh r.sh test_radio.py Screens510D"""
    def test_same_radio_behind_the_new_look(self):
        import release
        with ProcessPoolExecutor(2) as ex: new, old = ex.map(screens, (release.SCREENS, release.PLAIN))
        for k in SCREENS:
            with self.subTest(k): self.assertIsNotNone(new[k]); self.assertEqual(new[k][:6] + new[k][7:], old[k][:6] + old[k][7:]); self.assertEqual(new[k][6:], [0, 0, 0, 0])     # nor any of Yaesu's blue
        self.assertTrue(any(v[6] for v in old.values()))

    def test_pmg(self):
        parts = 'take out', 'touch', 'full', 'stays', 'follows', 'menu', 'cut'
        with ProcessPoolExecutor(4) as ex: got = dict(zip(parts, ex.map(pmg, parts)))
        P = 'f12500'; first = {'page': (P, (5, 1, 0, 0)), 'faults': (0, 0)}
        want = {'take out': {'asked': (True, True), 'DIAL is cancel': (0, True), 'back is cancel': (0, True, P), 'taken out': (0, True, 4)},
                'touch': {'row 5': (5, 5, 0, 0), 'strip': ((5, 5, 0, 0), P), 'beside': True, 'cancel': (False, True, 5), 'take out': (False, True)},
                'full': {'asked': (True, True), 'cancel': (False, True), 'replaced': (True, 5, 'f12501')},
                'stays': {'call': ((5, 1, 0, 0), 3), 'weak call': ((5, 1, 0, 0), 5), 'nothing stored for a call': True, 'PTT': (5, 1, 0, 1)},
                'follows': {'call': ((5, 3, 1, 0), 3), 'weak call': ((5, 5, 1, 0), 5), 'nothing stored for a call': True, 'PTT': (5, 5, 1, 1)},
                'menu': {'row': 3, 'on': (1, 1), 'off': (0, 0)}, 'cut': {'channel': (True, 3), 'mode': 1, 'faults 2': (0, 0)}}
        for k in parts:
            with self.subTest(k): self.assertEqual(got[k], first | want[k])

    def test_no_new_bytes_in_the_gap(self):
        import release
        rom = (ROOT / 'firmware/sub.bin').read_bytes()
        for look in (release.NEW_SCREEN + ',,,1', release.SCREENS, release.LEVELER + ',1,1'): release.kept(rom, looks.runs(look))
        self.assertEqual(looks.runs(release.PLAIN + ','), looks.runs(release.PLAIN))


if __name__ == '__main__':
    unittest.main()
