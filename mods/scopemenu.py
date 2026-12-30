"""SCOPE COLOR: the band scope's colours, chosen in the radio itself.  The eighteen of the FTX-1 (the FTX-1 project: docs/scope-colors.md, freq/scope.c), under the same names and in the same
order; BLUE are Yaesu's own bars here.  Yaesu's yellow bars, which mark the channel in use, stay his.

The choice is kept in five bits that the pictures of the sound had until 2026-12-26 (mods/c/own.h), counted from the build's own colour, so that 0, which most radios hold there, is
that one.  The body sends it along in a byte of the panel's message that Yaesu leaves 0 (mods/c/body_send.c), the panel colours the bars as it draws them (mods/c/scope_panel.c).

SCOPE SPEED (only with the menu in plain words): he measures 61 channels one after the other and gives the receiver 5 ms on each to settle, 0.3 s in all.  FAST gives it 3 ms, FASTEST 2, on the
scope's channels only (mods/c/scope_body.c); NORMAL, from the factory, is his table.  Whether a real receiver settles that fast is not known: too short a wait shows bars too low or beside their
place.  Kept in EEPROM 0xC6 with the activity view (mods/c/own.h)."""
import struct
import cc, visual
from c4fm import MAIN, turned
from scope import LOOKS, TALL, shade
SUB = 0xFFC00000
SHADES, PANEL, END = 0xFFE83200, 0xFFE83E00, 0xFFE84000  # in a picture that nothing in the program shows (header 0xFFF02580)
LABELS, BODY = 0xFFF65000, 0xFFF65500
STEP_AT, LABEL_AT, OLD_BAR = 0xFFE96084 + 4 * 2, 0xFFED88EC, 0xFFF4F443
OLD_BACK, BACK_AT, USED_AT = 0xFFF4F3C7, 0xFFF45971, 0xFFF45A00      # the scope's background, and where he asks whether a bar is the middle one (mods/scopewindow.py)
BARS = 0xFFF45A4F, 0xFFF45AD6, 0xFFF466C6, 0xFFF467E1, 0xFFF4690C, 0xFFF46922, 0xFFF46B8C      # where the painters of the one and of the two scopes draw a bar
SPEEDS = {'NORMAL': 10, 'FAST': 6, 'FASTEST': 4}         # half milliseconds a channel
WAITS, WAIT_AT = 0xFFE87795, 0xFFF0FFBA                  # Yaesu's table by state, 11 bytes, the first five 10; and where he loads its address
FINGER = 0xFFEF4E33                                      # which bar a finger is on
flat = lambda v: (v,) * 9
COLOURS = {'RAINBOW': (0x0029, 0x001A, 0x059E, 0x07FF, 0x0FC3, 0xFFE0, 0xFEE0, 0xFC00, 0xF980), 'BLUE': None, 'LAVENDER': flat(0x633F), 'WHITE': flat(0xFFFF), 'ORANGE': flat(0xFB20),
           'DUSK': (0x6B1F, 0x6ADD, 0x7A9A, 0x8256, 0x91F3, 0xA18F, 0xB12B, 0xC0A7, 0xD042), 'DAWN': (0xD042, 0xC0A7, 0xB12B, 0xA18F, 0x91F3, 0x8257, 0x7A9A, 0x72DD, 0x631F),
           'ORCHID': (0x6AFF, 0x7A7E, 0x8A1D, 0x919C, 0xA15B, 0xA8FA, 0xB09A, 0xB859, 0xC019), 'VIOLET': (0xC019, 0xB859, 0xB09A, 0xA8FA, 0xA13B, 0x919C, 0x821D, 0x7A7E, 0x6ADF),
           'GLACIER': (0xC6BF, 0xB67F, 0xA61F, 0x95BF, 0x7D5F, 0x64FF, 0x4C7F, 0x2BFF, 0x0B7F), 'AURORA': (0x07E3, 0x07E7, 0x07EC, 0x07F1, 0x07F6, 0x07FC, 0x079F, 0x049F, 0x019F),
           'FIRE': (0xFDE0, 0xFD20, 0xFC80, 0xFBC0, 0xFB20, 0xFA60, 0xF9C0, 0xF900, 0xF860), **{k: LOOKS[k] for k in ('NEON', 'DARK', 'TOXIC', 'PLASMA', 'CRIMSON', 'OCEAN')}}
NAMES = list(COLOURS)
OTHERS = [k for k in NAMES if COLOURS[k]]                # what the panel holds shades of
first = lambda scope: NAMES.index(scope or 'BLUE')      # the build's own


def stored(e, new=None, scope=''):
    """The colour by name in the radio's settings memory (mods/c/own.h); new: the same memory with this one.  scope: the build's own"""
    a, b = e[0xA3], e[0xB2]; ours = a & 128 and a & 7 < 5; c = (a & 7 if ours else 0) + 5 * ((b >> 4 & 3 ^ 2) if b & 0xC0 == 0x80 else 0)
    if new is None: return NAMES[((c if c < len(NAMES) else 0) + first(scope)) % len(NAMES)]
    n = (NAMES.index(new) - first(scope)) % len(NAMES); e = bytearray(e); e[0xA3] = (a & 0xF8 if ours else 0xA0) | n % 5; e[0xB2] = ((b if b & 0xC0 == 0x80 else 0xA0) & 0xCF) | (n // 5 ^ 2) << 4; return bytes(e)


def main_runs(rom, scope='', lines=False, visuals=False):
    """lines: our setting has a line of its own (mods/helptext.py); behind a colour's name, not shown, its number for the sample there (mods/c/help_panel.c)"""
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n)); label = lambda t, end=' ', n=None: bytes([n or len(t)]) + (t.ljust(15) + end).encode('utf-16-be')
    text = b''.join([label('WIDE'), label('NARROW')] + [label(n.ljust(14) + chr(0xE100 + i), '\x01', len(n)) for i, n in enumerate(NAMES)] + [label(n, '\x02') for n in SPEEDS] + ([label(n.ljust(14) + chr(0xE300 + i), '\x03', len(n)) for i, n in enumerate(visual.NAMES)] if visuals else []) if lines else [label(w + n) for w in ('WIDE ', 'NARROW ') for n in NAMES])
    his = bytes(rom[WAITS - MAIN:WAITS - MAIN + 11]); assert his[:6] == bytes([10] * 5 + [100]); WAITS_OURS = LABELS + len(text)
    if lines: text += b''.join(bytes([n] * 5) + his[5:] for n in list(SPEEDS.values())[1:])
    code, at = cc.build('scope_body', BODY, True, {**({'finger_on': FINGER + 9} if visuals else {}), 'waits': WAITS_OURS, 'old_step': 0xFFF2891E, 'changed': 0xFFF315D3, 'show': 0xFFEDB8E5, 'labels': LABELS}, {'SCOPES': len(NAMES), 'SCOPE_FIRST': first(scope), **({'OWN_LINES': 1} if lines else {}), **({'VISUAL': 1} if visuals else {})})
    assert LABELS + len(text) <= BODY and set(rom[LABELS - MAIN:BODY + 768 - MAIN]) == {255} and len(code) <= 768 and rom[STEP_AT - MAIN:STEP_AT - MAIN + 4] == bytes.fromhex('fff2891e') and peek(LABEL_AT, 4) == bytes.fromhex('b0816111')
    if visuals: assert peek(FINGER, 9) == bytes.fromhex('7100e8fbe2bc0a8000'), peek(FINGER, 9).hex()
    assert peek(WAIT_AT, 6) == bytes.fromhex('fbe29577e8ff'), peek(WAIT_AT, 6).hex()
    return [(LABELS, b'\xff' * len(text), text), turned(rom, BODY, code), (STEP_AT, bytes.fromhex('fff2891e'), at['step'].to_bytes(4, 'big')), turned(rom, LABEL_AT, b'\x04' + (at['labelled'] - LABEL_AT & 0xFFFFFF).to_bytes(3, 'little'))] + \
        ([turned(rom, WAIT_AT, b'\x05' + (at['wait'] - WAIT_AT & 0xFFFFFF).to_bytes(3, 'little') + b'\x03\x03')] if lines else []) + \
        ([turned(rom, FINGER, b'\x04' + (at['finger'] - FINGER & 0xFFFFFF).to_bytes(3, 'little') + b'\x03' * 5)] if visuals else [])


def sub_runs(rom):
    at = lambda a, n: rom[a - SUB:a - SUB + n]; ramp = lambda k: [shade(COLOURS[k], up) for up in range(TALL + 1)]; order = [k for k in NAMES if k != 'BLUE']
    # the body's number: 1 = BLUE, 2 on the others in their order (mods/c/body_send.c)
    table = b''.join(struct.pack(f'<{TALL + 1}H', *ramp(k)) for k in order)
    code, s = cc.build('scope_panel', PANEL, False, {'shades': SHADES, 'old_bar': OLD_BAR, 'old_back': OLD_BACK}, {'SCOPES': len(NAMES), 'TALL': TALL}); assert SHADES + len(table) <= PANEL and PANEL + len(code) <= END and struct.pack('<I', 0xFFF02580) not in rom
    go = lambda a, to: b'\x05' + (to - a & 0xFFFFFF).to_bytes(3, 'little'); out = [(SHADES, at(SHADES, len(table)), table), (PANEL, at(PANEL, len(code)), code)]
    for a in BARS: assert at(a, 4) == go(a, OLD_BAR), hex(a); out.append((a, at(a, 4), go(a, s['bar'])))
    assert at(BACK_AT, 4) == go(BACK_AT, OLD_BACK) and at(USED_AT, 6).hex() == '59017b75511e'
    out += [(BACK_AT, at(BACK_AT, 4), go(BACK_AT, s['back'])), (USED_AT, at(USED_AT, 6), go(USED_AT, s['used']) + b'\x03\x03')]
    return out
