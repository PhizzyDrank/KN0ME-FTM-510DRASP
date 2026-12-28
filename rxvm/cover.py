"""Coverage: addresses executed by a VM during `ms` of radio time (single-stepped; slow)."""
import ctypes as C


def cover(r, vm, ms):
    seen, cpu, run = {}, vm.cpu, vm.cpu.run
    g, n = cpu.lib.rxc_get_reg, [0]

    def step(budget):
        d = 0
        while d < budget:
            pc = g(17); n[0] += 1
            if pc not in seen: seen[pc] = n[0]
            reason, k = run(1)
            d += max(k, 1)
            if reason: return reason, d
        return 0, d
    cpu.run = step
    try: r.run_ms(ms)
    finally: cpu.run = run
    return seen


def blocks(pcs):
    """Merge executed addresses into runs (gap under 12 bytes)."""
    out = []
    for a in sorted(pcs):
        if out and a - out[-1][1] < 12: out[-1][1] = a
        else: out.append([a, a])
    return out
