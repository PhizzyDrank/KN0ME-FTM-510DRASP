"""The band scope with memories, full from edge to edge.  2026-12-27.

Yaesu's scope keeps the memory in use in the middle and shows ten on either side, so at the first or the last one half of the picture is empty.  Here the picture stops there and the red mark
moves: 21 memories (NARROW 11) as long as there are that many; with fewer, the first is at the left edge.  Away from the ends all is as his.  Frequencies (VFO) are not touched.
Body: mods/c/window_body.c.  Panel, the mark and the yellow bar: mods/c/scope_panel.c.  A finger on a bar goes to that bar's memory as before."""
from c4fm import MAIN, turned
import cc
BODY, SIZE = 0xFFF6E400, 768
NAMES = {'narrow': 0xFFF154BD, 'clear': 0xFFF15169}
REACH, HIS, OURS = 0xFFF14B46, '3c09143c082839710961111f3c09193c0823', '3c090a3c083239710961111f3c09143c0828'     # how far he looks: places 20 to 40, NARROW 25 to 35; ours 10 to 50 and 20 to 40
READ = {'a': (0xFFEF3E84, 0xFFEF3FBA, 0xFFEF44B6, 0xFFEF4A8E, 0xFFEF4BB8), 'b': (0xFFEF3E76, 0xFFEF3FC8, 0xFFEF44A8, 0xFFEF4A80, 0xFFEF4BC6)}
STEP, LAST, WRITE = {'a': 0xFFEE8482, 'b': 0xFFEE846A}, {'a': 0xFFF14E34, 'b': 0xFFF14C74}, {'a': 0xFFF14DEB, 'b': 0xFFF14C2B}
BUILT, SENT, TOUCHED, TOUCHED_NARROW = 0xFFF1513C, 0xFFEC8D54, 0xFFEF50EE, 0xFFEF5184


def main_runs(rom):
    peek = lambda at, n: bytes(rom[(at + i ^ 3) - MAIN] for i in range(n)); out = []; code, at = cc.build('window_body', BODY, True, NAMES)
    assert set(rom[BODY - MAIN:BODY + SIZE - MAIN]) == {255} and len(code) <= SIZE
    def call(a, was, to): assert peek(a, len(was) // 2).hex() == was, (hex(a), peek(a, len(was) // 2).hex()); out.append(turned(rom, a, b'\x05' + (at[to] - a & 0xFFFFFF).to_bytes(3, 'little') + b'\x03' * (len(was) // 2 - 4)))
    assert peek(REACH, 18).hex() == HIS; out.append(turned(rom, REACH, bytes.fromhex(OURS)))
    call(BUILT, '392d00716ef6', 'built'); call(SENT, '736eb49400', 'sent'); call(TOUCHED, '71ee14c70e0d', 'touched')
    call(TOUCHED_NARROW, '7111198309', 'touched_narrow')
    for r in 'ab':
        for name, sites in ('read', READ[r]), ('step', (STEP[r],)), ('last', (LAST[r],)), ('write', (WRITE[r],)):
            for a in sites: call(a, peek(a, 5).hex(), f'{name}_{r}')
    return out + [turned(rom, BODY, code)]
