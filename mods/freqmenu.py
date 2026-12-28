"""FREQUENCY COLOR (menu 3) with 36 choices instead of 3: Yaesu's WHITE, BLUE and RED, 13 plain colours and 20 gradients.  Chosen in the radio itself.

Each receiver has its own.  The menu changes the selected one's and says which: "A: EMBER", "B: NEON" (A is the one on top after the key A/B has been pressed an
even number of times).  The colour goes with its receiver when A/B swaps them, and is dimmed while it is the lower one.

MAIN keeps A's choice where Yaesu's is, at 0x809ED0, EEPROM 0xBC, and B's in 0x809EEA, EEPROM 0xD6, a byte Yaesu leaves alone (mods/c/body_send.c); both are saved with the
frequencies, at switch-off and when the supply is lost.  Until B has been given one it follows A.  0, 1 and 2 stay what they were.  The panel only knows Yaesu's three (two
bits), so the numbers go along in bytes of the message that he leaves 0 (panel 0xE168 selected, 0xE16B the other), and the panel colours the white and the grey digits as it
unpacks them (mods/c/freq_panel.c).  Selected below 3 and other = 0: Yaesu's own pictures."""
import struct
from c4fm import MAIN, turned, u32
import cc
SUB = 0xFFC00000
CALLED, LABEL_AT, LABELS, B_AFTER = 0xFFED0201, 0xFFED8871, 0xFFF62000, 160
SEND, ROOM = 0xFFF63000, 0x4A0                           # B's labels stand 160 places of 33 bytes after A's: 0xFFF634A0
STEP, SHOWN, NATIVE = 0xFFF288DC, 0xFFED8864, (0xFFED0FC2, 0xFFED101E)
STOPS, PAINT, UNPACK = 0xFFDC1F4C, 0xFFDC3578, 0xFFF4F46E      # in pictures that nothing shows (mods/room.py, SMALL); until 2026-12-26 in the gap
OWN = {'WHITE': (255, 255, 255), 'BLUE': (99, 101, 255), 'RED': (255, 0, 0)}       # Yaesu's three as his large digits have them, for all that is not his
PINK = (255, 105, 180)                                    # the FTX-1's PINK is a second red here


def choices():
    """[(name, None or four colours: top, the two halves' inner ends, foot)]"""
    from looks import SOLID, GRADIENT, rgb
    return [('WHITE', None), ('BLUE', None), ('RED', None)] + [(n, (PINK if n == 'PINK' else rgb(v),) * 4) for n, v in SOLID.items() if n not in ('WHITE', 'BLUE')] + list(GRADIENT.items())


def main_runs(rom, lines=False):
    """lines: B's colour has a line of its own (mods/helptext.py); the names then need no letter in front, and B's end with the character 1; before it, not shown, the colour's number for the sample beside the explanation (mods/c/help_panel.c)"""
    names = [n for n, _ in choices()]; peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n))
    text = [b''.join(bytes([len(n) + 3]) + (b + ': ' + n.replace('-', ' ')).ljust(16).encode('utf-16-be') for n in names) for b in 'AB']
    if lines: text = [b''.join(bytes([len(n)]) + (n.replace('-', ' ').ljust(14) + chr(0xE100 + i) + end).encode('utf-16-be') for i, n in enumerate(names)) for end in ' \x01']
    assert {len(t) for t in text} == {33 * len(names)} and 33 * len(names) <= 0x800
    assert peek(LABEL_AT, 6) == b'\xfb\x12' + u32(0xFFE83275) and max(map(len, names)) <= 13 and LABELS + 33 * B_AFTER == SEND + ROOM
    out = []
    for at, t in zip((LABELS, LABELS + 33 * B_AFTER), text): assert set(rom[at - MAIN:at - MAIN + len(t)]) == {255}; out.append((at, b'\xff' * len(t), t))
    return out + [turned(rom, LABEL_AT + 2, u32(LABELS))]


def stored(e, new=None):
    """The two receivers' colours by name in the radio's settings memory; new = (A, B): the same memory with these."""
    names = [n for n, _ in choices()]
    if new: e = bytearray(e); e[0xBC], e[0xD6] = names.index(new[0]), 0x80 | (e[0xD6] & 64 if e[0xD6] & 63 != 63 else 0) | names.index(new[1]); return bytes(e)
    a = e[0xBC] if e[0xBC] < len(names) else 0; b = e[0xD6] & 63 if e[0xD6] & 128 and e[0xD6] & 63 < len(names) else a
    return names[a], names[b]


ROUTE = 0xFFF1D04F                                      # Yaesu's rule for the sound on the voice recorder's input


def send_runs(rom, scope=None, colours=True, glyph=None, level=False, lines=False, activity=False):
    """Our settings to the panel; also used by mods/bigname.py, mods/scopemenu.py (scope: the build's own colour) and mods/level.py."""
    defs = {'COUNT': len(choices()), 'B_LABELS': B_AFTER, **({'COLOURS': 1} if colours else {}), **({'LEVEL': 1} if level else {}), **({'OWN_LINES': 1} if lines else {}), **({'ACTIVITY': 1} if activity else {})}
    if scope is not None: import scopemenu; defs |= {'SCOPES': len(scopemenu.NAMES), 'SCOPE_FIRST': scopemenu.first(scope), 'BLUE': scopemenu.NAMES.index('BLUE')}
    if glyph is not None: import glyphmenu; defs |= {'GLYPHS': len(glyphmenu.CHOICES), 'GLYPH_FIRST': glyphmenu.first(glyph)}      # glyph: the build's own, '' = none
    code, at = cc.build('body_send', SEND, True, {'next': 0xFFF208E2, 'beep_end': 0xFFF17BE1, 'changed': 0xFFF315D3}, defs); peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n))
    assert peek(CALLED, 4) == bytes.fromhex('05e10605') and set(rom[SEND - MAIN:SEND + ROOM - MAIN]) == {255} and len(code) <= ROOM, len(code)
    go = lambda a, f, op=5: turned(rom, a, bytes([op]) + (at[f] - a & 0xFFFFFF).to_bytes(3, 'little'))
    out = [turned(rom, SEND, code), go(CALLED, 'send')]
    if level: assert peek(ROUTE, 6) == bytes.fromhex('fbe2e0098000'), peek(ROUTE, 6).hex(); out.append(go(ROUTE, 'route', 4))
    if colours:
        assert peek(STEP, 4) == bytes.fromhex('7ea66040') and peek(SHOWN, 4) == bytes.fromhex('5ae11a9a') and all(peek(a, 4) == bytes.fromhex('5a6e249a') for a in NATIVE)
        out += [go(STEP, 'step', 4), go(SHOWN, 'shown')] + [go(a, 'native') for a in NATIVE]
    return out


def sub_runs(rom):
    c = choices(); table = b''.join(bytes(v for s in (stops or (OWN[_n],) * 4) for v in s) for _n, stops in c); import room; room.check(rom, STOPS - 1, len(table) + 1); at_ = lambda a, n: rom[a - SUB:a - SUB + n]
    code, at = cc.build('freq_panel', PAINT, False, {'unpack': 0xFFF5F2FC, 'stops': STOPS, 'count': STOPS - 1}); room.check(rom, PAINT, len(code))
    call = b'\x05' + (at['coloured'] - UNPACK & 0xFFFFFF).to_bytes(3, 'little')
    return [(STOPS - 1, at_(STOPS - 1, len(table) + 1), bytes([len(c)]) + table), (PAINT, at_(PAINT, len(code)), code), (UNPACK, bytes.fromhex('058efe00'), call)]
