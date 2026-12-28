# Hidden features of the FTM-510D firmware (export edition)

Everything here was done in the emulator. Nothing was tried on a real radio.

## Seen running, with emulated buttons only

Held while switching on (all pairs of the panel keys and PTT were tried, and groups of three; MAIN's own list at 0xFFF16807 also has five entries):

| Keys | Result | Stored |
|---|---|---|
| FUNC + MODE | X-REPEATER on the start screen, X-RPT in the strip | yes |
| FUNC + GM | supply voltage in the strip | no |
| MODE | WIRES-X PDN | yes |
| MODE + GM | WIRES-X start screen stays | yes |
| FUNC + BAND | the setup menu as a grid of 15 categories, or back to the list | yes |

FUNC + BAND was tried again on 2026-12-26, on Yaesu's firmware and on ours: it works when the radio is switched on with POWER, not when the supply comes back by itself.

The FUNC + GM mode also listens for factory codes. They are left out here on purpose: some change calibration or region settings of a real radio.

## Seen running, but only with memory or firmware changed in the emulator

- Adjustment items 00-09: REFERENCE, TUNE, POWER, DEVIATION, DCS DEV, CTCSS DEV, SMETER, SQL, BATTERY, DSP TX. ADC OFFSET is in the table
  but did not draw. The button that steps through the items was not found.
- Strip labels A-ADJ, FACTRY, AUTO-A, ASP, S-DX (flags 0x809E8E.4, 0x809F0D.7, 0x809EFC.3, 0x809F0F.5, 0x809F0C.0).
- LANGUAGE is in the menu table but not shown; EEPROM 0xEA bit 0x40 gives Japanese menus. Its place is the menu GLYPH with `mods/glyphmenu.py`.
- Edition byte 0xFFE8FE72: 1 = this file (export), 2 = Japanese radio (starts on 145/433 MHz, Japanese menus), 0 or 3 = "Region ERR".
- Region numbers 0-15 inside the export edition give three sets of defaults. Tuning (20 frequencies, three sets plus edition 2): the same,
  108 to 550 MHz accepted, 300 and 380 included. PTT accepted at: export 143.5-149 and 425-455, not 223; edition 2 only 145 and 435 of the nine tried.
- Mode badges DMR (7) and WFM (3): the panel draws them if told to. MAIN sends DMR only if its C4FM type is forced to 4; every direct write
  found stores 2. No sign was found of a DMR mode behind the badge.

## From the code only

- A-ADJ is set at power-on by a value and a byte '0' that no key gives; probably a factory test connection (0xFFF16BC1).
- "Remote Evasion Mode" (0xFFE82EA8) is drawn by 0xFFED2078. It was not made to appear.

## Not covered

Not every picture or screen was matched with the code that uses it, so more may be there.

## Receive limits (found 2026-12-27; tried in the emulator)

- Five bands, upper limits at 0xFFE87CF0, lower ones at 0xFFE87D5F, three bytes each (8 in front = 5 kHz more): 108-136.995, 137-174, 174-399.995, 400-550, and 550-999.995, which nothing uses.
  Frequencies above 550 go to the fourth band. `mods/rxrange.py` raises its upper limit to 999.995. The digits have no room for more.
- Below 108 MHz: 0xFFEF38C2 refuses a typed 0.. and 100-107 before the limits are looked at. `mods/rxrange.py` passes that by and lowers the first band's limit to 21. All of it is the air band to Yaesu's program (AM, 25 kHz steps).
- 0xFFF0DE30 picks the synthesizer's divider from 13; the largest is 40, for 50.75 MHz and up. For 48 and 56 the mod raises register 6 (0x80A55A) at 0xFFF0E31A. The chip's oscillator, 4300-5376 MHz, ends that at 21 MHz.
- 0xFFF0A30B is one channel step up or down (0x809E5E bit 3 = down), 0xFFF0B3A0 says whether a frequency is refused, 0xFFF0F94B sets filters and synthesizer for every frequency, wherever it comes from.
- A memory is tuned without that check, with Yaesu's own program too: one with 600 or 840 MHz in it, however it got there, is received.
- 0xFFF0EE7A gives the voltage that tunes the filters: 100-199 MHz from 0xFFE87717, 400-549 from 0xFFE8774A, one place for 2 MHz; 0 for 200-399.

## Transmit limits (found 2026-12-26; tried in the emulator by tuning on the keypad and pressing PTT)

- Upper limits at 0xFFE87C90, lower ones at 0xFFE87CFF: 16 regions, three bytes each, for 2 m and then for 70 cm. The region is the lower half of 0x809EB4.
- Yaesu's own widest set is 137-174 and 400-480 MHz (region 0). `mods/txrange.py` gives it to all sixteen; tried for 0, 1, 3 and 9. 136.9, 174.1, 223, 399.9 and 480.1 MHz stay refused.
- How well a real transmitter works, and how clean it is, far outside the amateur bands is not known from here.
