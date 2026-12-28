"""LCD BRIGHTNESS in 11 steps instead of 3, two of them below Yaesu's MIN.  Changes MAIN only.

The backlight is D/A output 1 of the panel processor (0x88042, 12 bits): 64 x level, 0 = brightest, 64 = off.  MAIN sends the level; it takes it from a table by
the stored number (0x80000F, EEPROM 0x28F).  Yaesu's table has seven, 64 61 59 40 40 30 0, but the menu's step (0xFFF2888F) only goes 6, 5, 3: MAX, MID, MIN.
A label is its length and 16 characters.  Here the table has 16 and the step follows two lists.  3, 5 and 6 stay what they were, so a stored choice is the same with and without this.
0 is "off" (the firmware uses it itself); no step leads there.
Until 2026-12-27 there were three darker steps, 1, 2 and 7 (levels 61, 59, 55); on the radio they look like off .  A radio that has one of them stored now gets the darkest, 50."""
from c4fm import Code, turned, MAIN, u32, BEQ, BNE
STEPS = ((8, 50), (9, 45), (3, 40), (10, 35), (5, 30), (11, 25), (12, 20), (13, 15), (14, 10), (15, 5), (6, 0))     # stored number, level
GONE = 1, 2, 7
NAMED = {3: 'MIN', 5: 'MID', 6: 'MAX'}
TABLE_AT, LABEL_AT, STEP, AT = 0xFFEC7757, 0xFFED8824, 0xFFF2888F, 0xFFF60000


def tables():
    order = [n for n, _ in STEPS]; level, text = [64] * 16, ['OFF'] * 16; level[4] = 40; text[4] = 'MIN'
    for i, (n, l) in enumerate(STEPS): level[n] = l; text[n] = f'{i + 1} {NAMED.get(n, "")}'.strip()
    for n in GONE: level[n] = STEPS[0][1]; text[n] = '1'
    down = [order[max(order.index(n) - 1, 0)] if n in order else order[0] for n in range(16)]; up = [order[min(order.index(n) + 1, len(order) - 1)] if n in order else order[0] for n in range(16)]
    down[4], up[4] = 9, 10
    for n in GONE: up[n] = order[1]
    return bytes(level + down + up), b''.join(bytes([len(t)]) + t.ljust(16).encode('utf-16-be') for t in text)


def runs(rom):
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n)); t, text = tables(); data = t + text
    assert set(rom[AT - MAIN:AT - MAIN + len(data)]) == {255}
    assert peek(TABLE_AT, 6) == b'\xfb\xe2' + u32(0xFFE80CB4) and peek(LABEL_AT, 6) == b'\xfb\x12' + u32(0xFFE8318E)
    out = [(AT, b'\xff' * len(data), data), turned(rom, TABLE_AT + 2, u32(AT)), turned(rom, LABEL_AT + 2, u32(AT + 48))]
    a, end, same = STEP + 11, STEP + 0x38, STEP + 0x4A                                       # end: Yaesu's own "store it"; same: nothing to do
    c = Code(a)(peek(a + 4, 2), '64f1', peek(a, 4)).br(BNE, 'down')('711110').L('down')('fbf2', u32(AT + 16), 'fec1f1', '590f03', '47f1')
    c(bytes([BEQ, same - a - len(c.b)]), peek(0xFFEE5937, 2)); c(bytes([0x2E, end - a - len(c.b)])); code = c.done(); assert len(code) <= end - a
    return out + [turned(rom, a, code)]
