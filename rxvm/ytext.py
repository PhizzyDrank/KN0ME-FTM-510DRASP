"""Yaesu's internal character set (0-9, A-Z, a-z = 0..61, 'd' = 0x64 blank)."""
import string
SET = string.digits + string.ascii_uppercase + string.ascii_lowercase
def enc(t): return bytes(0x64 if c == ' ' else SET.index(c) for c in t)
def dec(b): return ''.join(SET[x] if x < 62 else ' ' if x == 0x64 else '.' for x in b)
