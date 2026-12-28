"""FTM-510D emulator in a browser window: the radio's own firmware, its screen, touch, keys and knobs.

  sh run.sh [--port 8510] [--no-browser] [--eeprom FILE] [--app]

Settings (callsign, frequencies, memories, menus) are kept in state/eeprom.bin, the simulated stations in state/stations.json,
the chosen colours in state/look.json.  --app: stop a minute after the page is closed.  Only this computer can reach the page."""
import argparse, json, os, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / 'rxvm'), str(ROOT / 'mods')]
from radio import Radio
from panel import KEYS, KNOBS
from rf import STATIONS
import c4fm, freqmenu, glyphs, looks, meter, strip, scope, tags

os.environ['RXC_ACCEL'] = '0'                           # loop shortcuts made for another radio's firmware


SOUNDS = 'voice', 'tone', 'morse'


def checked(stations):
    """The page's station list, with everything in range; raises ValueError, TypeError or KeyError if it is no such list."""
    out = []
    for s in list(stations)[:40]:
        d = dict(mhz=round(float(s['mhz']), 6), level=max(0, min(10, int(s['level']))), sound=s['sound'], db=max(-30, min(12, int(s.get('db') or 0))))
        call = ''.join(c for c in str(s.get('call') or '').upper() if c.isascii() and (c.isalnum() or c in '-/'))[:10]
        if not 100 <= d['mhz'] <= 1000 or d['sound'] not in SOUNDS: raise ValueError('station')
        g = s.get('glyph') or ''
        if g and g not in c4fm.NAMES: raise ValueError('station')
        out.append(d | ({'call': call} if call else {}) | ({'glyph': g, 'spare': c4fm.field(c4fm.NAMES.index(g) + 1).decode()} if call and g else {}))
    return out


class Session:
    def __init__(self, eeprom):
        self.path = eeprom
        self.lock = threading.Condition()
        self.todo, self.frame, self.seq = [], bytes(320 * 240 * 2), 0
        self.light = 1.0
        self.fast, self.speed, self.state, self.quit, self.writes = False, 0.0, 'starting', False, 0
        self.restart, self.recolour, self.seen_page = False, False, time.monotonic()
        self.air, self.audio, self.tuned = eeprom.with_name('stations.json'), [[0, '', 0], [0, '', 0]], True
        try: self.stations = checked(json.loads(self.air.read_text()))
        except (OSError, ValueError, TypeError, KeyError): self.stations = [dict(s) for s in STATIONS]

        self.look_file = eeprom.with_name('look.json')
        try: self.look = self.checked_look(json.loads(self.look_file.read_text()))
        except (OSError, ValueError, TypeError, KeyError): self.look = self.checked_look({'digits': '', 'accent': ''})
        self.want, self.colours = None, ('WHITE', 'WHITE')   # the receivers' colours: to be written while the radio is off; as they are
        if self.look['digits']: self.want = (self.look['digits'],) * 2; self.look |= {'digits': '', 'freqmenu': '1'}      # from before there were two

    @staticmethod
    def checked_look(e):
        if 'visual' in e: e = e | {'scopemenu': e['visual']}      # saved before 2026-12-26
        d, a = e['digits'], e['accent']
        if d and d not in looks.SOLID and d not in looks.GRADIENT or a and a not in looks.ACCENT: raise ValueError('look')
        g, i = e.get('glyph', ''), '1' if e.get('icons') else ''
        if g and g not in glyphs.ART: raise ValueError('glyph')
        m = e.get('meter', '')
        if m and m not in meter.LOOKS: raise ValueError('meter')
        t = e.get('strip', '')
        if t and t not in strip.LOOKS: raise ValueError('strip')
        o = e.get('scope', '')
        if o and o not in scope.LOOKS: raise ValueError('scope')
        b = e.get('tags', '')
        if b and b not in tags.LOOKS: raise ValueError('tags')
        if e.get('level') and not e.get('glyphmenu'): raise ValueError('level')
        if e.get('words') and not all(e.get(k) for k in ('names', 'freqmenu', 'bigname', 'bclo', 'scopemenu', 'sharp', 'glyphmenu')): raise ValueError('words')
        if e.get('screens') and not (e.get('sharp') and e.get('mainscreen')): raise ValueError('screens')
        if e.get('activity') and not all(e.get(k) for k in ('scopemenu', 'mainscreen', 'words')): raise ValueError('activity')
        return {'digits': d, 'accent': a, 'glyph': g, 'icons': i, 'calls': '1' if e.get('calls') else '', 'meter': m, 'strip': t, **{k: '1' if e.get(k) else '' for k in ('names', 'dimmer', 'volts', 'freqmenu', 'bigname', 'bclo', 'scopemenu', 'sharp', 'glyphmenu', 'mainscreen', 'level', 'words', 'screens', 'txrange', 'activity', 'rxrange')}, 'scope': o, 'tags': b}

    def set_look(self, e):
        """New colours are new firmware: the radio is switched off, which stores its frequencies, and started with them."""
        names = [n for n, _ in freqmenu.choices()]; now = self.want or self.colours; want = (e.get('a', now[0]), e.get('b', now[1])) if e.get('freqmenu') and ('a' in e or 'b' in e) else None
        if want and not all(w in names for w in want): raise ValueError('colour')
        new = self.checked_look(e); t = self.look_file.with_suffix('.new')
        with self.lock:                                  # two changes at once must not share the file
            t.write_text(json.dumps(new)); os.replace(t, self.look_file)
            if want == self.colours and not self.want: want = None
            if new != self.look or want: self.look, self.want, self.recolour, self.restart = new, want or self.want, True, True
            self.lock.notify_all()

    def set_stations(self, new):
        new = checked(new); t = self.air.with_suffix('.new')
        with self.lock:
            t.write_text(json.dumps(new, indent=1)); os.replace(t, self.air)
            self.stations, self.tuned = new, True

    def save(self, r):
        n = r.main_do('m.eeprom.writes')
        if n != self.writes and n == getattr(self, 'seen', None):   # quiet since the last look: not in the middle of a save
            t = self.path.with_suffix('.new')
            t.write_bytes(r.main_do('bytes(m.eeprom.mem)')); os.replace(t, self.path)
            self.writes = n
        self.seen = n

    def run(self):
        while not self.quit:
            cold = self.state == 'cut'; self.state = 'starting'; self.recolour = False
            os.environ['FTM_LOOK'] = ','.join(self.look[k] for k in ('digits', 'accent', 'glyph', 'icons', 'calls', 'meter', 'strip', 'names', 'dimmer', 'volts', 'scope', 'freqmenu', 'bigname', 'bclo', 'tags', 'scopemenu', 'sharp', 'glyphmenu', 'mainscreen', 'level', 'words', 'screens', 'txrange', 'activity', 'rxrange'))
            e = self.path.read_bytes() if self.path.exists() else None
            if e: e = self.coloured(e)
            r = Radio(eeprom=e, procs=2, cold=cold)
            try:
                self.loop(r)
            except Exception as e:
                self.state = f'stopped: {e}'; print(self.state, file=sys.stderr, flush=True)
            r.close()
            with self.lock:                              # off until the power key is pressed
                self.audio = [[0, '', 0], [0, '', 0]]; self.seq += 1; self.frame = bytes(320 * 240 * 2); self.lock.notify_all()
                while not self.quit and not self.restart and not any(e.get('t') == 'supply' or self.state != 'cut' and e.get('t') == 'key' and e.get('k') == 7 and e.get('down') for e in self.todo):
                    self.todo.clear(); self.lock.wait(1)
                self.todo.clear(); self.restart = False

    def coloured(self, e):
        """The settings memory with the colours chosen in the window; without our menu only Yaesu's three."""
        with self.lock:
            new = freqmenu.stored(e, self.want) if self.want and self.look['freqmenu'] else e
            if not self.look['freqmenu'] and e[0xBC] > 2: new = freqmenu.stored(e, ('WHITE',) * 2)
            self.want, self.colours = None, freqmenu.stored(new)
        if new != e: t = self.path.with_suffix('.new'); t.write_bytes(new); os.replace(t, self.path)
        return new

    def loop(self, r):
        self.writes = self.seen = 0
        t0, r0, look, mark, hear = time.time(), 0.0, 0, (time.time(), 0.0), 0
        self.tuned = True
        heard = None                                     # when MAIN last sent something
        while not self.quit and not self.restart:
            with self.lock:
                todo, self.todo = self.todo, []
            for e in todo:
                self.event(r.panel, e)
            if any(e.get('t') == 'supply' for e in todo):    # the ignition: no POWER key, the radio has a moment to save by itself
                r.cut(); self.save(r); self.save(r); self.state = 'cut'; return
            for _ in range(8):
                r.run_ms(1)
                if r.to_sub: heard = r.sub.now / 1e6
            ms, now = r.sub.now / 1e6, time.time()
            if heard is not None and self.state == 'starting':
                self.state = 'on'
            if r.off or heard is not None and ms - heard > 5000:   # POWER held; or the panel link, always busy, went silent
                self.save(r); self.save(r); self.state = 'off'; return
            fb = bytes(r.sub.lcd.fb)
            m = r.sub.p.mem; light = max(0, 64 - (m.get(0x88042, 0) | m.get(0x88043, 0) << 8) / 64) / 64      # D/A 1: 0 = brightest
            if fb != self.frame or light != self.light:
                with self.lock:
                    self.light = light; self.frame, self.seq = fb, self.seq + 1; self.lock.notify_all()
            if self.tuned:
                self.tuned = False; r.main_do('m.rf.set(a[0])', self.stations)
            if ms - hear >= 80:
                hear = ms; a = r.main_do('m.rf.audio()')
                if a != self.audio:
                    with self.lock: self.audio, self.seq = a, self.seq + 1; self.lock.notify_all()
            if ms - look > 500:
                look = ms; self.save(r)
                if self.state == 'on' and not self.want: a, b = r.main_do('m.peek(0x809ED0, 1) + m.peek(0x809EEA, 1)'); self.colours = freqmenu.stored({0xBC: a, 0xD6: b})
                self.speed = (ms - mark[1]) / 1000 / max(1e-3, now - mark[0]); mark = (now, ms)
            ahead = (ms - r0) / 1000 - (now - t0)
            if self.fast or ahead < -0.25 or ms < 6000:  # free running, too far behind to catch up, or booting: start counting here
                t0, r0 = now, ms
            elif ahead > 0:
                time.sleep(ahead)
        if self.quit or self.recolour: self.switch_off(r)
        self.save(r); self.save(r)

    def switch_off(self, r):
        """Leaving: hold POWER for the radio, because it stores its frequencies only when it is switched off."""
        if self.state != 'on': return
        t = time.time()
        for k in (KEYS): r.panel.key(k, False)
        r.panel.release(); r.run_ms(200); r.panel.key(7)
        while not r.off and time.time() - t < 6: r.run_ms(8)

    @staticmethod
    def event(p, e):
        t = e.get('t')
        if t == 'key' and e['k'] in KEYS: p.key(e['k'], bool(e['down']))
        elif t == 'turn' and e['k'] in KNOBS: p.turn(e['k'], max(-40, min(40, int(e['n']))))
        elif t == 'touch': p.touch(max(0, min(319, int(e['x']))), max(0, min(239, int(e['y']))))
        elif t == 'release': p.release()


def handler(s, port):
    hosts = {f'127.0.0.1:{port}', f'localhost:{port}'}

    class H(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *a): pass

        def reply(self, body, kind='application/json', code=200, **h):
            self.send_response(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            for k, v in h.items(): self.send_header(k.replace('_', '-'), str(v))
            self.end_headers(); self.wfile.write(body)

        def ours(self):
            """Only our own page: no other site may drive the radio through the browser."""
            o = self.headers.get('Origin')
            if self.headers.get('Host') in hosts and (o is None or o.removeprefix('http://') in hosts):
                return True
            self.reply(b'{}', code=403); return False

        def do_GET(self):
            if not self.ours(): return
            path, _, q = self.path.partition('?')
            if path == '/':
                self.reply((ROOT / 'webui.html').read_bytes(), 'text/html; charset=utf-8')
            elif path == '/screen':                       # waits for a frame newer than the page has
                s.seen_page = time.monotonic()
                have = int(q) if q.isdigit() else -1
                with s.lock:
                    s.lock.wait_for(lambda: s.seq != have or s.quit, 1)
                    f, n, au, li = s.frame, s.seq, s.audio, s.light
                self.reply(f, 'application/octet-stream', X_Seq=n, X_Audio=json.dumps(au), X_State=s.state.split(':')[0], X_Speed=f'{s.speed:.2f}', X_Light=f'{li:.3f}')
            elif path == '/voice.wav':
                import voice; self.reply(voice.wav(), 'audio/wav')
            elif path == '/look':
                self.reply(json.dumps(s.look | {'a': (s.want or s.colours)[0], 'b': (s.want or s.colours)[1], 'freq': [n for n, _ in freqmenu.choices()][:3], 'plain': list(looks.SOLID), 'gradients': list(looks.GRADIENT), 'accents': list(looks.ACCENT), 'glyphs': glyphs.NAMES, 'meters': list(meter.LOOKS), 'strips': list(strip.LOOKS), 'scopes': list(scope.LOOKS)}).encode())
            elif path == '/stations':
                self.reply(json.dumps(s.stations).encode())
            else:
                self.reply(b'{}', code=404)

        def do_POST(self):
            if not self.ours(): return
            n = min(int(self.headers.get('Content-Length', 0)), 10000)
            try:
                e = json.loads(self.rfile.read(n))
                if e.get('t') == 'speed': s.fast = bool(e['fast'])
                elif e.get('t') == 'stations': s.set_stations(e['list'])
                elif e.get('t') == 'look': s.set_look(e)
                elif e.get('t') == 'restart':
                    with s.lock: s.restart = True; s.lock.notify_all()
                else:
                    if e.get('t') == 'key': e['k'] = int(e['k']); e['down']
                    if e.get('t') == 'turn': int(e['k']), int(e['n'])
                    if e.get('t') == 'touch': int(e['x']), int(e['y'])
                    with s.lock: s.todo.append(e); s.lock.notify_all()
                self.reply(b'{}')
            except (ValueError, KeyError, TypeError, AttributeError):
                self.reply(b'{}', code=400)
    return H


def main():
    a = argparse.ArgumentParser(); a.add_argument('--port', type=int, default=8510); a.add_argument('--no-browser', action='store_true'); a.add_argument('--app', action='store_true')
    a.add_argument('--eeprom', type=Path, default=ROOT / 'state/eeprom.bin'); a = a.parse_args()
    s = Session(a.eeprom)
    srv = ThreadingHTTPServer(('127.0.0.1', a.port), handler(s, a.port)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f'http://localhost:{a.port}/'
    print(f'FTM-510D emulator: {url}  (Ctrl-C stops it)', flush=True)
    if not a.no_browser: webbrowser.open(url)
    import signal
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    t = threading.Thread(target=s.run); t.start()
    try:
        while t.is_alive():
            t.join(0.5)
            if a.app and time.monotonic() - s.seen_page > 60: raise KeyboardInterrupt     # the window was closed
    except KeyboardInterrupt:
        s.quit = True
        with s.lock: s.lock.notify_all()
        t.join(12)


if __name__ == '__main__':
    main()
