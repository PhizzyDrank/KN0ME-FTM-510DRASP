"""Stand-in for the C4FM/AMBE voice chip.  Its own firmware (C4FM-DSP_V0720.SFL) is still unreadable, most likely encrypted, so nothing of it runs here:
this answers MAIN on the wire, as far as MAIN's own code shows what it expects.

Wire (SCI0, clocked by the chip, MAIN's DTC moves the bytes; packets of 32 or 96 bytes, the last byte is the sum of the others):
  PC1  chip -> MAIN  low = the chip has a packet, or is ready to take one;  high = done
  P50  MAIN -> chip  low = MAIN wants to send, or accepts
  PC4  MAIN -> chip  high = run;  the chip then announces itself with 9F and its version
  P72  MAIN -> chip  low = go: MAIN's buffer is set up"""
VERSION = b'\x07\x20'                                  # the version of the chip firmware in this project
RXINFO = 8389788                                        # DTC transfer info: mode, source, destination, count

POSITION = bytes.fromhex('3122625f290000000000000000006c201c200308')   # data frames of a station that sends no position; sum at the end


class DSP:
    def __init__(self, vm):
        self.vm, self.p = vm, vm.p
        self.queue, self.sent, self.got = [], [], []    # to MAIN; both directions, for the log
        self.busy, self.mode, self.sending, self.call = False, (0, 0), False, None
        self.p.forced[(0xC, 1)] = 1
        vm.front._chain(0x8C025, self._p5)
        vm.front._chain(0x8C027, self._p7)
        vm.front._chain(0x8C02C, self._pc)

    def _after(self, us, fn):
        self.vm.at(self.vm.time() + us * 1e3, lambda t: fn())

    def _line(self, v):
        was = self.p.forced[(0xC, 1)]
        self.p.forced[(0xC, 1)] = v
        if was and not v: self.vm.icu.request(0x4C)     # IRQ12, falling edge

    def _pc(self, a, was, v):
        if v & ~was & 0x10:                             # PC4: out of reset
            self.queue.clear(); self.busy, self.sending, self.call = False, False, None
            self._after(8e3, lambda: self.send(0x9F, VERSION))   # before MAIN's next command, 18 ms on: after it, MAIN stops listening

    def _p5(self, a, was, v):
        if was & ~v & 1 and self.p.forced[(0xC, 1)]: self._after(8000, self._ready)
        if v & ~was & 1: self._after(3000, self._next)

    def _ready(self):                                   # sooner than 5 ms after P50 means: the chip itself has something to say
        if not self.p.mem.get(0x8C025, 0) & 1: self._line(0)

    def _p7(self, a, was, v):
        if not was & ~v & 4: return
        info = self.vm.peek(RXINFO, 14)
        src, dst, n = (int.from_bytes(info[i:j], 'big') for i, j in ((4, 8), (8, 12), (12, 14)))
        if dst == 0x8A003: self._after(200, lambda: self._take(self.vm.peek(src, n)))
        elif src == 0x8A005 and self.queue: self._after(200, lambda: self._give(dst, n))

    def _take(self, d):
        self.got.append((self.vm.time() / 1e6, d)); del self.got[:-500]
        self.busy = False; self._line(1); self.answer(d)

    def _give(self, dst, n):
        d = self.queue.pop(0); self.sent.append((self.vm.time() / 1e6, d)); del self.sent[:-500]
        self.vm.poke(dst, d[:n])
        self.p.mem[0x8713A] = 0; self.vm.icu.request(58); self._line(1); self.busy = False

    def _next(self):
        if self.queue and not self.busy and self.p.forced[(0xC, 1)] and self.p.mem.get(0x8C025, 0) & 1:   # not while MAIN asks for its turn
            self.busy, d = True, self.queue[0]; self._line(0)
            self._after(40e3, lambda: self._late(d))

    def _late(self, d):                                 # MAIN did not come for it: let go and drop it
        if self.busy and self.queue and self.queue[0] is d:
            self.queue.pop(0); self.busy = False; self._line(1); self._after(3000, self._next)

    def send(self, op, body=b'', n=32):
        d = (bytes([op]) + bytes(body)).ljust(n - 1, b'\0'); self.queue.append(d + bytes([sum(d) & 0xFF])); self._after(3000, self._next)

    def answer(self, d):
        if d[0] == 0x12:                                # new mode: what was being received is void
            self.mode, self.call = (d[1], d[2]), None
            self.queue[self.busy:] = [q for q in self.queue[self.busy:] if not 0xA5 <= q[0] <= 0xBB]
        if d[0] == 0x19:
            self.sending, self.call = True, None
            if d[3] == 1: self._after(500e3, lambda: self.sending and self.send(0x9E))   # data, as WIRES-X's search (hold MODE): it all came with
                                                        # the command and no stop follows, so the chip ends it.  The time is a guess
        if d[0] != 0x20: self.send(0xA0, d[:1])         # A0 op: taken (MAIN's own is 20 op)
        if d[0] == 0x18:                                # stop: 9E when the last frame is out.  MAIN then resets the chip
            self._after(60e3, lambda: self.send(0x9E))

    @property
    def lower(self):
        """The lower band is the selected one.  Receiver 2 always has the selected band, receiver 1 the other."""
        return self.p.mem.get(0x8C02E, 0) >> 4 & 1         # PE4, MAIN's band switch line

    @property
    def digital(self):
        """The chip is decoding C4FM.  Only the selected band has it; False in FM and while transmitting."""
        return not self.sending and self.mode[1] in (1, 4)

    def receive(self, call, spare=''):
        """Every 100 ms: `call` = callsign of the C4FM signal on receiver 2, or None; `spare` = its first spare field (mods/c4fm.py).  Turns it into the chip's messages for MAIN:
        one header, then frames 0-7 over and over (who to, who from, repeaters, spare, position), then the end.
        The same for both bands: MAIN itself turns A6 into B6 for the lower one (0xFFEA9D3D)."""
        rx = self.lower; now = (rx, call) if call else None
        if self.call and now != self.call[:2]:
            self.send(0xAB); self.call = None
        if not now or len(self.queue) > 3: return
        if not self.call: self.call = (rx, call, -2)
        n = self.call[2]; self.call = (rx, call, (n + 1) % 8 if n >= 0 else n + 1)
        c = lambda t: t[:10].ljust(10).encode('ascii', 'replace')
        op, body = [(0xA6, c('*' * 10) + c(call)), (0xA7, c('') + c(''))][n] if n < 0 else (
            (0xA6, c('*' * 10)), (0xA6, c('') + c(call)), (0xA7, c('')), (0xA7, c('') * 2), (0xA8, c(spare)), (0xA8, c('') * 2),
            (0xA9, POSITION[:10]), (0xA9, POSITION[10:]))[n]
        fi = b'\x20\x06' if n < 0 else bytes([0x60, n << 3 | 6])
        self.send(op, fi + b'\2\0' + bytes([(n - 5) << 4 | 2 if n > 5 else 0, max(n, 0) & 1]) + body)
