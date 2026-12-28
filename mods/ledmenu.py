"""The light above the dial in colours of your choice: seven lines of our own in the setup menu, behind TOP OF COMPASS in DISPLAY.

Yaesu's is a "mode indicator" (manual, page 24): blue for VFO and M-GRP, green for M-ALL, red for M-AIR, M-VHF, M-UHF and OTHER, orange for PMG.  It is three lights, each on or off (panel pins
PC1 green, P82 blue, P80 red, set at 0xFFF2DE4C from byte 0xE163), so there are seven colours and dark; that the pins are those colours follows from the manual's table, and the four mixed ones
have not been seen on a radio.  Each of his five situations can have any of them, and receiving and transmitting, which he does not show there, can have one too.
While a line is chosen in the menu the light itself shows its colour.  mods/c/led_body.c; needs the menu in plain words (mods/helptext.py)."""
import cc, menuwords
from c4fm import MAIN, turned
COLOURS = 'OFF', 'GREEN', 'BLUE', 'CYAN', 'RED', 'ORANGE', 'PURPLE', 'WHITE'      # by number: 1 green, 2 blue, 4 red
FIELDS = 'VFO', 'ALL', 'BANDS', 'GROUP', 'PMG', 'HEARING', 'SENDING'
YAESU = 2, 1, 4, 2, 5, 0, 0
ITEM, LABELS, BODY, END, STORES = 6, 0xFFF7A000, 0xFFF7A200, 0xFFF7A600, (0xFFEC80D4, 0xFFEC8365)      # STORES: receiver A's rule, B's
EEPROM = 0x2B4
STEPS = 0xFFE96084                                       # Yaesu's table of what the knob does with an item, from item 2 on
SHOW = 0xFFED89B1                                        # and where he shows the value of ITEM: mov.l 4[r0], r1; bsr.w 0xFFEDB8E5


def stored(e, new=None):
    """{situation: colour} in the radio's settings memory; new: the same memory with these changed"""
    v = int.from_bytes(e[EEPROM:EEPROM + 3], 'big'); v = 0 if v >> 21 else v; now = {f: (v >> 3 * i & 7) ^ YAESU[i] for i, f in enumerate(FIELDS)}
    if new is None: return {f: COLOURS[c] for f, c in now.items()}
    now |= {f: COLOURS.index(c) for f, c in new.items()}; e = bytearray(e); e[EEPROM:EEPROM + 3] = sum((c ^ YAESU[i]) << 3 * i for i, c in enumerate(now.values())).to_bytes(3, 'big'); return bytes(e)


def step(rom, item): a = STEPS + 4 * (item - 2); return a, bytes(rom[a - MAIN:a - MAIN + 4])


def main_runs(rom):
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n)); assert menuwords.OWN[ITEM] == [f'A{n}' for n in range(8, 15)]
    text = b''.join(bytes([len(t)]) + (t.ljust(14) + (chr(0xE200 + i) if 0 < i < 8 else ' ') + ' ').encode('utf-16-be') for i, t in enumerate((*COLOURS, 'NO CHANGE')))      # the fifteenth, not shown: the number, for the sample (mods/c/help_panel.c)
    code, s = cc.build('led_body', BODY, True, {'changed': 0xFFF315D3, 'show': 0xFFEDB8E5, 'labels': LABELS} | {'old_step': int.from_bytes(step(rom, ITEM)[1], 'big')}, {'LED_ITEM': ITEM})
    assert LABELS + len(text) <= BODY and BODY + len(code) <= END and set(rom[LABELS - MAIN:END - MAIN]) == {255}, len(code); assert all(peek(a, 10) == bytes.fromhex('c90608ae66c906085268') for a in STORES)
    assert peek(SHOW, 5) == bytes.fromhex('a80939322f'), peek(SHOW, 5).hex()
    return [(LABELS, b'\xff' * len(text), text), turned(rom, BODY, code), *(turned(rom, a, b'\x05' + (s['light'] - a & 0xFFFFFF).to_bytes(3, 'little') + b'\x03') for a in STORES),
            (*step(rom, ITEM), s['step'].to_bytes(4, 'big')), turned(rom, SHOW, b'\x05' + (s['labelled'] - SHOW & 0xFFFFFF).to_bytes(3, 'little') + b'\x03')]
