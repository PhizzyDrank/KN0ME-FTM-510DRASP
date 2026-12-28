"""SCI0-9 in asynchronous mode: the registers, timing and interrupts are in rxcore/src/native.c; this is the wire side of a channel."""
import ctypes as C


class SCI:
    def __init__(self, vm, ch):
        self.lib, self.ch = vm.cpu.lib, ch
        self.buf = (C.c_uint8 * 8192)()

    def receive(self, data):
        """Bytes arriving at RXD from now on, at the channel's own bit rate."""
        self.lib.rxc_sci_receive(self.ch, bytes(data), len(data))

    def sent(self):
        """Bytes written to TDR since the last call."""
        n = self.lib.rxc_sci_sent(self.ch, self.buf, 8192)
        return bytes(self.buf[:n]) if n else b''
