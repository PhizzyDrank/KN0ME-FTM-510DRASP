"""Decode a Yaesu FTM-510D .SFL into flash images (cipher: firmware/sfl510d.py, FINDINGS.md)."""
import sys, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'firmware'))
import sfl510d


def load(name):
    """-> (base, bytes) of the image as the CPU's instruction fetch sees it (little-endian order)."""
    cache = ROOT / 'firmware' / (name + '.bin')
    base = {'sub': 0xFFC00000, 'main': 0xFFE80000}[name]
    if os.environ.get('FTM_FILES'):                                     # run update files as they are (mods/release.py): a folder with one or both; Yaesu's where one is missing
        import seal; p = Path(os.environ['FTM_FILES']) / {'sub': 'FTM-510D_SUB_V0110.SFL', 'main': 'FTM-510D_MAIN_EXP_V0110.SFL'}[name]; raw = (p if p.exists() else ROOT / 'firmware' / p.name).read_bytes()
        image, lo = seal.whole(seal.unpack(raw).split(b'\r\n')); assert lo == base; return base, image
    if not cache.exists():
        f = {'sub': 'FTM-510D_SUB_V0110.SFL', 'main': 'FTM-510D_MAIN_EXP_V0110.SFL'}[name]
        dec = sfl510d.decode(str(ROOT / 'firmware' / f))[2]
        lo, hi, buf = sfl510d.to_bin(dec)
        assert lo == base, hex(lo)
        cache.write_bytes(buf)
    rom, look = cache.read_bytes(), os.environ.get('FTM_LOOK', '')      # 'DIGITS,ACCENT,GLYPH,ICONS,CALLS,METER,STRIP,NAMES,DIMMER,VOLTS,SCOPE,FREQMENU,BIGNAME,BCLO,TAGS,SCOPEMENU': mods/looks.py on top of Yaesu's firmware
    if look.strip(','):
        sys.path.insert(0, str(ROOT / 'mods')); import looks
        rom = looks.apply(rom, looks.runs(look) if name == 'sub' else looks.main_runs(look), base)
    return base, rom
