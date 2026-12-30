"""GLYPH, a menu in the radio: none or one of the 44, for the start-up screen, the top strip and your own C4FM calls.

It is setup menu 127, between SOFTWARE VERSION and FACTORY RESET, in the place of LANGUAGE, which Yaesu has in his tables but skips; so FACTORY RESET, RPT LIST, DG-ID SETUP
and KEYPAD are 128 to 131 now.  Until one is chosen it is the build's own (GLYPH in the look).  Kept in spare bits of two bytes that are ours (mods/c/own.h), saved with the
frequencies at switch-off and when the supply is lost.  The panel gets the number in the byte that also says "large names" (0xE169), bits 1-6.

With the setup menu in plain words (mods/helptext.py) it is a line of its own in TRANSMIT instead, behind TRANSMIT POWER; LANGUAGE's
place is then skipped as Yaesu has it."""
import cc, shapes
from c4fm import MAIN, turned, u32
from glyphs import NAMES, STRIPS, STRIP, LOGO_AT
SUB = 0xFFC00000
CHOICES = ['OFF'] + NAMES
LABELS, BODY = 0xFFF64000, 0xFFF64800
ITEM, POWER = 8, 0xFFED8AAD                              # TRANSMIT POWER; in his routine for its value: mov.l [r6], r14; mov.b 9[r14], 8[r0]
STEP_AT, LABEL_AT, SENT, SENT_OTHER = 0xFFE96084 + 4 * 125, 0xFFEDB808, 0xFFEB1CAC, 0xFFEB1CDF
TALK, TALKING = (0xFFEAA51D, 0xFFEAB2B9), (0xFFEAA52A, 0xFFEAB2C6)      # the last step before command 19 of a voice transmission, and the one after it; for either receiver
START = 0xFFECDB75, 0xFFECDBA9, 0xFFECDD7B, 0xFFECDDAF
SKIPS = 0xFFF281F4, 0xFFF28242, 0xFFED6EFC               # cmp #126: the knob down and up, the four lines
GROUPED = 0xFFF2851C, 0xFFF2856A, 0xFFED6FFF             # cmp #123: the same in the view by groups, where it has place 123
TOP = 0xFFF28434                                         # cmp #124, r14: from here on the first line was one back, for the skipped one
NUMBERS = 0xFFED7144, 0xFFED737E, 0xFFED75B8, 0xFFED77F2, 0xFFEDBA1D      # cmp #125: up to here the number is one more than the place
LONG, SHORT = 0xFFE8A4CF + 0x44 * 126, 0xFFE8C79B + 0x44 * 125


def first(name): return CHOICES.index(name) if name else 0


def open_place(rom):
    """nothing skips LANGUAGE's place any more"""
    out = []; peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n))
    for sites, reg, n in ((SKIPS, 0x51, 126), (GROUPED, 0x51, 123), ((TOP,), 0x5E, 124), (NUMBERS, 0x51, 125)):
        for a in sites: assert peek(a, 3) == bytes([0x75, reg, n]), (hex(a), peek(a, 3).hex()); out.append(turned(rom, a + 2, b'\xff'))      # no place is 255
    return out


def main_runs(rom, name, calls, lines=False):
    """lines: it has a line of its own behind item ITEM (mods/helptext.py); its labels then end in the character 1"""
    import ledmenu
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n)); w = lambda t, n: t.ljust(n).encode('utf-16-be')
    text = b''.join(bytes([len(t)]) + w(t.ljust(14) + (chr(0xE000 + n) if n else ' ') + '\x01' if lines else t.ljust(15) + (chr(0xE000 + n) if n else ' '), 16) for n, t in enumerate(CHOICES)); assert max(map(len, CHOICES)) < 15      # behind the name, not shown: the number, for the picture beside the explanation (mods/c/help_panel.c)
    code, at = cc.build('glyph_body', BODY, True, {'show': 0xFFEDB8E5, 'labels': LABELS, 'spare_fields': 0xFFEB0BD9, 'begin': 0xFFEB0D45, 'then': 0xFFEB1BB4, 'then_other': 0xFFEB1C1F} | ({'old_step': int.from_bytes(ledmenu.step(rom, ITEM)[1], 'big')} if lines else {}), {'TALK': TALK[0], 'TALKING': TALKING[0], 'TALK_OTHER': TALK[1], 'TALKING_OTHER': TALKING[1], 'GLYPHS': len(CHOICES), 'GLYPH_FIRST': first(name), **({'OWN_LINES': 1} if lines else {})})
    assert set(rom[LABELS - MAIN:BODY + 1024 - MAIN]) == {255} and LABELS + len(text) <= BODY and len(code) <= 1024, len(code)
    assert rom[STEP_AT - MAIN:STEP_AT - MAIN + 4] == bytes.fromhex('fff311cb') and peek(LABEL_AT, 6) == b'\xfb\x12' + u32(-1552404), peek(LABEL_AT, 6).hex()
    out = [turned(rom, BODY, code)]
    out.append((LABELS, b'\xff' * len(text), text))
    if lines:
        assert peek(POWER, 6) == bytes.fromhex('ec6ec5e00908'), peek(POWER, 6).hex(); out += [(*ledmenu.step(rom, ITEM), at['step'].to_bytes(4, 'big')), turned(rom, POWER, b'\x05' + (at['power'] - POWER & 0xFFFFFF).to_bytes(3, 'little') + b'\x03\x03')]
    else: out += [(STEP_AT, bytes.fromhex('fff311cb'), at['step'].to_bytes(4, 'big')), turned(rom, LABEL_AT, b'\x04' + (at['labelled'] - LABEL_AT & 0xFFFFFF).to_bytes(3, 'little'))] + open_place(rom)
    for a, n in () if lines else ((LONG, 16), (SHORT, 10)):
        old = rom[a - MAIN:a - MAIN + 2 * n]; assert old == w('LANGUAGE', n); out.append((a, old, w('GLYPH', n)))
    for a in START:                                      # the messages of the start-up screen: the glyph has to be in them already
        assert peek(a, 5) == bytes.fromhex('c96603bd6d'), (hex(a), peek(a, 5).hex()); out.append(turned(rom, a, b'\x05' + (at['start'] - a & 0xFFFFFF).to_bytes(3, 'little') + b'\x03'))
    if calls:
        assert peek(SENT, 10) == bytes.fromhex('e4e001e90e01c91a6702'); out.append(turned(rom, SENT, b'\x04' + (at['sent'] - SENT & 0xFFFFFF).to_bytes(3, 'little')))
        assert peek(SENT_OTHER, 10) == bytes.fromhex('e4e001e90e01b11a6702'), peek(SENT_OTHER, 10).hex(); out.append(turned(rom, SENT_OTHER, b'\x04' + (at['sent_other'] - SENT_OTHER & 0xFFFFFF).to_bytes(3, 'little')))
        for a, name, was in zip(TALK, ('talk', 'talk_other'), ('392868fb122aa5eaff398e7602', '398c5afb12c6b2eaff395d6902')):
            assert peek(a, 13) == bytes.fromhex(was), (hex(a), peek(a, 13).hex()); out.append(turned(rom, a, b'\x04' + (at[name] - a & 0xFFFFFF).to_bytes(3, 'little') + b'\x03' * 8))
    return out


def sub_runs(rom, white=None):
    """the calls of the panel's code; that and the outlines: mods/shapes.py"""
    at = lambda a, n: rom[a - SUB:a - SUB + n]; s = shapes.build(white)[1]; out = []

    def call(near, name):                                # the first call of Yaesu's picture routine from `near` on becomes ours
        for a in range(near, near + 24):
            if at(a, 4) == b'\x05' + (0xFFF4F443 - a & 0xFFFFFF).to_bytes(3, 'little'): out.append((a, at(a, 4), b'\x05' + (s[name] - a & 0xFFFFFF).to_bytes(3, 'little'))); return
        raise AssertionError(hex(near))
    for a in STRIPS:
        assert at(a, 4) == u32(STRIP); call(a, 'strip'); end = rom.index(b'\x40\x01', a - SUB); assert 10 < end - (a - SUB) < 30; out.append((SUB + end, b'\x40\x01', b'\x01\x00'))      # one round, not 320
    call(LOGO_AT, 'logo'); return out
