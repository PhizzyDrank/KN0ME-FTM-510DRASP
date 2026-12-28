"""RXRANGE: receiving from 21 to 999.995 MHz instead of 108 to 550.  Added 2026-12-27, the lower end as an experiment.

Yaesu's body sorts frequencies into five bands with an upper and a lower limit each (0xFFE87CF0 and 0xFFE87D5F, three bytes of decimal digits; the 8 in front adds 5 kHz).  The fourth begins at 400 MHz and
takes everything above; its upper limit was 550.  The digits end at 999, the synthesizer does not.  What transmits has limits of its own (mods/txrange.py) and is not touched.
Left out: 824-849 and 869-894 MHz, the American cellular telephones, which a receiver may not be changed to receive (47 CFR 15.121).  The knob and scanning step over them, a typed one is refused
as one outside of the limits is, and a memory in there opens 25 MHz higher (his own program tunes any memory, whatever is in it).
The UHF filter is tuned by a voltage from a table for 400-549 MHz.  Above, his code would start again as if at 400, or read behind the table; now it stays at the last value.
Below 108 MHz: the lowest limit is 21 MHz, a typed 0.. or 100-107 is no longer refused beforehand, the VHF filter's voltage stays at its lowest, and the synthesizer gets the dividers 48 and 56, which
his table does not have (it ends with 40, good for 50.75 MHz and up; the chip's own oscillator runs at 4300-5376 MHz, which ends the range at 21).  He takes it for the air band: AM, 25 kHz steps.
How well the radio hears outside of 108-550 is not known: his filters and amplifiers are made for that."""
from c4fm import MAIN, turned
import cc
LIMIT, LOWEST, BODY, SIZE = 0xFFE87CF9, 0xFFE87D5F, 0xFFF6E000, 512
STEP, TUNE, VALID, FILTER = 0xFFF0A30B, 0xFFF0F94B, 0xFFF0B40E, 0xFFF0EFE9    # one channel step up or down; filters and synthesizer; whether a frequency is accepted; the UHF filter's voltage
NAMES = {'step_rest': STEP + 4, 'tune_rest': TUNE + 8, 'number': 0xFFF20724}
TYPED, VHF, DIVIDE = 0xFFEF38C2, 0xFFF0EEEE, 0xFFF0E31A                      # refuses a typed 0.. and 100-107 before he looks at the limits; the VHF filter's voltage


def main_runs(rom):
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n)); call = lambda a, to, op=b'\x05': op + (to - a & 0xFFFFFF).to_bytes(3, 'little')
    code, at = cc.build('rxrange_body', BODY, True, NAMES)
    assert set(rom[BODY - MAIN:BODY + SIZE - MAIN]) == {255} and len(code) <= SIZE and rom[LIMIT - MAIN:LIMIT - MAIN + 3].hex() == '055000'
    for a, was in (STEP, '7ea66080'), (TUNE, '6080fb12ba048000'), (VALID, 'c5000107b189'), (FILTER, '615118b0897111328089'), (TYPED, '5a6e0f89610e3ad0'), (VHF, '05361801'), (DIVIDE, 'e5000705'): assert peek(a, len(was) // 2).hex() == was, hex(a)
    return [(LIMIT, bytes.fromhex('055000'), bytes.fromhex('899999')), (LOWEST, bytes.fromhex('010800'), bytes.fromhex('002100')), turned(rom, BODY, code),
            turned(rom, TYPED, b'\x2e\x24'), turned(rom, VHF, call(VHF, at['vhf_place'])), turned(rom, DIVIDE, call(DIVIDE, at['divider'])),                    # straight on to where the limits are asked for
            turned(rom, STEP, call(STEP, at['stepped'], b'\x04')), turned(rom, TUNE, call(TUNE, at['tuned'], b'\x04')),
            turned(rom, VALID, b'\xb0\x09' + call(VALID + 2, at['refused'])),                             # r1 = what he found; the answer goes on in r1
            turned(rom, FILTER, b'\xb0\x8a' + call(FILTER + 2, at['place']) + b'\x80\x89\x03\x03')]       # r2 = the halved MHz, r1 has the hundreds; the place back to where he keeps it
