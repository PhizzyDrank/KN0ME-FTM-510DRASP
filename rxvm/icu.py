"""Interrupt requests.  The controller itself (ICUb: IR 0x87000+vec, IER 0x87200, IPR 0x87300) is in rxcore/src/native.c; the highest
priority wins, then the lowest vector, and accepting an interrupt clears its request flag."""


class ICU:
    def __init__(self, cpu):
        self.lib = cpu.lib

    def request(self, vec):
        self.lib.rxc_icu_request(vec)

    @property
    def taken(self):
        """{vector: interrupts accepted}"""
        return {v: n for v in range(256) if (n := self.lib.rxc_icu_taken(v))}
