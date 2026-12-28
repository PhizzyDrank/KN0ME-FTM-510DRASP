"""ILI9341 on SUB's CS6 bus (0x02000000), D/C on port 6 bit 5 (low = command).  RGB565 frame memory."""
import array, zlib, struct


class LCD:
    def __init__(self, vm, w=320, h=240):
        self.vm, self.w, self.h = vm, w, h
        self.fb = array.array('H', bytes(2 * w * h))
        self.cmd, self.args = 0, []
        self.x0, self.x1, self.y0, self.y1, self.x, self.y = 0, w - 1, 0, h - 1, 0, 0
        self.hi, self.on, self.inv, self.pixels, self.frames = None, False, False, 0, 0
        self.cmds = {}
        self.changed = False
        vm.p.write_hooks[0x2000000] = self.write
        vm.p.read_hooks[0x2000000] = lambda a, n: 0

    def write(self, a, n, v):
        if not self.vm.p.mem.get(0x8C026, 0) & 0x20:
            self.command(v & 0xFF)
        elif self.cmd in (0x2C, 0x3C):
            if n == 1:
                if self.hi is None:
                    self.hi = v & 0xFF
                    return
                v, self.hi = self.hi << 8 | v & 0xFF, None
                self.pixel(v)
            else:
                self.pixel(v & 0xFFFF)
                if n == 4: self.pixel(v >> 16)
        else:
            for i in range(n):
                self.args.append(v >> 8 * i & 0xFF)
            self.argument()

    def command(self, c):
        self.cmd, self.args, self.hi = c, [], None
        self.cmds[c] = self.cmds.get(c, 0) + 1
        if c == 0x2C:
            self.x, self.y = self.x0, self.y0; self.frames += 1
        elif c in (0x28, 0x29):
            self.on = c == 0x29
        elif c in (0x20, 0x21):
            self.inv = c == 0x21

    def argument(self):
        g = self.args
        if len(g) == 4 and self.cmd == 0x2A:
            self.x0, self.x1 = g[0] << 8 | g[1], g[2] << 8 | g[3]
        elif len(g) == 4 and self.cmd == 0x2B:
            self.y0, self.y1 = g[0] << 8 | g[1], g[2] << 8 | g[3]

    def pixel(self, v):
        if self.x < self.w and self.y < self.h:
            self.fb[self.y * self.w + self.x] = v
        self.pixels += 1
        self.x += 1
        if self.x > self.x1:
            self.x = self.x0
            self.y = self.y + 1 if self.y < self.y1 else self.y0

    def block(self, data):
        """Pixels as little-endian 16-bit words (DMA from framebuffer RAM)."""
        px = array.array('H', data)
        i, n = 0, len(px)
        while i < n:
            k = min(self.x1 - self.x + 1, n - i)
            if self.x + k <= self.w and self.y < self.h:
                o = self.y * self.w + self.x
                self.fb[o:o + k] = px[i:i + k]
            i += k; self.x += k; self.pixels += k
            if self.x > self.x1:
                self.x = self.x0
                self.y = self.y + 1 if self.y < self.y1 else self.y0
        self.changed = True

    def png(self):
        rows = bytearray()
        for y in range(self.h):
            rows.append(0)
            for v in self.fb[y * self.w:(y + 1) * self.w]:
                r, g, b = v >> 11, v >> 5 & 63, v & 31
                rows += bytes((r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2))
        ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
        return b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', self.w, self.h, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(bytes(rows))) + ch(b'IEND', b'')
