"""The supply voltage in the top strip, always, and right.  Changes four bytes of MAIN.

Yaesu's own readout belongs to the FUNC + GM power-on mode (flag 0x809E8E.3), which also listens for number codes (firmware/HIDDEN.md) and is not stored.
Where the strip is written, 0xFFED0004 skips the digits unless that flag is set.  Here it never skips; the flag stays off, so no code is listened for.

Yaesu reckons tenths of a volt = 138 x reading / the radio's own calibration byte (EEPROM 0x42E; 0xFFF1AEBD).  On the author's radio that gave 11.8 V where a meter read 12.09 V
(2026-12-26), so the factor is 141 here.  It fits that one radio.  Yaesu's over-voltage check (17.0 V and up, 0xFFF1AEF3) and supply level use the same number.
The emulator's supply input is set for Yaesu's factor and shows 14.1 V instead of 13.8."""
from c4fm import turned, MAIN
AT = 0xFFED0004
FACTOR_AT, YAESU, FACTOR = 0xFFF1AEBD, 138, 141          # mov.l #138, r1


def runs(rom):
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n))
    assert peek(AT, 3) == bytes.fromhex('3af400'), 'beq.w'
    assert peek(FACTOR_AT, 3) == bytes([0x75, 0x41, YAESU]), 'mov.l'
    return [turned(rom, AT, b'\x03' * 3), turned(rom, FACTOR_AT + 2, bytes([FACTOR]))]
