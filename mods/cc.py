"""C for the radio's two processors: rx-elf-gcc (built from GNU's sources into ~/.local/rx-elf).  build() gives the bytes for a fixed address and the
symbols; the result is kept in mods/build, so the compiler is needed only after a change."""
import hashlib, json, os, shutil, subprocess, tempfile, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
BIN = Path(os.environ.get('RX_GCC', Path.home() / '.local/rx-elf/bin'))


def build(name, at, big=False, names=None, defs=None):
    """name: mods/c/NAME.c.  names: addresses of outside functions and data.  Code only: constants belong in a table of their own, placed by the caller."""
    assert at % 8 == 0, 'the linker would move it'
    src = HERE / 'c' / f'{name}.c'; names, defs = names or {}, defs or {}
    key = hashlib.sha256(json.dumps([src.read_text(), [h.read_text() for h in sorted((HERE / 'c').glob('*.h'))], at, big, names, defs], sort_keys=True).encode()).hexdigest()[:16]
    kept = HERE / 'build' / f'{name}-{key}.json'
    try: text = kept.read_text()                                # read at once: another process may clear old ones away
    except FileNotFoundError: text = ''
    if not text:
        d = Path(tempfile.mkdtemp())
        try:
            flags = ['-mcpu=rx600', '-nofpu', '-Os', '-ffreestanding', '-I' + str(HERE / 'c'), '-fno-common', '-fno-jump-tables', '-Wall', '-Werror', '-mbig-endian-data' if big else '-mlittle-endian-data']
            flags += [f'-D{k}={v}' for k, v in defs.items()]
            run = lambda *c: subprocess.run([str(BIN / c[0]), *map(str, c[1:])], check=True, capture_output=True, text=True).stdout
            run('rx-elf-gcc', *flags, '-c', src, '-o', d / 'a.o')
            (d / 'l').write_text(f'SECTIONS {{ . = {at:#x}; .t : {{ *(P .text .text.*{'' if big else ' .rodata.cst*'}) }} /DISCARD/ : {{ *(.comment) }} .bad : {{ *(D D_1 D_2 B B_1 B_2 C C_1 C_2 .data .bss .rodata*) }} }}')
            run('rx-elf-gcc', *flags, '-nostdlib', '-nostartfiles', '-Wl,-T,' + str(d / 'l'), *[f'-Wl,--defsym=_{k}={v:#x}' for k, v in names.items()], d / 'a.o', '-lgcc', '-o', d / 'a.elf')
            bad = [l for l in run('rx-elf-objdump', '-h', d / 'a.elf').splitlines() if ' .bad ' in l and int(l.split()[2], 16)]; assert not bad, 'constants or variables in ' + name
            run('rx-elf-objcopy', '-O', 'binary', '-j', '.t', d / 'a.elf', d / 'a.bin')
            syms = {l.split()[2].lstrip('_'): int(l.split()[0], 16) & 0xFFFFFFFF for l in run('rx-elf-nm', d / 'a.elf').splitlines() if len(l.split()) == 3}
            kept.parent.mkdir(exist_ok=True)
            for old in kept.parent.glob(f'{name}-*'):          # not the new ones: another radio may be starting with another look
                try:
                    if time.time() - old.stat().st_mtime > 86400: old.unlink()
                except FileNotFoundError: pass                 # renamed or cleared by another process in between
            new = kept.with_suffix(f'.{os.getpid()}'); text = json.dumps({'code': (d / 'a.bin').read_bytes().hex(), 'at': {k: v for k, v in syms.items() if k not in names}}); new.write_text(text); os.replace(new, kept)
        finally: shutil.rmtree(d)
    r = json.loads(text); return bytes.fromhex(r['code']), r['at']
