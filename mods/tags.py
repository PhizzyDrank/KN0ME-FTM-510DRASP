"""The FTX-1's boxes: VFO, memory, HOME, shift and mode tags as small raised dark keys instead of flat coloured blocks.  Only pictures change, in their own places: no code and no blank flash.

  KEYS    as the FTX-1 has them: white letters on the selected band, grey on the other
  COLOR   the same keys, the letters in the colour Yaesu's block had (VFO blue, M-ALL green ...)"""
import struct
import numpy as np
from PIL import Image
from pictures import BASE, PALETTES, find, pixels
LOOKS = ('KEYS', 'COLOR')
# selected and grey picture of each; the letters are the picture's own
TAGS = [(0x10D4, 0x10E0), (0x10EC, 0x10F8), (0x1104, 0x1110), (0x111C, 0x1128), (0x1134, None), (0x1140, 0x114C), (0x1158, 0x1164), (0x1170, None), (0x117C, 0x1188), (0x1194, 0x11A0),
        (0x11AC, 0x11B8), (0x11C4, 0x11D0), (0x11DC, 0x11E8), (0x11F4, 0x1200), (0x120C, 0x1218), (0x1224, 0x1230), (0x123C, 0x1248), (0x1254, 0x1260), (0x12B4, 0x12C0), (0x1350, 0x135C),
        (0x1944, 0x1950), (0x195C, 0x1968)]
MODES = [((0x1410, 0x141C), 0x14C4), ((0x14AC, 0x14B8), 0x1560), ((0x15C0, 0x15CC), 0x1590)]      # the mode's word fills its place: the smaller one of the split view goes on the key
WHITE, GREY = (255, 255, 255), (140, 142, 148)
WIDE = {0x11AC: 68, 0x11B8: 68}                          # HOME is only its letters: a key as wide as VFO's


def rgb(v): v = np.asarray(v, int); return np.stack([(v >> 11) * 255 / 31, (v >> 5 & 63) * 255 / 63, (v & 31) * 255 / 31], -1)


def face(w, h):
    """The FTX-1's key (chaotic_rd_face in rd_grid.c): lit from above, corners cut."""
    k = (np.arange(h) / (h - 1))[:, None]; f = np.array([56, 58, 65]) - np.array([38, 39, 43]) * k; f[1] = 92, 96, 106
    f = np.repeat(f[:, None], w, 1)
    for i, n in ((0, 2), (h - 1, 2), (1, 1), (h - 2, 1)): f[i, :n] = f[i, w - n:] = 0
    return f


def ink(rom, p, plain=False):
    """0-1 per pixel: how much of it is letter; and the block's colour.  plain: a word on black; only the word, without the room around it."""
    px = rgb(pixels(rom, p)).reshape(p.h, p.w, 3); flat = px.reshape(-1, 3); ground = np.median(px[1:3, 4:-4].reshape(-1, 3), 0)
    far = np.abs(flat - ground).sum(1); far = far.reshape(p.h, p.w); far[:2, :2] = far[:2, -2:] = far[-2:, :2] = far[-2:, -2:] = 0
    if plain:
        k = px[..., 1] / px.max(); y, x = np.where(k > .2); return k[y.min():y.max() + 1, x.min():x.max() + 1], np.zeros(3)
    letter = px[far >= np.percentile(far[far > 40], 70)].mean(0); d = letter - ground; k = np.clip(((px - ground) @ d) / (d @ d), 0, 1); k[far == 0] = 0
    return k, ground


def runs(rom, look):
    assert look in LOOKS; pics = {p.addr & 0xFFFF: p for p in find(rom) if p.addr >= 0xFFF00000}; new = {}

    def put(a, k, colour, w):
        h = pics[a].h; f = face(w, h); m = np.zeros((h, w)); y, x = (h - k.shape[0]) // 2, (w - k.shape[1]) // 2; m[y:y + k.shape[0], x:x + k.shape[1]] = k
        new[a] = np.rint(f + (np.array(colour) - f) * m[..., None]).astype(np.uint8)
    for pair in TAGS:
        k, ground = ink(rom, pics[pair[0]], pair[0] == 0x11AC); vivid = ground.max() - ground.min() > 60 and look == 'COLOR'; lit = ground + (255 - ground) * .35 if vivid else WHITE
        for i, a in enumerate(pair):
            if a: put(a, k, np.asarray(lit) * (.55 if i else 1) if vivid else GREY if i else WHITE, WIDE.get(a, pics[a].w))
    for pair, small in MODES:
        k = ink(rom, pics[small], True)[0]
        for i, a in enumerate(pair): put(a, k, GREY if i else WHITE, pics[a].w)
    # one palette for all: number 17, which only the two VFO tags use.  One byte a pixel, so all fits where Yaesu's own pictures are
    line = np.concatenate([v.reshape(-1, 3) for v in new.values()])[None]; q = Image.fromarray(line).quantize(256, Image.MEDIANCUT, dither=Image.NONE)
    pal = (np.array(q.getpalette() + [0] * 768)[:768].reshape(256, 3)); index = np.asarray(q).reshape(-1); black = int(index[0]); pal[black] = 0      # the first corner pixel
    out, o = [], PALETTES - BASE + 512 * 16; out.append((BASE + o, rom[o:o + 512], (pal[:, 0] >> 3 << 11 | pal[:, 1] >> 2 << 5 | pal[:, 2] >> 3).astype('<u2').tobytes())); n = 0; spare = []; big = []
    for a, v in new.items():
        p, size = pics[a], v.shape[0] * v.shape[1]; data = index[n:n + size].astype(np.uint8).tobytes(); n += size; room = p.w * p.h * (1 if p.format else 2)
        if size <= room: place(rom, out, p, v, p.data, data); spare += [p.data + size] if room == 2 * size and size >= 1400 else []
        else: big.append((p, v, data))
    for (p, v, data), at in zip(big, spare, strict=False): assert len(data) <= 1400; place(rom, out, p, v, at, data)
    return out


def place(rom, out, p, v, at, data):
    o, h = at - BASE, p.addr - BASE
    out += [(at, rom[o:o + len(data)], data), (p.addr, rom[h:h + 12], struct.pack('<HHII', v.shape[1], v.shape[0], at, 17))]
