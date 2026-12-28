"""Yaesu's FTM-510D .SFL files, opened and sealed.  The header's 8 hex digits: CRC-32 of the scrambled body followed by four secret bytes, the CRC's
bytes in reverse order.  (FTX-1 and FT-710: the same with other secrets and the bytes in order.)  MAIN and SUB share the secret; the C4FM-DSP file, which
Yaesu uses in several radios, has another.  How it was found: FINDINGS.md.  python3 firmware/seal.py FILE... checks files.  Nothing here talks to a radio."""
import re, sys, zlib
HEAD, SECRET = 576, bytes.fromhex('8b522bd9')
KEY = bytes([36, 17, 29, 28, 19, 5, 16, 31, 25, 33, 15, 10, 42, 24, 11, 7, 4, 20, 35, 1, 38, 9, 3, 8, 13, 30, 6, 14, 41, 2, 21, 26, 39, 27, 40, 34, 18, 12, 37, 32, 23, 22, 43])
FIELDS = re.compile(rb'\A(MA1|SB) +([0-9]+)([0-9A-F]{8}) ')


def shift(b, sign):
    out = bytearray(len(b))
    for i, k in enumerate(KEY): out[i::43] = b[i::43].translate(bytes((v + sign * k) & 255 for v in range(256)))
    return bytes(out)


def seal_of(body): return b'%08X' % int.from_bytes(zlib.crc32(SECRET, zlib.crc32(body)).to_bytes(4, 'little'), 'big')


def unpack(raw):
    """-> the S-records; ValueError if the length or the seal is wrong"""
    m = FIELDS.match(raw[512:HEAD])
    if not m or int(m[2]) != len(raw) or m[3] != seal_of(raw[HEAD:]): raise ValueError('not a whole FTM-510D MAIN or SUB file')
    return shift(raw[HEAD:], -1)


def pack(raw, text):
    """Yaesu's file `raw` with `text` for its S-records"""
    body = shift(text, 1); m = FIELDS.match(raw[512:HEAD]); head = bytearray(raw[:HEAD]); size = str(HEAD + len(body)).encode().rjust(m.end(2) - m.end(1))
    assert len(size) == m.end(2) - m.end(1); head[512 + m.end(1):512 + m.end(2)] = size; head[512 + m.start(3):512 + m.end(3)] = seal_of(body)
    return bytes(head) + body


def inner(records):
    """The check value inside the image: (as stored, as it should be).  Its last four bytes are the CRC-32 of all before them, blanks as FF, the lowest byte first."""
    image, base = whole(records); return image[-4:], zlib.crc32(image[:-4], 0xFFFFFFFF).to_bytes(4, 'little')


def whole(records):
    records = [records[0][records[0].index(b'S3'):]] + records[1:]       # the first line has 16 bytes of its own before the record
    parts = [(int(l[4:12], 16), bytes.fromhex(l[12:-2].decode())) for l in records if l[:2] == b'S3']; base = min(a for a, _ in parts)
    image = bytearray(b'\xff' * (max(a + len(d) for a, d in parts) - base))
    for a, d in parts: image[a - base:a - base + len(d)] = d
    return bytes(image), base


def line(at, data): b = bytes([len(data) + 5]) + at.to_bytes(4, 'big') + data; return b'S3' + (b + bytes([~sum(b) & 255])).hex().upper().encode()


def patch(raw, runs):
    """runs = [(address, old, new)].  Records keep their places; blank flash without records gets new ones (`old` all FF), also where nothing changes.  Both check values are made right:
    the header's and the one inside the image."""
    was = unpack(raw).split(b'\r\n'); a, b = inner(was); assert a == b, 'not as Yaesu made it'
    want = {}
    for at, old, new in runs:
        assert len(old) == len(new)
        for i in range(len(new)): assert want.setdefault(at + i, (old[i], new[i])) == (old[i], new[i])
    out = []
    for l in was:
        if l[:2] == b'S3':
            at, d = int(l[4:12], 16), bytearray.fromhex(l[12:-2].decode()); hit = [a for a in range(at, at + len(d)) if a in want] if want else []
            for a in hit:
                o, n = want.pop(a)
                if d[a - at] != o: raise ValueError(f'{a:08X} is not as expected')
                d[a - at] = n
            if hit: l = line(at, bytes(d))
        out.append(l)
    for a in want: assert want[a][0] == 255, hex(a)
    new = [line(r, bytes(want.get(r + i, (255, 255))[1] for i in range(16))) for r in sorted({a & ~15 for a in want})]
    where = lambda l: int(l[4:12], 16) if l[:2] == b'S3' else -1
    tail = [l for l in out[1:] if l[:2] != b'S3']; recs = sorted([l for l in out if l[:2] == b'S3'] + new, key=where); out = out[:1] + recs + tail
    span = lambda l: (int(l[4:12], 16), int(l[2:4], 16) - 5); first = out[0][out[0].index(b'S3'):]; at, full = sum(span(first)), []
    for l in recs:                                       # no gap stays: the updater may empty only what the file names, and the check value counts a gap as blank
        while at < span(l)[0]: n = min(16 - at % 16, span(l)[0] - at); full.append(line(at, b'\xff' * n)); at += n
        full.append(l); at = sum(span(l))
    new, recs = new + [0] * (len(full) - len(recs)), full; out = out[:1] + recs + tail
    ends = [span(l) for l in recs]; assert all(a + n == b for (a, n), (b, _) in zip([span(first)] + ends, ends)), 'a gap, or records overlap'
    last = max(i for i, l in enumerate(out) if l[:2] == b'S3'); at, d = int(out[last][4:12], 16), bytes.fromhex(out[last][12:-2].decode()); assert len(d) == 4 and out[last] == recs[-1]
    out[last] = line(at, inner(out)[1]); a, b = inner(out); assert a == b
    return pack(raw, b'\r\n'.join(out)), len(new)


if __name__ == '__main__':
    for f in sys.argv[1:]:
        raw = open(f, 'rb').read(); t = unpack(raw); assert pack(raw, t) == raw; a, b = inner(t.split(b'\r\n'))
        print(f, 'header check right; check inside the image', 'right' if a == b else f'WRONG: {a.hex()}, should be {b.hex()}')
