"""VISUALIZER: the received sound as a picture below the frequency, on the page of the SCOPE key, in the place of Yaesu's band scope.  Four of KN0ME-FTX-1's,
under the same names.  A line of the setup menu of its own behind SCOPE SPEED; BAND SCOPE from the factory.

  BARS, LINE   how much there is of low and high sounds, 0.1 to 3.4 kHz
  MIRROR       the same, to both sides of a middle
  WAVE         the sound itself, 19 ms of it, as high as fits

They have the colour of SCOPE COLOR, and follow STYLE as everything does.  Panel: mods/c/visual_panel.c, 35 pictures a second, from the samples mods/level.py keeps, which it therefore needs.
Body: the choice in EEPROM 0x2B2 (mods/c/own.h), its number to the panel with the colour (mods/c/visual.h, body_send.c), the menu line in scope_body.c."""
import math, struct
import cc, room
SUB = 0xFFC00000
NAMES = ['BAND SCOPE', 'BARS', 'LINE', 'MIRROR', 'WAVE']
EEPROM = 0x2B2
SINE, SAMPLE = 0xFFC99BEC, 0xFFC99BEC + 1280             # panel: the table, and behind it where sample() is, for mods/c/help_panel.c
PANEL, END = 0xFFE84000, 0xFFE84F00                      # between the band scope's colours and the leveler
PAINT, LOOP = 0xFFF458CB, 0xFFF394A1                     # Yaesu's painter of the scope, where mods/activity.py jumps away; a call in his main loop, which mods/level.py has taken over


def stored(e, new=None):
    """The choice by name in the radio's settings memory; new: the same memory with this one"""
    if new: e = bytearray(e); e[EEPROM] = 0xA0 | NAMES.index(new); return bytes(e)
    b = e[EEPROM]; return NAMES[b & 15] if b >> 4 == 10 and b & 15 < len(NAMES) else NAMES[0]


def sub_runs(rom, own):
    """rom: with mods/activity.py and mods/level.py in it.  own: Yaesu's"""
    import scopemenu
    at = lambda a, n: rom[a - SUB:a - SUB + n]; to = lambda a: a + int.from_bytes(at(a + 1, 3), 'little', signed=True); go = lambda a, b: at(a, 1) + (b - a & 0xFFFFFF).to_bytes(3, 'little')
    assert at(PAINT, 1) == b'\x04' and at(LOOP, 1) == b'\x05'
    sine = struct.pack('<640h', *(round(8192 * math.sin(math.tau * i / 512)) for i in range(640)))
    code, s = cc.build('visual_panel', PANEL, False, {'sine': SINE, 'shades': scopemenu.SHADES, 'old_paint': to(PAINT), 'old_loop': to(LOOP), 'mark': 0xFFF4EE97}, {'SCOPES': len(scopemenu.NAMES), 'TALL': scopemenu.TALL})
    assert PANEL + len(code) <= END, len(code); table = sine + struct.pack('<I', s['sample']); room.check(own, SINE, len(table))
    for a, d in ((PANEL, code), (SINE, table)): assert at(a, len(d)) == own[a - SUB:a - SUB + len(d)], hex(a)      # nothing else of ours is there
    return [(PANEL, at(PANEL, len(code)), code), (SINE, at(SINE, len(table)), table), (PAINT, at(PAINT, 4), go(PAINT, s['paint'])), (LOOP, at(LOOP, 4), go(LOOP, s['loop']))]
