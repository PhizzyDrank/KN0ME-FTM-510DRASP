"""Helpers: backtrace(vm) = plausible return addresses on the stack."""
def backtrace(vm, depth=160):
    cpu, sp, out = vm.cpu, vm.cpu.reg('sp'), []
    be = 3 if vm.name == 'main' else 0
    rd = lambda a: cpu.lib.rxc_read8(a ^ be)
    for i in range(depth):
        v = cpu.lib.rxc_read32(sp + 4 * i)
        if 0xFFC00000 <= v < 0xFFFFFFF0:
            b3 = rd(v - 3); b4 = rd(v - 4); b2 = rd(v - 2)
            if b4 == 0x05:
                t = int.from_bytes(bytes(rd(v - 3 + k) for k in range(3)), 'little'); t -= (t >> 23) << 24
                out.append((hex(sp + 4 * i), hex(v - 4), '->', hex(v - 4 + t & 0xFFFFFFFF)))
            elif b3 == 0x39:
                t = rd(v - 2) | rd(v - 1) << 8; t -= (t >> 15) << 16
                out.append((hex(sp + 4 * i), hex(v - 3), '->', hex(v - 3 + t & 0xFFFFFFFF)))
            elif b2 == 0x7F and rd(v - 1) >> 4 == 1:
                out.append((hex(sp + 4 * i), hex(v - 2), 'jsr'))
    return out
