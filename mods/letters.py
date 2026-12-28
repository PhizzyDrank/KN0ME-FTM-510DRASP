"""The main screen's large letters as outlines (mods/outline.py): Roboto Bold, width 78, the capitals 160 steps high.  One set for names and calls, at every size.

  python3 mods/letters.py        makes mods/letter_outlines.py again from mods/fonts"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
FONT = Path(__file__).resolve().parent / 'fonts/Roboto-VF.ttf'
CAPITAL, WEIGHT, WIDTH, FINE = 160, 700, 78, 4           # FINE: samples a step while fitting


def face(cap, weight, wide): f = ImageFont.truetype(str(FONT), round(cap / .711)); f.set_variation_by_axes([weight, wide]); return f


def advance(wide, z=1280):
    """How wide the capitals and digits run at this width, against 78"""
    s = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'; return face(z, WEIGHT, wide).getlength(s) / face(z, WEIGHT, WIDTH).getlength(s)


def fitted(c):
    import outline
    cap = CAPITAL * FINE; f = face(cap, WEIGHT, WIDTH); top = f.getbbox('H')[1]; n = f.getlength(c); im = Image.new('L', (int(n) + cap // 2, cap * 2)); ImageDraw.Draw(im).text((cap // 4, cap // 2 - top), c, font=f, fill=255)
    parts = [[(q and tuple(v - o for v, o in zip(q, (CAPITAL // 4, CAPITAL // 2))), tuple(v - o for v, o in zip(e, (CAPITAL // 4, CAPITAL // 2)))) for q, e in outline.fit(t, 2.9, FINE)] for t in outline.trace(np.asarray(im) > 127) if len(t) > 24]
    rows = np.flatnonzero(np.asarray(im).max(1)); return c, (round(n / FINE), int(rows[0] // FINE) - CAPITAL // 2, int(rows[-1] // FINE) + 1 - CAPITAL // 2, outline.encode(parts).hex())


if __name__ == '__main__':
    from multiprocessing import Pool
    with Pool() as p: r = p.map(fitted, map(chr, range(33, 127)), 1)
    Path(__file__).with_name('letter_outlines.py').write_text('"""Roboto Bold (mods/fonts, SIL Open Font License) as outlines, made by mods/letters.py: step, first row, end row, shape."""\nSPACE = ' + str(round(face(CAPITAL * FINE, WEIGHT, WIDTH).getlength(' ') / FINE)) + '\nSHAPES = {\n' + ''.join(f'    {n!r}: {v!r},\n' for n, v in r) + '}\n')
    print(sum(len(v[3]) // 2 for _, v in r), 'bytes', max(v[0] for _, v in r))
