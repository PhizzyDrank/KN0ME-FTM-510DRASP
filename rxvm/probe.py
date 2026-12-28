"""Boot (or load) once, then try many input sequences at once, each in its own fork of the running radio."""
import os, sys, time


def steps(r, seq):
    """k4 tap key 4; h4 hold 1.3 s; t160,100 touch; T160,100 long touch; n0,2 turn knob 0 by 2; w500 wait."""
    p = r.panel
    for s in seq.split():
        c, a = s[0], s[1:]
        if c in 'kh':
            p.key(int(a)); r.run_ms(120 if c == 'k' else 1300); p.key(int(a), False); r.run_ms(350)
        elif c in 'tT':
            x, y = map(int, a.split(',')); p.touch(x, y); r.run_ms(200 if c == 't' else 1300); p.release(); r.run_ms(350)
        elif c == 'n':
            k, n = map(int, a.split(',')); p.turn(k, n); r.run_ms(200 + 10 * abs(n))
        elif c == 'w':
            r.run_ms(int(a))


def sweep(r, seqs, out, report=None, par=10):
    """Run every sequence from the present state; writes out/<sequence>.png; returns {seq: (screen changed, report)}."""
    base, res, live = bytes(r.sub.lcd.fb), {}, {}
    todo = list(seqs)
    while todo or live:
        while todo and len(live) < par:
            q = todo.pop(0); rd, wr = os.pipe(); pid = os.fork()
            if pid == 0:
                try:
                    steps(r, q)
                    ch = bytes(r.sub.lcd.fb) != base
                    with open(os.path.join(out, q.replace(' ', '_') + '.png'), 'wb') as f: f.write(r.sub.lcd.png())
                    os.write(wr, repr((ch, report(r) if report else None)).encode()[:60000])
                except BaseException as e:
                    os.write(wr, repr(('EXC', repr(e))).encode())
                os._exit(0)
            os.close(wr); live[q] = (pid, rd)
        q = next(iter(live)); pid, rd = live.pop(q)
        b = b''
        while (x := os.read(rd, 65536)): b += x
        os.close(rd); os.waitpid(pid, 0); res[q] = eval(b)
    return res
