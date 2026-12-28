"""Every picture in the panel (SUB) firmware.  After the FTX-1 project's rip_sprites.py; the 510D's format is its own:

  12-byte header: u16 width, u16 height, u32 address, u8 format, 3 zero bytes
  format 0: RGB565 pixels.  Format 1-24: one byte a pixel, an index into palette number format (256 RGB565 values each).

  python3 rxvm/pictures.py OUT_DIR      one PNG each and a contact sheet, sheet.png"""
import struct, sys
from collections import namedtuple
from pathlib import Path
BASE, PALETTES = 0xFFC00000, 0xFFEC41F4
Picture = namedtuple('Picture', 'addr w h data format')


def find(rom):
    """All headers, in address order.  The first palette read is at 0xFFF5F372, the header test at 0xFFF5F2FC."""
    out, o = [], 0
    while o <= len(rom) - 12:
        w, h, p, c = struct.unpack_from('<HHIB', rom, o)
        if 0 < w <= 320 and 0 < h <= 240 and c <= 24 and rom[o + 9:o + 12] == b'\0\0\0' and BASE <= p and p - BASE + w * h * (1 if c else 2) <= len(rom):
            out.append(Picture(BASE + o, w, h, p, c)); o += 12
        else:
            o += 2
    return out


def palette(rom, n):
    return struct.unpack_from('<256H', rom, PALETTES - BASE + 512 * (n - 1))


def pixels(rom, s):
    """RGB565 values, row by row."""
    o, n = s.data - BASE, s.w * s.h
    if not s.format: return struct.unpack_from(f'<{n}H', rom, o)
    p = palette(rom, s.format); return tuple(p[i] for i in rom[o:o + n])


def image(rom, s):
    from PIL import Image
    im = Image.new('RGB', (s.w, s.h)); im.putdata([((v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31) for v in pixels(rom, s)]); return im


def main(out):
    from PIL import Image, ImageDraw
    rom = (Path(__file__).resolve().parents[1] / 'firmware/sub.bin').read_bytes(); out = Path(out); out.mkdir(parents=True, exist_ok=True)
    all_ = find(rom); sheet = Image.new('RGB', (1600, 12000), (40, 40, 60)); d = ImageDraw.Draw(sheet); x = y = row = 0
    for s in all_:
        im = image(rom, s); im.save(out / f'{s.addr:08x}_{s.w}x{s.h}_f{s.format}.png')
        w = max(s.w, 52)
        if x + w > 1600: x, y, row = 0, y + row + 14, 0
        if y + s.h < sheet.height - 14: sheet.paste(im, (x, y)); d.text((x, y + s.h), f'{s.addr & 0xFFFFFF:x}', fill=(200, 200, 200))
        x, row = x + w + 4, max(row, s.h)
    sheet.crop((0, 0, 1600, min(12000, y + row + 14))).save(out / 'sheet.png'); print(len(all_), 'pictures ->', out)


if __name__ == '__main__':
    main(sys.argv[1])
