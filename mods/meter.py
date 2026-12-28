"""Looks for the bar meter: ten segments of 14x8, each with a picture of its own (Yaesu's code has one white and one red picture).

Four routines draw segments (the first picks the picture itself, three have a white and a red loop).  Each spot computes "picture header" as
a constant; here it becomes table + 15 * segment, in the same number of bytes.  15 is the step the code already uses for the x position."""
import struct
import freqmenu, room
SUB, TABLE = 0xFFC00000, 0xFFDC15F4                     # in a picture that nothing shows (mods/room.py, SMALL); until 2026-12-26 at 0xFFFD7000
WHITE, RED = 0xFFF01A7C, 0xFFF01A70
ONE = 0xFFF54B52
LOOPS = [(0xFFF56E1B, WHITE), (0xFFF56E4D, RED), (0xFFF3FBF1, WHITE), (0xFFF3FC23, RED), (0xFFF5E9E7, WHITE), (0xFFF5EA19, RED)]
GREEN, YELLOW, REDS = (40, 220, 70), (255, 205, 0), (255, 45, 25)


def rgb(c): return (c[0] >> 3) << 11 | (c[1] >> 2) << 5 | c[2] >> 3
def dim(c, f): return tuple(min(255, int(v * f)) for v in c)
def mix(a, b, t): return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def led(n, x, y):
    c = GREEN if n < 5 else YELLOW if n < 7 else REDS
    if x in (0, 13) and y in (0, 7): return (0, 0, 0)
    return mix(c, (255, 255, 255), .55) if y == 1 and 1 < x < 12 else dim(c, .6) if y in (0, 7) or x in (0, 13) else c


def steps(n, x, y):
    return (0, 0, 0) if 7 - y > n * 7 // 9 or x > 11 else REDS if n > 6 else (255, 255, 255)


def glow(n, x, y):
    t = (n * 14 + x) / 140; c = mix((60, 220, 255), (150, 70, 255), t / .7) if t < .7 else mix((255, 60, 170), (255, 40, 20), (t - .7) / .3)
    return dim(c, (.35, .7, 1, 1, 1, 1, .7, .35)[y])


LOOKS = {'LED': led, 'STEPS': steps, 'GLOW': glow}


def runs(rom, name):
    f, out, at = LOOKS[name], [], lambda a, n: rom[a - SUB:a - SUB + n]
    table, pix = b'', b''
    for n in range(10):
        table += struct.pack('<HHIB3x', 14, 8, TABLE + 150 + 224 * n, 0) + b'\xff' * 3
        pix += struct.pack('<112H', *(rgb(f(n, x, y)) for y in range(8) for x in range(14)))
    data = table + pix; old = at(TABLE, len(data)); room.check(rom, TABLE, len(data)); assert TABLE + len(data) < freqmenu.STOPS - 1; out.append((TABLE, old, data))
    t = struct.pack('<I', TABLE)
    old = at(ONE, 23); assert old[:2] == b'\xb3\x81' and struct.pack('<I', WHITE) in old
    # movu.b 14[r0], r1; mul #15, r1; add #table, r1, r1; mov.l r1, 4[r0]; bra.b to the end of the old choice
    new = old[:2] + b'\x63\xf1\x70\x11' + t + b'\xa0\x09\x2e\x0b'; out.append((ONE, old[:len(new)], new))
    for a, h in LOOPS:
        o = at(a, 21); assert o[6:17] == bytes.fromhex('63f14b135f31fb46fffb32') and o[17:] == struct.pack('<I', h), hex(a)
        # movu.b n, r1; mul #15, r1; add #table, r1, r3; movu.w y, r2; movu.w x, r4; add r4, r1; mov.l #-1, r4; nop; nop
        out.append((a, o, o[:2] + b'\x63\xf1\x70\x13' + t + o[2:4] + bytes([o[4], o[5] & 0xF8 | 4]) + b'\x4b\x41' + o[12:15] + b'\x03\x03'))
    return out
