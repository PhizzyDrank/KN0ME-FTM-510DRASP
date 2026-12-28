"""LEVEL, from the FTX-1: every voice equally loud, in FM and C4FM.  Switched in the radio by a setup menu of its own, VOICE LEVELER (130, the last), OFF from the factory.

The FTX-1 does it in its sound DSP.  The 510D's voice chip cannot be changed (its file is unreadable), so here the panel measures how loud the received sound is
(mods/c/level_panel.c, from the samples mods/c/samples_panel.c keeps) and the body turns the volume chips, 1 dB a step, one register per receiver (mods/c/level_body.c): 12 dB up (C4FM 18)
and 15 dB down at most, and never above the chip's full volume.  The aim is not a fixed number but follows the voices heard, slowly, so the volume knob keeps its meaning.

The switch is bit 6 of EEPROM 0xD6 (mods/c/own.h), saved with the frequencies.  Needs mods/glyphmenu.py (below).

THE MENU.  Yaesu's setup menu is eleven tables with a row for each of the places 0-129; 129 is DG-ID SETUP, a page he reaches another way and keeps out of the list, whose last is 128.
LEVEL is place 130: main_runs() copies the tables to blank flash with one row more and names the copies in all 80 instructions that load their addresses.  Yaesu's list knows how to
skip one place, LANGUAGE's, which mods/glyphmenu.py has made a real menu; here it skips 129.  In the view by groups LEVEL is the last of RESET and what follows moves on by one.

With the menu in plain words (mods/helptext.py) it is a line of its own in RECEIVE instead, behind RECEIVE MODE (2026-12-27): no table is copied, and LANGUAGE's place is skipped as Yaesu has it."""
import struct
import cc
from c4fm import MAIN, turned
SUB = 0xFFC00000
LABELS, BODY, MENU, MENU_END = 0xFFF66000, 0xFFF66080, 0xFFF66600, 0xFFF6C000
SAMPLES, SAMPLED = 0xFFE84F00, 0xFFF36070
PANEL, PANEL_END = 0xFFE85000, 0xFFE85860                # the end of the unused picture mods/scopemenu.py lies in, but for its last 128 bytes, which mods/bigname.py takes for callsigns
VOLUME_AT, OLD_VOLUME, CHIP = 0xFFF16697, 0xFFF1CF81, 0xFFEB777C
LOOP, CLEARED, MESSAGE = 0xFFF394A1, 0xFFF06152, 0x30
PLACE, HIDDEN, LAST = 130, 129, 128
ITEM, SHOW = 16, 0xFFED8E8F                              # RECEIVE MODE, and where Yaesu shows its value: mov.l 4[r0], r1; bsr.w 0xFFEDB8E5
SORTED = 126                                             # LEVEL's place in the view by groups
LONG, SHORT, NAME = 'VOICE LEVELER', 'LEVELER', 34       # 16 letters and a length, in English and in Japanese
# Yaesu's tables: address, bytes a row, rows, how many instructions load the address
TABLES = {'long': (0xFFE8A4CF, 68, 130, 17), 'short': (0xFFE8C757, 68, 129, 4), 'kind': (0xFFE89C2D, 5, 130, 18), 'line': (0xFFE89EB7, 5, 130, 9), 'line by group': (0xFFE8A141, 5, 130, 7),
          'order': (0xFFE8A3CB, 1, 130, 4), 'place': (0xFFE8A44D, 1, 130, 6), 'labels': (0xFFE95690, 4, 130, 11), 'steps': (0xFFE96080, 4, 130, 1), 'opened': (0xFFE96288, 4, 130, 1), 'page': (0xFFE95280, 8, 130, 2)}
# numbers in the program: address of the compare, its register byte, Yaesu's or mods/glyphmenu.py's number, ours
LIMITS = ((0xFFF281B2, 0x51, LAST, PLACE), (0xFFF284DB, 0x51, 128, 129), (0xFFF272A4, 0x5E, 128, 129),              # the list's end, by number and by group; CALLSIGN's page
          (0xFFF281F4, 0x51, 255, HIDDEN), (0xFFF28242, 0x51, 255, HIDDEN), (0xFFED6EFC, 0x51, 255, HIDDEN),        # skipped: knob down and up, the four lines
          (0xFFF28434, 0x5E, 255, LAST - 1), (0xFFF27E12, 0x5E, 124, LAST - 1), (0xFFF27F58, 0x5E, 124, 255),       # from this first line on it stands one back; opened as a group, by number and by group
          (0xFFED7071, 0x51, 127, 255)) + tuple((a, 0x51, 255, LAST) for a in (0xFFED7144, 0xFFED737E, 0xFFED75B8, 0xFFED77F2, 0xFFEDBA1D))      # up to here the number shown is place + 1
GROUPS = {0xFFE905AA + 2 * 16: ((120, 128), (120, PLACE)), 0xFFE905CC + 2 * 12: ((118, 125), (118, 126)), 0xFFE905CC + 2 * 13: ((126, 127), (127, 128)),
          0xFFE905CC + 2 * 14: ((128, 128), (129, 129)), 0xFFE80433 + 13: ((126, 128), (127, 129))}                # first and last of a group; where the groups stand at the start

peek = lambda rom, at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n))
wide = lambda t, n: t.ljust(n).encode('utf-16-be')
call = lambda at, to, op=b'\x05': op + (to - at & 0xFFFFFF).to_bytes(3, 'little')


def name(text): return (wide(text, 16) + bytes([len(text), 16])) * 2


def rows(rom, step, label):
    """The eleven tables with LEVEL's row."""
    t = {k: [rom[a - MAIN + n * i:a - MAIN + n * (i + 1)] for i in range(m)] for k, (a, n, m, _) in TABLES.items()}
    t['short'].append(name(''))                          # DG-ID SETUP has no short name
    model = LAST                                         # RPT LIST: OFF and ON, as LEVEL
    for k, v in (('long', name(LONG)), ('short', name(SHORT)), ('kind', t['kind'][model]), ('line', t['line'][model]), ('opened', t['opened'][model]), ('page', t['page'][model]), ('labels', label.to_bytes(4, 'big')), ('steps', step.to_bytes(4, 'big'))): t[k].append(v)
    t['line by group'].insert(SORTED, t['line by group'][SORTED - 1])
    t['order'].insert(SORTED, bytes([PLACE])); order = [r[0] for r in t['order']]; assert sorted(order) == list(range(131))
    t['place'] = [bytes([order.index(i)]) for i in range(131)]
    assert all(len(v) == 131 for v in t.values()); return t


def uses(rom, table):
    """Where the program names a table: mov.l #address, a register."""
    code = b''.join(rom[i:i + 4][::-1] for i in range(0, len(rom), 4)); at, _, _, n = TABLES[table]; word, i, out = struct.pack('<I', at), -1, []
    while (i := code.find(word, i + 1)) >= 0: assert code[i - 2] == 0xFB and code[i - 1] & 15 == 2, hex(MAIN + i); out.append(MAIN + i)
    assert len(out) == n, (table, len(out)); return out


def main_runs(rom, lines=False):
    """rom: with everything else already in it, for the names and rows that other pieces change come along.  lines: the menu in plain words, where it has a line of its own behind item ITEM"""
    import ledmenu
    code, s = cc.build('level_body', BODY, True, {'write_chip': CHIP, 'chip_on': CHIP + 4, 'old_volume': OLD_VOLUME, 'loop_next': 0xFFEC737C, 'loop_on': VOLUME_AT + 7, 'show': 0xFFEDB8E5, 'labels': LABELS} | ({'old_step': int.from_bytes(ledmenu.step(rom, ITEM)[1], 'big')} if lines else {}), {'OWN_LINES': 1} if lines else {}); assert BODY + len(code) <= MENU, len(code)
    text = b''.join(bytes([len(t)]) + wide(t.ljust(15) + '\x01' if lines else t, 16) for t in ('OFF', 'ON')); assert set(rom[LABELS - MAIN:MENU - MAIN]) == {255}
    assert peek(rom, VOLUME_AT, 7) == b'\x39' + (OLD_VOLUME - VOLUME_AT & 0xFFFF).to_bytes(2, 'little') + call(VOLUME_AT + 3, 0xFFEC737C) and peek(rom, CHIP, 4) == bytes.fromhex('7ea66080')
    b, out = bytearray(rom), []

    def put(at, old, new): assert b[at - MAIN:at - MAIN + len(old)] == old, hex(at); b[at - MAIN:at - MAIN + len(new)] = new; out.append((at, bytes(old), new))
    program = lambda at, new: put(*turned(b, at, new))
    put(LABELS, b'\xff' * len(text), text); program(BODY, code); program(CHIP, call(CHIP, s['chip'], b'\x04')); program(VOLUME_AT, call(VOLUME_AT, s['main_loop'], b'\x04'))
    if lines:
        assert peek(rom, SHOW, 5) == bytes.fromhex('a80939542a'), peek(rom, SHOW, 5).hex(); program(SHOW, call(SHOW, s['labelled']) + b'\x03'); put(*ledmenu.step(rom, ITEM), s['step'].to_bytes(4, 'big'))
        return out
    for at, reg, old, new in LIMITS: assert peek(rom, at, 3) == bytes([0x75, reg, old]), (hex(at), peek(rom, at, 3).hex()); program(at + 2, bytes([new]))
    for at, (old, new) in GROUPS.items(): put(at, bytes(old), bytes(new))
    at = MENU
    for k, v in rows(rom, s['step'], s['label']).items():
        data = b''.join(v); assert at + len(data) <= MENU_END; put(at, b'\xff' * len(data), data)
        for i in uses(rom, k): program(i, struct.pack('<I', at))
        at = at + len(data) + 3 & ~3
    return out


def sub_runs(rom):
    """rom: with everything else already in it."""
    at = lambda a, n: rom[a - SUB:a - SUB + n]; assert at(LOOP, 1) == b'\x05' and at(CLEARED, 6) == bytes.fromhex('fbe202010000'), at(CLEARED, 6).hex()
    code, s = cc.build('level_panel', PANEL, False, {'message': MESSAGE, 'old_loop': LOOP + int.from_bytes(at(LOOP + 1, 3), 'little', signed=True)}); assert PANEL + len(code) <= PANEL_END
    keep, k = cc.build('samples_panel', SAMPLES, False, {'sampled_on': SAMPLED + 5}); assert SAMPLES + len(keep) <= PANEL and at(SAMPLED, 5) == bytes.fromhex('fb1e209008')
    return [(SAMPLES, at(SAMPLES, len(keep)), keep), (SAMPLED, at(SAMPLED, 5), call(SAMPLED, k['sampled'], b'\x04') + b'\x03'), (PANEL, at(PANEL, len(code)), code), (LOOP, at(LOOP, 4), call(LOOP, s['loop'])), (CLEARED, at(CLEARED, 6), call(CLEARED, s['filling']) + b'\x03\x03')]
