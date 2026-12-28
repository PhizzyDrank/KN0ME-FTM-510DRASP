"""PMG as one list (2026-12-26): five rows with name, frequency, mode and level; TX and RX stand where PTT sends and what is heard.  Part of SCREENS.

  Body, here            names and modes for the panel, the questions before a channel is taken out or replaced, DIAL's mode and channel saved at once, the rows' touch, the menu's row TX FOLLOWS
  Panel, mods/skin.py   the page and the questions' box

Everything else about PMG stays Yaesu's: his keys, his list, his scanning, his settings."""
import struct
import cc
from c4fm import turned
MAIN = 0xFFE80000
CODE = 0xFFF6D000, 0xFFF6E000                            # blank in Yaesu's image
ROUND, REMOVE, ADD, POPUP, TOGGLE = 0xFFEE3AB0, 0xFFEF8316, 0xFFEF850E, 0xFFEC85CE, 0xFFEF47B9      # his routines for a round of the main loop, taking a channel out, finding the place for one; behind his filling in of a pop-up, and his change of the mode
SAID = CODE[1] - 48                                      # the menu row's words
PAGES, TURNS, ROWS = 0xFFED6CCE, 0xFFF29671, 0xFFF2964A      # the menu: a page has been put together; the knob in item 22 while a value is being changed, and from row to row
# touch: a row of 29 bytes for each page, from the 15th on a group for each of 15 places; for place and group the key's number and its rectangle (254: no more)
PAGE, NUMBERS, RECTS, SHAPES = 0xFFE82756, 0xFFE8F10F, 0xFFE8F3DF, 0xFFE943A8
FREE = 20                                                # a group that no page has in the first place
MESSAGES = {93: 'TX FOLLOWS', 94: 'TX STAYS'}      # holding DIAL; Yaesu: AUTO MODE, MANUAL MODE


def main_runs(rom):
    """rom: MAIN with our other changes in it"""
    import plainwords
    peek = lambda a, n: rom[a - MAIN:a - MAIN + n]
    rows = [bytes([0]) + plainwords.coded('TX FOLLOWS'.ljust(12) + v.center(9)) for v in ('OFF', 'CALLS')]; assert {len(t) for t in rows} == {22} and set(peek(SAID, 44)) == {255}
    code, s = cc.build('pmg_body', CODE[0], True, {'said': SAID, 'turns_on': TURNS + 4, 'turns_end': 0xFFF296E7, 'read': 0xFFEB3968, 'changed': 0xFFEB4A11, 'beep': 0xFFF17BC3, 'turned': 0xFFF20407, 'round_on': ROUND + 8, 'remove_on': REMOVE + 4, 'add_on': ADD + 8}); assert CODE[0] + len(code) <= SAID, len(code)
    assert set(peek(CODE[0], len(code) + 3 & ~3)) == {255}; out = [turned(rom, CODE[0], code), (SAID, b'\xff' * 44, b''.join(rows))]

    def go(a, old, to, op=4):                            # op 4: bra.a, 5: bsr.a
        old = bytes.fromhex(old); assert bytes(rom[(a + i ^ 3) - MAIN] for i in range(len(old))) == old, hex(a); out.append(turned(rom, a, bytes([op]) + (s[to] - a & 0xFFFFFF).to_bytes(3, 'little') + b'\x03' * (len(old) - 4)))
    go(ROUND, '6040fbe2b39a8000', 'rounds'); go(REMOVE, '7ea66080', 'removing'); go(ADD, '60c0fbe2d8088000', 'adding'); go(POPUP, '5a6e242c', 'popups', 5); go(TOGGLE, 'fa644b9700', 'toggled', 5); go(PAGES, '5a6ef629', 'pages', 5); go(TURNS, '5a6e779a', 'turns')
    out.append(turned(rom, ROWS, b'\x61\x21'))         # the knob goes on to the fourth row

    def data(a, old, new): assert peek(a, len(old)) == old, (hex(a), peek(a, len(old)).hex()); out.append((a, old, new))
    data(PAGE + 14, bytes((1, 6, 6, 6, 6, 6, 2, 2, 1)), bytes((FREE, 6, 6, 6, 6, 6, 0, 0, 0)))      # the rows only
    data(NUMBERS + FREE, b'\xfe', b'\x98'); data(RECTS + FREE, peek(RECTS + FREE, 1), b'\x0f')      # the first place must have something: the first row
    for i in range(5): data(SHAPES + 8 * (15 + i), struct.pack('>4H', 64 * i + 4, 64 * i + 60, 160, 230), struct.pack('>4H', 0, 319, 28 + 42 * i, 69 + 42 * i))
    return out + [plainwords.box(rom, plainwords.POPUP + plainwords.BOX * i, t) for i, t in MESSAGES.items()]
