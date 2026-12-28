"""A caller's callsign, with the glyph, stays on the screen until the call is over (mods/c/hold_body.c).  Part of CALLS (mods/c4fm.py)."""
import cc
from c4fm import MAIN, turned
BODY, COUNT = 0xFFF65800, 0xFFF1983C                     # Yaesu's count of DIGITAL POPUP, four times a second
ASKED = (0xFFED0E46, 'f6624b9a', 'upper'), (0xFFED1955, 'f6625b9a', 'lower')      # where the screen's message is made


def main_runs(rom):
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n)); code, at = cc.build('hold_body', BODY, True)
    assert set(rom[BODY - MAIN:BODY + 512 - MAIN]) == {255} and len(code) <= 512 and peek(COUNT, 4) == bytes.fromhex('5a1e8e94')
    assert all(peek(a, 4) == bytes.fromhex(b) for a, b, _ in ASKED); go = lambda a, f: turned(rom, a, b'\x05' + (at[f] - a & 0xFFFFFF).to_bytes(3, 'little'))
    return [turned(rom, BODY, code), go(COUNT, 'held')] + [go(a, f) for a, _, f in ASKED]
