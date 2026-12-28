"""Update files for a real radio, made from Yaesu's V01.10 files.  Nothing here talks to a radio.

  python3 mods/release.py        writes the full build (3) straight into build, the small one into build/tests/1-typo, the same as plain images in build/images,
                                 and build/verification.json
  python3 mods/release.py --rescue       writes Yaesu's 1.10 for a radio that has this build into build/rescue-yaesu-1.10

1 typo         MAIN only: "MY POSTION" in the function list becomes "POSITION"; the tile holds ten letters, so "MY POSITION" would read "MY POSITIO".
               To see it: setup menu, item 97, hold FUNC.
3 full         MAIN and SUB: RADIO below.  The gap (flash above the panel's program) keeps what the first build put there (kept()), but nothing in RADIO uses it.
Yaesu's SUB leaves six parts of the flash out.  Ours names every byte (firmware/seal.py): over a radio that holds an earlier build of ours, a file with gaps could leave old
bytes standing there, and the check value inside would be wrong.  For the same reason Yaesu's own SUB must not go over our build: --rescue makes one that names every byte."""
import hashlib, json, sys, zlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / d) for d in ('firmware', 'mods', 'rxvm')]
import looks, seal
from c4fm import MAIN
FILES = {'main': 'FTM-510D_MAIN_EXP_V0110.SFL', 'sub': 'FTM-510D_SUB_V0110.SFL'}
# no DIGITS (the colours are chosen in the radio) and no CALLS, the only one that would change what goes on the air
OLD_LOOK = ',AMBER,UFO,1,,LED,NAVY,1,1,1,OCEAN,1,1,1,KEYS,1,1'      # the first build, 2026-12-26; no longer built, its places in the gap have changed
# with the menu GLYPH (mods/glyphmenu.py) and glyphs on calls, which change what goes on the air with your own C4FM calls.  Nothing of it lies in the gap (mods/room.py), so kept() takes it
WITH_GLYPHS = ',AMBER,UFO,1,1,LED,NAVY,1,1,1,OCEAN,1,1,1,KEYS,1,1,1'


NEW_SCREEN = WITH_GLYPHS + ',1'                          # and the main screen as one design (mods/mainscreen.py); nothing of it lies in the gap
LEVELER = NEW_SCREEN + ',1'                              # and the voice leveler (mods/level.py), not before a radio has shown that it can work: firmware/HARDWARE.md
PLAIN = NEW_SCREEN + ',,1'                               # and the setup menu in plain words, with explanations (mods/helptext.py); LEVELER + ',1' has all
SCREENS = PLAIN + ',1'                                   # and function list, keypads, memory list, setting pages, PMG and GM in the main screen's look (mods/skin.py); LEVELER + ',1,1' has all


# the build for the radio: SCREENS with the leveler, the wider transmit range (mods/txrange.py), the activity view (mods/activity.py) and the wider receive range (mods/rxrange.py), without the old strip's and icons' pictures, which its screens no longer use.  Nothing in it needs the gap.  Its SUB must still name
# the gap: left out, an updater that empties only the blocks a file names would leave old bytes in the middle of it, and the check value inside would be wrong (test_update_files)
RADIO = ',AMBER,UFO,,1,LED,,1,1,1,OCEAN,1,1,1,KEYS,1,1,1,1,1,1,1,1,1,1'


def typo(rom):
    at, old, new = 0xFFE8E0D7, 'MY POSTION '.encode('utf-16-be'), 'POSITION   '.encode('utf-16-be'); i = rom.find(old)
    assert rom.count(old) == 1 and len(old) == len(new) and i == at - MAIN; return [(at, old, new)]


def changes(rom, runs, base):
    """Some of our changes are made on top of others: what differs in the end, as runs that do not overlap."""
    new, out, i = looks.apply(rom, runs, base), [], 0
    while i < len(rom):
        if rom[i:i + 4096] == new[i:i + 4096]: i += 4096; continue
        if rom[i] == new[i]: i += 1; continue
        j = i
        while j < len(rom) and rom[j] != new[j]: j += 1
        out.append((base + i, rom[i:j], new[i:j])); i = j
    return out


GAP = 0xFFF83A26, 0xFFFD7F78


def tells(image):
    """What the gap's contents do to the check value: 0 = nothing."""
    a, b = (x - looks.BASE for x in GAP); return zlib.crc32(image[a:b]) ^ zlib.crc32(b'\xff' * (b - a))


def kept(rom, runs):
    """The gap as the first build (2026-12-26) left it, byte for byte, from mods/gap.bin (zlib; nothing of Yaesu's, whose file has no records there): whether the updater empties that part before it writes is not known, and other bytes over old ones would be
    spoiled.  What our code needs there must be the same already; the rest (an older place of mods/visual.py, four balancing bytes) stays unused."""
    a, b = (x - looks.BASE for x in GAP); radio = rom[:a] + zlib.decompress((ROOT / 'mods/gap.bin').read_bytes()) + rom[b:]; new = looks.apply(rom, runs)
    other = [i for i in range(a, b) if new[i] != 255 and new[i] != radio[i]]; assert not other, f'new bytes in the gap, from {other[0] + looks.BASE:08X}'
    out = [(at, old, new_) for at, old, new_ in changes(rom, runs, looks.BASE) if not GAP[0] <= at < GAP[1]]; assert not tells(radio)
    return out + [(GAP[0], rom[a:b], radio[a:b])]


def builds(look=RADIO):
    import image
    for n in FILES: image.load(n)                         # unpacks Yaesu's files into firmware/*.bin the first time
    main, sub = ((ROOT / f'firmware/{n}.bin').read_bytes() for n in ('main', 'sub'))
    return {'1-typo': {'main': typo(main)}, '3-full': {'main': looks.main_runs(look), 'sub': kept(sub, looks.runs(look))}}


def folder(name): return '' if name == '3-full' else f'tests/{name}/'


def write(to=ROOT / 'build', look=RADIO):
    out, proof = {}, {}; (to / 'images').mkdir(parents=True, exist_ok=True); sha = lambda b: hashlib.sha256(b).hexdigest()
    for name, parts in builds(look).items():
        d = to / folder(name); d.mkdir(parents=True, exist_ok=True)
        for part, runs in parts.items():
            raw = (ROOT / 'firmware' / FILES[part]).read_bytes(); a, base = seal.whole(seal.unpack(raw).split(b'\r\n')); new, added = seal.patch(raw, changes(a, runs, base)); (d / FILES[part]).write_bytes(new)
            b, _ = seal.whole(seal.unpack(new).split(b'\r\n')); assert b[:-4] == looks.apply(a, runs, base)[:-4]
            out[name, part] = sum(x != y for x, y in zip(a, b)), added, sha(new)
            (to / f'images/{name}_{part}.bin').write_bytes(b)
            proof.setdefault(name, {})[part] = {'file': folder(name) + FILES[part], 'sha256': sha(new), 'image_sha256': sha(b), 'base': f'Yaesu {FILES[part]}', 'base_sha256': sha(raw), 'bytes_changed': out[name, part][0], 'records_added': added}
    (to / 'verification.json').write_text(json.dumps(proof, indent=2) + '\n'); return out


def rescue(to=ROOT / 'build/rescue-yaesu-1.10'):
    """Yaesu's own 1.10; his SUB with blank records for the parts it leaves out, so that nothing of ours stays behind.  Worked out from the files, not tried on a radio."""
    to.mkdir(parents=True, exist_ok=True); raw = {p: (ROOT / 'firmware' / f).read_bytes() for p, f in FILES.items()}
    raw['sub'] = seal.patch(raw['sub'], [])[0]
    for p, f in FILES.items(): (to / f).write_bytes(raw[p]); print(f'{p:5s} sha256 {hashlib.sha256(raw[p]).hexdigest()}')


if __name__ == '__main__':
    if sys.argv[1:] == ['--rescue']: sys.exit(rescue())
    for (name, part), (n, added, h) in write().items(): print(f'{name:14s} {part:5s} {n:6d} bytes differ, {added:5d} records added, sha256 {h}')
