# KN0ME-FTM-510DRASP

Unofficial firmware for the Yaesu FTM-510DRASP, and the emulator it is tested in.

**Just want it on your radio?** Use the [web patcher](https://phizzydrank.github.io/fine-firmwares/#ftm-510d). This repository is the source, for building on top of it.

## What it adds

- Every screen in one design at the display's full resolution, and a setup menu in plain words that explains each item
- Ten looks for the whole screen, five dark and five light: STYLE, menu 3
- Four live pictures of the received sound under the frequency: VISUALIZER, menu 9, shown with the SCOPE key
- 36 frequency colors, one for each receiver; colors for the band scope and the light above the dial
- Band scope that fills the screen at the first and last memory, and can run faster
- The last four transmissions on a frequency: hold DISP
- Large channel names, busy channel lockout, a voice leveler, 11 brightness steps, the supply voltage always on top
- 44 glyphs, shown at start-up and sent with your callsign on C4FM
- Receives 21-999.99 MHz, without the US cellular bands. The radio's filters are made for 108-550 MHz
- Transmits on 137-174 and 400-480 MHz, the widest range in Yaesu's own firmware

## Before you flash

Use at your own risk: a failed update can damage the radio. Back up your channels and settings first, use a steady supply, and always flash MAIN and SUB together. It can transmit outside the ham bands; staying where you are licensed is up to you.

The voltage readout is corrected to match one radio and may read about 2 % high on another. Yaesu's over-voltage check uses the same number (`mods/volts.py`).

## Build it

You bring Yaesu's files; none are included. See [docs/BUILDING.md](docs/BUILDING.md).

```bash
sh r.sh mods/release.py    # the update files, into build/
sh run.sh                  # the emulator, at http://localhost:8510/
sh r.sh test_radio.py      # the tests
```

Nothing here talks to a radio.

## What is where

| Folder | What |
|---|---|
| `mods` | The changes: one Python file for each, the C they use in `mods/c`. `looks.py` puts them together, `release.py` makes the update files |
| `firmware` | Opens and seals Yaesu's update files, and notes: [the files](firmware/FINDINGS.md), [the hardware](firmware/HARDWARE.md), [limits and hidden features](firmware/HIDDEN.md) |
| `rxvm` | The emulator: both processors and what is around them. `rxvm/rxcore` is the processor core |
| `webui.py`, `webui.html` | The emulator's window |
| `test_radio.py` | The tests |

## Credits

By KN0ME and Claude. The processor core is the GNU simulator's (changes: [PATCHES.md](rxvm/rxcore/PATCHES.md)). The letters are from Roboto.

## License

[GPL-3.0](LICENSE). It covers what is in this repository, not Yaesu's firmware. The Roboto font has [its own](mods/fonts/OFL-Roboto.txt). Not affiliated with Yaesu.
