# Building

Made and tested on a Mac with Apple's command line tools and Python 3.15. Linux should work but has not been tried.

## 1. Yaesu's files

Download the EXP update, version 1.10, from the FTM-510DRASP page on yaesu.com and put these two into `firmware/`:

- `FTM-510D_MAIN_EXP_V0110.SFL`
- `FTM-510D_SUB_V0110.SFL`

## 2. Python

```bash
python3.15 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## 3. The emulator's core

```bash
sh rxvm/rxcore/build.sh
```

## 4. A compiler for the radio's processors

The C in `mods/c` needs GCC for Renesas RX. Used here: binutils 2.47 and GCC 15.3.0 from GNU, in `~/.local/rx-elf`. Another place goes into `RX_GCC` (its `bin` folder). Build binutils first, with the same `--target` and `--prefix`, then GCC, in a folder of its own:

```bash
../gcc-15.3.0/configure --target=rx-elf --prefix=$HOME/.local/rx-elf --enable-languages=c --without-headers --with-newlib --disable-nls --disable-shared --disable-threads --disable-libssp --disable-libquadmath --disable-libgomp --disable-libatomic
make all-gcc all-target-libgcc && make install-gcc install-target-libgcc
```

It runs only when something changed; the results are kept in `mods/build`.

## 5. The update files

```bash
sh r.sh mods/release.py
```

Without changes of your own, `build/` then holds exactly the release (SHA-256):

| File | |
|---|---|
| MAIN | `cfb9cc05c193efa37026365ea7dac2e2519af2e338f3bf6970ac06dfe8d01025` |
| SUB | `9cd11f57bae55a7d20815691402f1e0bdff8c138c9c8edfcb0130dcb1937359a` |

Another compiler version can give other bytes that do the same. How to put the files on a radio is on the [patcher's page](https://phizzydrank.github.io/fine-firmwares/#ftm-510d). Always flash both.

## Try a build before a radio sees it

```bash
FTM_FILES=build sh run.sh
sh r.sh test_radio.py
```

The emulator skips the radio's boot loader and has no real receiver, so passing there does not prove that a radio starts or hears.

## Adding a change

A mod is a Python file in `mods` with `runs(rom)` for the panel (SUB) or `main_runs(rom)` for the body (MAIN). It returns places, the bytes expected there and the new ones; a place that is not as expected stops the build. Add it in `mods/looks.py` and switch it on in `RADIO` in `mods/release.py`. `mods/dimmer.py` is a small one to start from.

## Back to Yaesu's 1.10

Do not flash Yaesu's own SUB over this firmware: it leaves parts of the memory unnamed, and what stays behind there can make the start-up check fail. This makes a SUB that names everything:

```bash
sh r.sh mods/release.py --rescue
```

Flash both files from `build/rescue-yaesu-1.10`. Worked out from the files; not tried on a radio yet.
