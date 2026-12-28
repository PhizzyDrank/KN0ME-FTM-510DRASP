"""Screen crawler: every screen the 510D reaches by keys and touches.  After the FTX-1 project's emulator/crawl.py.

  sh r.sh rxvm/crawl.py [--depth 2] [--max 150] [--jobs 5]

Breadth first.  Each screen is reached again from the booted radio in a fork of its own, then every action is tried in a fork of that:
no "back" to get wrong.  Two pictures are one screen if under 2 % of the pixels differ.  PTT and POWER are left out.
Writes screens/crawl/: s000.png ..., graph.json, index.html (contact sheet)."""
import argparse, html, json, os, sys, tempfile, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'rxvm')); os.environ['RXC_ACCEL'] = '0'; os.environ.setdefault('RXC_CLOCK', '2026-01-01T12:00:00')
from probe import steps
NAMES = {1: 'FUNC', 4: 'SCOPE', 5: 'BAND', 6: 'MODE', 8: 'S-DX', 9: 'DISP', 10: 'A/B', 11: 'GM', 12: 'V/M', 13: 'PMG'}
ACTIONS = [(f'k{k}', n) for k, n in NAMES.items()] + [(f'h{k}', f'hold {n}') for k, n in NAMES.items() if k not in (4, 6, 9)] + \
          [(f't{x},{y}', f'touch {x},{y}') for y in (18, 60, 100, 143, 184, 220) for x in (80, 240)]


def explore(r, paths, acts, jobs):
    """For each path a fork that replays it, then tries each action in a fork of its own.  Returns the frames per path, in order."""
    with tempfile.TemporaryDirectory() as tmp:
        live = 0
        for n, path in enumerate(paths):
            if live == jobs: os.wait(); live -= 1
            live += 1
            if os.fork() == 0:
                try:
                    steps(r, ' '.join(path))
                    for m, a in enumerate(acts):
                        if (kid := os.fork()) == 0:
                            try: steps(r, a + ' w300'); Path(tmp, f'{n}.{m}').write_bytes(bytes(r.sub.lcd.fb))
                            finally: os._exit(0)
                        os.waitpid(kid, 0)
                finally: os._exit(0)
        while live: os.wait(); live -= 1
        get = lambda f: f.read_bytes() if f.exists() else bytes(153600)
        return [[get(Path(tmp, f'{n}.{m}')) for m in range(len(acts))] for n in range(len(paths))]


def save(fb, to):
    from PIL import Image
    v = np.frombuffer(fb, '<u2').reshape(240, 320).astype(int)
    Image.fromarray(np.dstack([(v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31]).astype('uint8')).save(to)


def main():
    a = argparse.ArgumentParser(); a.add_argument('--depth', type=int, default=2); a.add_argument('--max', type=int, default=150); a.add_argument('--jobs', type=int, default=5); a = a.parse_args()
    from radio import Radio
    out = ROOT / 'screens/crawl'; out.mkdir(parents=True, exist_ok=True); t0 = time.time()
    r = Radio(eeprom=(ROOT / 'state/test-eeprom.bin').read_bytes()); r.run_ms(10500)
    seen, edges, lost = [], [], 0

    def add(fb, path, words):
        v = np.frombuffer(fb, '<u2')
        for s in seen:
            if (s['v'] != v).sum() < 1536: return s['id']
        if len(seen) >= a.max: return None
        s = dict(id=f's{len(seen):03d}', v=v, path=path, words=words); seen.append(s); save(fb, out / f"{s['id']}.png"); return s['id']
    add(bytes(r.sub.lcd.fb), [], []); level = seen[:]
    for d in range(a.depth):
        n = len(seen)
        res = explore(r, [s['path'] for s in level], [x for x, _ in ACTIONS], a.jobs)
        for s, frames in zip(level, res):
            for (x, w), fb in zip(ACTIONS, frames):
                if not any(fb): lost += 1; continue
                to = add(fb, s['path'] + [x], s['words'] + [w])
                if to != s['id']: edges.append((s['id'], w, to))
        level = seen[n:]; print(f'depth {d + 1}: {len(seen)} screens, {len(edges)} transitions, {lost} blank or failed, {time.time() - t0:.0f} s', flush=True)
    (out / 'graph.json').write_text(json.dumps(dict(screens={s['id']: s['words'] for s in seen}, steps={s['id']: ' '.join(s['path']) for s in seen}, edges=[dict(src=x, action=y, dst=z) for x, y, z in edges]), indent=1))
    cards = ''.join(f'<figure><img src="{s["id"]}.png" loading="lazy" alt=""><figcaption><b>{s["id"]}</b> {html.escape(", then ".join(s["words"]) or "start")}</figcaption></figure>' for s in seen)
    (out / 'index.html').write_text(f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>FTM-510D screens</title><style>body{{background:#111;color:#ddd;font:13px system-ui;margin:16px}}main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px}}figure{{margin:0}}img{{width:100%;display:block;border:1px solid #333}}figcaption{{padding:4px 2px;color:#aaa}}b{{color:#fff}}</style><h1>FTM-510D screens</h1><p>{len(seen)} screens, {len(edges)} transitions, {a.depth} steps deep. Made by rxvm/crawl.py.</p><main>{cards}</main></html>')


if __name__ == '__main__':
    main()
