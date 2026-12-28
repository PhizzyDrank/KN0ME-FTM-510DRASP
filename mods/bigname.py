"""Large memory names, from the FTX-1: a named channel shows its name where the frequency stands and the frequency, small, where the name stood.

Switched in the radio: MEMORY LIST MODE (menu 21) has OFF, ON, OFF + BIG NAME and ON + BIG NAME; the first two are Yaesu's.  The choice is kept in EEPROM 0xB2, a byte
Yaesu leaves alone but saves with the frequencies at switch-off and when the supply is lost.  Up to 14 characters in Yaesu's own 20x38 letters, 15 and 16 in the 13x28
ones; in the colour of FREQUENCY COLOR when mods/freqmenu.py is there too.  Channels without a name, and the split and grey ones, stay as they were.
While a C4FM caller's callsign stands in the frequency's place it stays there, with the name small above it, as in Yaesu's (until 2026-12-26 the large name covered it)."""
import struct
from c4fm import MAIN, turned, u32
import cc, freqmenu, room
SUB = 0xFFC00000
LABELS, BODY, IN_GAP, NAMES_ROOM = 0xFFF62900, 0xFFF62A00, 0xFFF8E000, 1200
CALL, CALL_END = 0xFFE85860, 0xFFE858E0                  # the end of the picture mods/scopemenu.py and mods/level.py lie in, which nothing in the program shows
STEP_AT, LABEL_AT, DIGITS, NAME, REDRAW = 0xFFE960D0, 0xFFED8FDE, 0xFFF55AC8, 0xFFF5777A, (1 << 32) - 1097388 + 4 * 15
TEXT = ('OFF', 'ON', 'OFF + BIG NAME', 'ON + BIG NAME')


def main_runs(rom, lines=False):
    """lines: our setting has a line of its own (mods/helptext.py)"""
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n)); text = b''.join(bytes([len(t)]) + t.ljust(16).encode('utf-16-be') for t in TEXT) if not lines else b''.join(bytes([len(t)]) + (t.ljust(15) + (' ' if i < 2 else '\x01')).encode('utf-16-be') for i, t in enumerate(('OFF', 'ON', 'OFF', 'ON')))
    code, at = cc.build('bigname_body', BODY, True, {'old_step': 0xFFF29555, 'show': 0xFFEDB8E5, 'labels': LABELS}, {'OWN_LINES': 1} if lines else {})
    assert set(rom[LABELS - MAIN:BODY + 512 - MAIN]) == {255} and len(code) <= 512 and rom[STEP_AT - MAIN:STEP_AT - MAIN + 4] == bytes.fromhex('fff29555')
    return [(LABELS, b'\xff' * len(text), text), turned(rom, BODY, code), (STEP_AT, bytes.fromhex('fff29555'), at['step'].to_bytes(4, 'big')),
            turned(rom, LABEL_AT, b'\x04' + (at['labelled'] - LABEL_AT & 0xFFFFFF).to_bytes(3, 'little'))]


def sub_runs(rom, coloured, glyphs=False):
    """glyphs: with mods/glyphmenu.py the code is another, and the gap must stay as it is on the radio (mods/release.py): then it stands behind the glyphs' code"""
    PANEL = room.CODE[1] - NAMES_ROOM & ~7 if glyphs else IN_GAP; at = lambda a, n: rom[a - SUB:a - SUB + n]; assert at(DIGITS, 3) == bytes.fromhex('7100d0') and at(NAME, 3) == bytes.fromhex('7100ec')
    code, s = cc.build('bigname_panel', PANEL, False, {'clear': 0xFFF4F3C7, 'letter': 0xFFF58C62, 'blit': 0xFFF4F48F, 'digits_on': DIGITS + 5, 'name_on': NAME + 5, 'only_name': 0xFFF495B7, 'name_and_digits': 0xFFF491AF,
                                                       'stops': freqmenu.STOPS, 'count': freqmenu.STOPS - 1}, {'TINT': int(bool(coloured)), **({'GLYPHS': 1} if glyphs else {})})
    jump = lambda a, to: (a, at(a, 5), b'\x04' + (to - a & 0xFFFFFF).to_bytes(3, 'little') + b'\x03')
    if glyphs: room.check(rom, PANEL, len(code))
    call, c = cc.build('bigname_call', CALL, False, {'big_name': s['name'], 'old_name': s['old_name']}); assert CALL + len(call) <= CALL_END and struct.pack('<I', 0xFFF02580) not in rom
    return [(PANEL, at(PANEL, len(code)), code), (CALL, at(CALL, len(call)), call), jump(DIGITS, s['digits']), jump(NAME, c['call']), (REDRAW, (0xFFF495B7).to_bytes(4, 'little'), s['changed'].to_bytes(4, 'little'))]
