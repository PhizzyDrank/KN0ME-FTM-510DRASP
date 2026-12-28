"""TXRANGE: transmitting on 137-174 and 400-480 MHz in every sales region, as with the usual MARS/CAP change.  Added 2026-12-26.

Yaesu's body has the limits in two tables, the upper ones at 0xFFE87C90 and the lower ones at 0xFFE87CFF: three bytes of decimal digits (01 74 00 = 174.00 MHz), first 16 sales regions
(low half of 0x809EB4) for 2 m, then 16 for 70 cm.  Every other region has his widest set already, so the radio is built for it; the rest get the same.  Nothing goes beyond that set, and
the question whether the radio may transmit (0xFFF0B417) stays his: unlock, busy lock and "TX PROHIBIT" outside of the limits work as before.
What may be transmitted on is a matter of the licence: outside of the amateur bands it takes an authorization of its own."""
from c4fm import MAIN
UPPER, LOWER, REGIONS = 0xFFE87C90, 0xFFE87CFF, 16
WIDEST = {UPPER: ('017400', '048000'), LOWER: ('013700', '040000')}


def main_runs(rom):
    out = []
    for at, both in WIDEST.items():
        old = rom[at - MAIN:at - MAIN + 6 * REGIONS]; assert old[:3].hex() == both[0] and old[3 * REGIONS:][:3].hex() == both[1], old.hex()
        out.append((at, old, b''.join(bytes.fromhex(b) * REGIONS for b in both)))
    return out
