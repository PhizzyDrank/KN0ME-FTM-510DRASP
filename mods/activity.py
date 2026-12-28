"""The activity view: the last four transmissions heard on this frequency, in the lower half of the band scope screen.  Each has the caller's sign (C4FM), or FM, AM or C4FM, and how
strong it was from beginning to end; the one being heard is amber and grows.

Two ways to it, the same switch: hold DISP on the main screen (again: back to what was there; Yaesu does nothing then), or ACTIVITY VIEW in the setup menu, a line of its own behind
Yaesu's item 5.  It is kept in EEPROM 0xC6 (mods/c/own.h); that the scope screen is open Yaesu keeps himself.  When the scope key or GM closes that, the view is off.

The body keeps the list (mods/c/activity_body.c), so it goes on in every menu: 16 transmissions of both receivers, each with its frequency; the four newest of the frequency that is
tuned are shown.  A bar is two seconds; a row that is full is drawn together to half its length.  A gap of a second is no new transmission.  It is in RAM only.
It goes to the panel in the place of the scope's 61 levels (mods/c/activity.h), which mods/c/activity_panel.c draws.

Needs mods/scopemenu.py (the byte to the panel), mods/mainscreen.py (its letters) and the menu in plain words (mods/helptext.py: a line of its own)."""
import struct
import cc, room
from c4fm import MAIN, turned
SUB = 0xFFC00000
LABELS, BODY, BODY_END = 0xFFF6C200, 0xFFF6C280, 0xFFF6CC00
TEXT, PANEL_END = room.ACTIVITY
WORDS = b''.join(w.ljust(5, b'\0') for w in (b'FM', b'AM', b'C4FM')) + b'NOTHING HEARD YET\0'      # in the order of mods/c/activity.h
PANEL, PAINT = TEXT + len(WORDS) + 7 & ~7, 0xFFF458CB     # Yaesu's painter of the scope
WORK, WORK_ON = 0xFFF166AC, 0xFFEE3AB0                   # in Yaesu's main loop: his work on the keys
LEVELS, NEXT = 0xFFEC8D10, 0xFFF208E2                    # where he has just put the scope's levels into the message
SIGNS = {'upper': 0xFFED42B2, 'lower': 0xFFED4586}       # his routines that turn a caller's sign into the panel's codes
KEY, HELD = 0xFFEE58A0, 0xFFF19614                       # what he does when a key was pressed; his flag for a key that is held
STEP_AT, STEP, LABEL_AT = 0xFFE96084 + 4 * 3, 0xFFF28A02, 0xFFED8965      # his item 5


def main_runs(rom):
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n)); go = lambda at, to, op=b'\x04': op + (to - at & 0xFFFFFF).to_bytes(3, 'little'); call = b'\x05'
    text = b''.join(bytes([len(t)]) + (t.ljust(15) + '\x01').encode('utf-16-be') for t in ('OFF', 'ON'))      # the character 1: a line of ours (mods/c/help_panel.c)
    code, s = cc.build('activity_body', BODY, True, {'old_work': WORK_ON, 'key': KEY, 'next': NEXT, 'changed': 0xFFF315D3, 'old_step': STEP, 'show': 0xFFEDB8E5, 'labels': LABELS} | {f'{k}_on': a + 8 for k, a in SIGNS.items()})
    assert set(rom[LABELS - MAIN:BODY_END - MAIN]) == {255} and LABELS + len(text) <= BODY and BODY + len(code) <= BODY_END, len(code)
    for a, b in ((WORK, go(WORK, WORK_ON, call)), (LEVELS, go(LEVELS, NEXT, call)), (HELD, bytes.fromhex('f263f98f')), (LABEL_AT, bytes.fromhex('a809397e2f')), *((a, bytes.fromhex('7ea6fb62ac048000')) for a in SIGNS.values())): assert peek(a, len(b)) == b, (hex(a), peek(a, 8).hex())
    assert rom[STEP_AT - MAIN:STEP_AT - MAIN + 4] == struct.pack('>I', STEP)
    return [(LABELS, b'\xff' * len(text), text), turned(rom, BODY, code), (STEP_AT, struct.pack('>I', STEP), struct.pack('>I', s['step'])), turned(rom, LABEL_AT, go(LABEL_AT, s['labelled']))] + \
        [turned(rom, a, go(a, s[f], call)) for a, f in ((WORK, 'work'), (LEVELS, 'levels'), (HELD, 'held'))] + [turned(rom, a, go(a, s[k])) for k, a in SIGNS.items()]


def sub_runs(rom, letters):
    """rom: Yaesu's.  letters: where mods/mainscreen.py has put them"""
    code, s = cc.build('activity_panel', PANEL, False, {'letters': letters, 'text_code': 0xFFC0190B, 'kinds': TEXT, 'empty': TEXT + 15, 'paint_on': PAINT + 4}); at = lambda a, n: rom[a - SUB:a - SUB + n]
    assert PANEL + len(code) <= PANEL_END and at(PAINT, 4) == bytes.fromhex('720070ff'), len(code); room.check(rom, TEXT, PANEL + len(code) - TEXT)
    return [(a, at(a, len(d)), d) for a, d in ((TEXT, WORDS), (PANEL, code), (PAINT, b'\x04' + (s['paint'] - PAINT & 0xFFFFFF).to_bytes(3, 'little')))]
