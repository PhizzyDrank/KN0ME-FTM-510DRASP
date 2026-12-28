"""BCLO, from the FTX-1: the radio does not transmit on a busy channel.

Switched in the radio: SQL EXPANSION (menu 47) has OFF, ON, OFF + BUSY LOCK and ON + BUSY LOCK; the first two are Yaesu's.  OFF from the factory, kept in EEPROM 0xB2
(see mods/bigname.py).  Refused: Yaesu's own refusal with its message "Busy Error"; keying again within 1.5 s transmits anyway.  Yaesu's own refusals come first and stay."""
from c4fm import MAIN, turned
import cc
LABELS, BODY = 0xFFF62C00, 0xFFF62D00
STEP_AT, LABEL_AT, ASK, WORD = 0xFFE96084 + 4 * 45, 0xFFEDA1AA, 0xFFF0D5FC, 0xFFED39BE
TEXT = ('OFF', 'ON', 'OFF + BUSY LOCK', 'ON + BUSY LOCK')


def main_runs(rom, lines=False):
    """lines: our setting has a line of its own (mods/helptext.py)"""
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n)); text = b''.join(bytes([len(t)]) + t.ljust(16).encode('utf-16-be') for t in TEXT) if not lines else b''.join(bytes([len(t)]) + (t.ljust(15) + (' ' if i < 2 else '\x01')).encode('utf-16-be') for i, t in enumerate(('OFF', 'ON', 'OFF', 'ON')))
    code, at = cc.build('bclo_body', BODY, True, {'old_step': 0xFFF2B193, 'show': 0xFFEDB8E5, 'may_not': 0xFFF0B417, 'labels': LABELS}, {'OWN_LINES': 1} if lines else {})
    assert set(rom[LABELS - MAIN:BODY + 512 - MAIN]) == {255} and len(code) <= 512 and rom[STEP_AT - MAIN:STEP_AT - MAIN + 4] == bytes.fromhex('fff2b193')
    assert peek(ASK, 5) == bytes.fromhex('391bde6111') and peek(WORD, 5)[-1] == 48, (peek(ASK, 5).hex(), peek(WORD, 5).hex())
    call = lambda a, to, op=b'\x05': op + (to - a & 0xFFFFFF).to_bytes(3, 'little')
    return [(LABELS, b'\xff' * len(text), text), turned(rom, BODY, code), (STEP_AT, bytes.fromhex('fff2b193'), at['step'].to_bytes(4, 'big')),
            turned(rom, LABEL_AT, call(LABEL_AT, at['labelled'], b'\x04')), turned(rom, ASK, call(ASK, at['ask']) + b'\x03'), turned(rom, WORD, call(WORD, at['worded']) + b'\x03')]
