# What the FTM-510D's firmware can reach

2026-12-25. Read from the firmware and from what it does in the emulator. No real board was looked at.
**Seen** = the code or its behaviour shows it. **Likely** = a conclusion, not proven. The emulator cannot confirm what is soldered on the board.

## Panel processor (SUB)

| Part | How it is reached | Status |
|---|---|---|
| Backlight | analogue output 1 (0x88042), 12 bits. Code uses 65 levels, 64 = off. Yaesu's menu reaches 3 of them: 0, 30, 40 | Seen. How dark a level really looks is not known |
| Screen | 320x240, 65,536 colours, moved by DMA from external RAM | Seen |
| Touch, keys, knobs | analogue inputs 0-7, 18-20 and pins; one touch at a time | Seen |
| GPS | commands of a MediaTek receiver (`$PMTK...`): restarts, SBAS, datum, which sentences, a "stand still" speed limit (0.6 or 1.0) | Seen in the code; the emulator has no GPS |
| Bluetooth | a module with text commands (`AT+...`): scan, paired list, connect a hands-free headset, automatic reconnect, microphone on/off, microphone gain (only 8 is sent), speaker gain (only 11) | Seen in the code; which module is not known |
| Memory card | card controller is set up; folders for photos, recordings, JPG import, log | Seen |
| USB | the processor's USB block is switched on | Seen; what it is used for was not followed |
| Serial ports | body link 500,000 baud (SCI2); two more are open (SCI6 at about 115,200 and SCIF10) | Seen; which of GPS, Bluetooth and the data jack is on which was not followed |

## Body processor (MAIN)

| Part | How it is reached | Status |
|---|---|---|
| Supply voltage | analogue input 3 of converter 1; 0.1 V steps, shown from 4.0 to 16.9 V | Seen |
| A sensor with three limits | analogue input 4 of converter 1, made into a level 0-3 with hysteresis; the level feeds a flag in a routine that also switches two outputs | Perhaps temperature and the fan. Not proven |
| Signal strength and noise, both receivers | analogue inputs 0/1 to 0/4 | Seen |
| Body microphone socket keys | analogue input 0/6 | Seen |
| Two synthesizers (register map of a TI LMX2571), an 8-channel 8-bit analogue output chip, a switch register, two volume/tone chips | three-wire and I2C buses made from pins | Seen in the traffic; the chip names are likely |
| Voice chip | serial link at 1.5 Mbit/s. Its own firmware is not readable | Seen |
| Clock with date, settings memory (24-series EEPROM) | internal clock; I2C | Seen |

## When the supply is cut (ignition off, no POWER press)

- Menu settings, the brightness among them, are written to the EEPROM as soon as they are changed. Frequencies, mode, band, volume are not: they wait for switch-off.
- MAIN's supply sense pin (PC0) is also interrupt IRQ14. When it falls, the handler (0xFFF15EAB) writes one 128-byte page (0x80-0xFF) and stops: 0.74 ms on the emulator's bus.
  The result is the same as after the POWER key, except that bit 7 of 0xE9 stays set: likely "was on".
- With no reserve at all (dead at once) the last menu setting is there, the frequency goes back to the one of the last switch-off. How long a real radio's
  capacitors last is not known; the chip itself also needs some milliseconds to store a page.
- In the emulator: "Cut the supply" in the window, `Radio.cut(hold)` in code, `test_supply_cut`.

## Room for settings and code of our own (MAIN)

- The scope with memories (found 2026-12-27): 0xFFF14B14 makes a list of 21, or 11 when NARROW, in places 20-40 (25-35); place 30 is the one in use. Memory numbers, 16 bits by place, at 0x80A1FC (A) and
  0x80A24C (B), 40 words each; what follows B's, from 0x80A29C, is something else. First and last place at 0x800ABC, 0x800ABD, B's 16 further; the place being measured at 0x800AB8. The panel gets 61 levels
  at 0x8070CC and behind them the picture's kind: 0 frequencies, 1 the same NARROW, 2 and 3 memories. 0xFFEF4E33 turns a finger into a place. `mods/scopewindow.py` moves the 21 so that the picture is full.
- EEPROM 0xB2 (RAM 0x809EC6) and 0xA3 (0x809EB7): bytes Yaesu never touches, saved with the page above. 0xB2 is ours: bits 7-6 = 10 = valid, bits 5-4 the scope colour's upper part (turned by 2), bit 0 large names, bit 1 busy lock, bits 2-3 the glyph code's upper two bits (`mods/c/own.h`).
- RAM from 0x4418 up is neither used nor cleared by Yaesu; the busy lock keeps four bytes at 0x4800.
- Transmit: 0xFFF0D4EA starts it, 0xFFF0B417 says whether it may (1 = no), 0xFFF0D438 refuses with message 48. Messages: 34 bytes each from 0xFFE81161, the number at 0x809C20.
- Band records of 16 bytes from 0x8009E0; +12 bit 6 = squelch open whatever the tone, +13 bit 6 = open with the tone. 0x809BFF counts four a second.

## Screen off

There is no timer for the screen in MAIN's code. One place (0xFFEF260F) sets a flag that turns the backlight off, on a knob press in a mode the emulator has not reached; the same press or
another key clears it. APO (menu 36, automatic power off) is Yaesu's and is OFF unless chosen.

## What that makes possible

Changes to the panel or to settings only; none touches what the radio may transmit on.

| Idea | Uses | Size |
|---|---|---|
| Finer and lower dimmer | backlight | done, `mods/dimmer.py` |
| Voltage always in the strip | supply input | done, `mods/volts.py` |
| Low battery warning (strip turns red under a set voltage) | supply input | medium |
| Bluetooth microphone and speaker gain as settings | the two gain commands | small for another fixed value, medium as a menu; needs a real headset to judge |
| Show the sensor level | input 4 | small, but first it has to be proven what it measures |
| Voltage written into the GPS log | supply, card | large |

Not possible from here: anything inside the voice chip.

## Sound into the panel (found 2026-12-25)

- Panel converter 0 (S12AD, 0x89000), input 1 (result 0x89022), 12 bits, 16,000 samples a second: the voice recorder's input. Timer MTU6 starts it, from power-up on, whether or not he records.
- Interrupt 0xFFF35E69; all its ways end at 0xFFF36070. A sample is kept only while byte 0xE6D2 = 1 (recording). `mods/c/samples_panel.c` takes every sample at 0xFFF36070, for the voice leveler.
- Received sound is on it only while panel pin P21 is high. Real radio, 2026-12-26: without that the oscilloscope moved, but to something else; what that is was not found.
  The body's message sets the panel's sound switches (byte 0xE191, panel routine 0xFFF2DDE9): bit 3 = P21, 5 = P27 (sound on), 4 = P34, 2 = P83, 1 = PC5, 0 = P54.
  The body makes that byte at 0x809E8B. Its rule for bit 3 (0xFFF1D04F): recording (bits 4 and 5 of 0x808845) and neither band transmitting (bit 7 of 0x8009E0 / 0x8009F0).
  `mods/c/body_send.c` (route) adds: or the voice leveler is on. Read from the program; that this is enough on a real radio is still to be confirmed there.
- The microphones, read from the program 2026-12-26 and not measured on a radio. Two sockets, FRONT (panel) and REAR (body), as in Yaesu's VOX MIC. Body PD3 and PD6 choose what the
  transmitter gets: 11 front, 01 rear, 10 the data jack (likely), 00 none of them. The way of the microphones to the panel's input, always with P21 low:
  - front: panel PC5 (bit 1 of the byte). On while transmitting with the front PTT, and in VOX with VOX MIC = FRONT.
  - rear: panel P83 (bit 2) with body PD2 low. While transmitting only if the recorder is recording (0xFFF1DAC4, bit 4 of 0x808845); in VOX with VOX MIC = REAR (0xFFF1D58E).
  - receiving, VOX off: both shut. So the pictures cannot have shown speech there on the radio, whichever socket.
  Yaesu's recorder takes the microphone while transmitting when RECORDING > MIC is ON (bit 3 of 0x809EFE, tested at 0xFFF192C2); OFF makes it wait (bit 5 of 0x808845 instead of 4).
  VOX itself listens to another input, 0 (0xFFF376F1), and only when switched on. The pictures that used these switches were taken out on 2026-12-26.
- Bit 4 of the byte (P34) follows body P00, bit 5 (P27) sound on, bit 0 (P54) goes with the source at 0xFFF1D4AF; what it feeds was not found.
- Body P75 low is another request to transmit, most likely the data jack's; then the microphones stay shut (0x809E67 bit 5). The emulator had it low until 2026-12-26.
- EEPROM 0xC3 and 0xD3 look free in the code but Yaesu uses both.
- Band scope: the body turns each channel's strength (8 bits, 0x8004AF) into 0-10 with ten thresholds (0xFFF1CA7D upper band, 0xFFF1CA48 lower), and noise and weak stations into 0.
  Lists 0x8091CE and 0x809190, channel counters 0x800AC8 and 0x800AB8. The band waterfall that used them was taken out on 2026-12-26.
- Raising bit 18 of the word at 0x5BFA4 makes the panel redraw the band scope; its painter is 0xFFF458CB.
- The body decides on a long press at 0xFFF19614 (one second). Raw keys: 0x8076B9, bit 4 = scope key.
- EEPROM 0xA3 (RAM 0x809EB7) is ours: bit 7 = valid, bits 0-2 = the scope colour's lower part, 0-4 (colour = lower + 5 x upper, counted from the build's own; the panel's byte 0xE16A gets 1 = BLUE, Yaesu's, then the others), bits 3-6 = the glyph code's lower four bits, turned so that the former 0xA0-0xA4 mean "no glyph chosen". Read it only through `mods/c/own.h`. The glyph goes to the panel in bits 1-6 of 0xE169, bit 0 is large names; it is put into the start-up screen's message too (page 9, made at 0xFFECDB60-0xFFECDEF6).
- The setup menu's message (panel 0x5BFBC + 236, four lines of 36 bytes): bit 6 of a line's third byte = not shown. In a group of fewer than four items the lines behind its end keep the words of the group
  shown before, with that bit set; whoever reads the lines has to look at it, not at the text.
- LANGUAGE is item 126 in the menu tables, skipped at 0xFFF281F4, 0xFFF28242, 0xFFED6EFC and, by groups, as place 123 at 0xFFF2851C, 0xFFF2856A, 0xFFED6FFF; 0xFFF28434 moves the first line for it, and five places take one off the number. With `mods/glyphmenu.py` it is GLYPH and none of them skips; with the menu in plain words Yaesu's skipping stays.
- The panel keeps two bits of the tens above 9 when it writes a menu number (`sub #10; and #3`, eight places, `TENS` in `mods/helptext.py`): right up to 139, 140 became 100. Ours has three bits.
- The body writes 13 letters of an item's value for TRANSMIT POWER, 16 for most others (0x808D7E on): what stood in the last three stays.

## The light above the dial (found 2026-12-27; code, manual and emulator, not a radio)
- Yaesu's manual, page 24, calls it the mode indicator: blue VFO and M-GRP, green M-ALL, red M-AIR, M-VHF, M-UHF and OTHER, orange PMG. Three lights, each on or off: panel PC1 (0x8C02C bit 1) green, P82 (0x8C028 bit 2) blue, P80 (bit 0) red, set at 0xFFF2DE4C from 0xE163, bits 0-2. Which pin is which colour follows from that table.
- The body makes the number at 0xFFEC806B (receiver A selected) and 0xFFEC82FC (B), and stores it at 0xFFEC80D4 and 0xFFEC8365 in 0x80708E and its copy 0x807232.
- EEPROM 0x2B4-0x2B6 (RAM 0x800034-36) are ours: seven fields of three bits, each turned by Yaesu's colour, so that 0 is his. They lie in the page of the menu's settings, are saved at each change and cleared by a factory reset. Yaesu does not touch 0x2AA-0x2B6 (0x2B3 is STYLE, below) (code followed by base register; junk there changed nothing and was saved back intact).

## The picture on its way to the display, and STYLE (found 2026-12-29; code and emulator, not a radio)

- The panel paints into a picture of the whole screen at 0x704B000 (320 x 240, two bytes a point). On every page tried it is exactly what the display shows, the start-up screen included. Changed windows
  go into a queue (0x5C218) and are copied one at a time: 0x5BF94 holds the current one (x, y, width, height, address), 0xFFF4E9F1 starts the copy with 0xFFF51049.
- The other places he uses in the external RAM: 0x7000000 (what is under a pop-up), 0x7025800 (a copy of the screen), 0x7096000 to 0x70BB800 (windows that are not as wide as the screen, put together).
  0x7070800, right behind the picture, looks free but is not: the function list paints five rows below the screen's edge.
- STYLE (`mods/style.py`, `mods/c/style_panel.c`) turns DARK's colours into the look's there, into a second picture at 0x70C0000. That this memory exists follows from his own use of 0x7096000 (more than
  512 KB, so 1 MB); the panel tries it out before it uses it, and stays DARK if it is not there.
- EEPROM 0x2B3 (RAM 0x800033) is ours: 0xA0 + the look, 0 to 9; anything else is DARK. The panel gets it in the upper two bits of 0xE168 (the look's lower two) and of 0xE16B. The byte behind those, 0xE16C
  (body 0x807097), is not free: it is the number of the pop-up.
- A look is worked out by colour alone, except at soft edges (`mods/c/style_edge.c`, 2026-12-30): by its colour alone the half-bright point beside a letter came out lighter than a light page, or as dark as the
  letter, and the fine lines of a glyph ran full (seen on a real radio). Such a point is mixed anew from what its two sides become. Not in the pictures of the sound, which are redrawn all the time.
  A step in the setup menu takes about 50 ms longer with it (200 instead of 150, emulator); DARK is as before.
- On the light looks a glyph is a light drawing with a dark line round it (`lined()` in `mods/c/glyph_panel.c`), decided 2026-12-30: turned as the letters are, it was its own negative, a dark face with light
  eyes. It is painted when the page is, by the look of that moment; the menu covers the page, so leaving the menu after a change of STYLE paints it anew. The parts' direction in `mods/glyph_outlines.py`
  tells the outer lines from the holes.
- Panel RAM 0x7BF00 (the look on the display), 0x7C000-0x7C7FF (colours already worked out), 0x7C800-0x7CE3F and 0x7D000-0x7DC7F (five rows of the picture) are ours.

## Pictures of the sound under the frequency, VISUALIZER (2026-12-29; emulator, and found good on a radio)

- `mods/visual.py`, `mods/c/visual_panel.c`: painter at 0xFFE84000, table at 0xFFC99BEC; panel RAM 0x78820-0x79150, behind the samples of the leveler. at most 35 pictures a second in the place of the band scope.
- **A redraw asked for by the clock can stop the whole page** (real radio, 2026-12-29: frequency and meters stood still while a visualizer was open, menus worked). Yaesu takes over what the body has sent only in a
  round of the main loop that finds no redraw waiting (0x5BFA4, 8 bytes). The first build asked every 28 ms; a panel that needs longer than that for a picture never had such a round. The emulator needs a few ms,
  so a real panel is several times slower at this than it. Now the next picture is asked for only after a rest: at least four rounds, 8 ms and half the time the last one took. Found good on the radio the same day. Test: `Visual510D.test_slow_panel`.
- EEPROM 0x2B2 (RAM 0x800032) is ours: 0xA0 + the picture, 0 to 4; anything else is the band scope, as after a factory reset.
- 0xE16A is now colour + 20 x what is shown (`mods/c/visual.h`): 0 band scope, 1-4 pictures, 7 the activity view. MAIN and SUB must come from the same build.
- The received sound (P21) is asked for only while a picture is open. With VOX on it is not, for a microphone is on that input: the picture then lies still, as while transmitting and with the squelch shut.
- 0xFFEF4E33 (body) says which bar of the band scope a finger is on, 255 = none; two callers. With a picture there it is always none.

## Speed of the panel and the scope (found 2026-12-26)

- The display refreshes 70 times a second (command 0xB1, value 27). A picture goes from the external memory to it by DMA, by the wait states Yaesu sets about 13 bus cycles of
  48 MHz a point: 0.27 us, so 8 ms for the scope's 320 x 91 and 21 ms for the whole screen. Worked out from the registers, not measured on a radio.
- The sound pictures (taken out on 2026-12-26): 35 a second. Drawing one takes 2.6 to 4.9 ms of the panel's processor (was 4.9 to 9.3), so by this estimate the panel is a bit over half busy. If a real one is slower it
  leaves pictures out; nothing waits for them.
- The band sweep is Yaesu's: 61 channels, after each tuning he waits 5 ms (ten 0.5 ms ticks, the table at 0xFFE87795) for the receiver to settle: 0.3 s a sweep. Ten is the shortest
  wait he has in that table, and whether the receiver settles faster cannot be seen here. Too short a wait would smear strong stations over their neighbours.
  SCOPE SPEED (2026-12-27) gives 6 or 4 ticks instead, at 0xFFF0FFBA, which is common to all tuning: only with the scope open (bit 3 of 0x809F0F) and for the receiver that is not selected
  (0x8004BB: 0 or 16), which is always the one that sweeps. Each state above 4 keeps his time (100 ticks while transmitting). START SCAN does nothing while the scope is open, with his own program too.
- The emulator used to need 0.5 s a sweep. Its serial ports lacked the chip's second buffer (TDR and the shifter), so the body sat waiting inside an interrupt for each of the 220 bytes of a
  panel message. Corrected in `rxvm/rxcore/src/native.c`.

## Which receiver is selected

- Bit 6 of 0x809EFD (EEPROM 0xE9): 1 = A, 0 = B. It changes only when A/B really swaps them.
- EEPROM 0xD6 (RAM 0x809EEA) is ours: B's frequency colour, 0x80 + number, and bit 6 = LEVEL on; Yaesu only copies it with the page. 0xD3 looks free in the code but he uses it.
- Panel message: 0x807096/0x80723A, panel 0xE16B = the other receiver's colour.

## Room in the panel's flash, and the updater (2026-12-26)

- 142 of Yaesu's 2,424 pictures are never shown: the address of their header stands nowhere in the file, and the program never works one out from another. `mods/room.py` lists them and who uses
  which: about 35 KB are left (2026-12-27; `python3 mods/room.py` counts them). His file names all of it, so every update writes it. With noise in all of them the 97 known screens (227 pictures) looked the same.
- RAM 0x7B800-0x7FFFF of the panel stayed untouched by Yaesu on every screen tried and no code of his names it. It is NOT free: ours are level_panel.c 0x7B800, activity_panel.c 0x7B900, skin.c 0x7BE00,
  STYLE 0x7BF00-0x7CE3F and 0x7D000-0x7DC7F, help_panel.c 0x7DFF0, and `mods/c/outline.h` 0x7E000-0x7FFFF while it draws. Search mods/c for the address before using one: overwritten, the setup menu
  jumped by whole groups at single clicks (2026-12-30, never in a build.)
- Renesas (R01AN2184, table 3.2 and the block list; RX64M/71M flash manual, "Prohibition of Additional Programming"): flash is emptied in blocks of 32 KB below 0xFFFF0000, and what has been written
  must be emptied before it is written again. That the panel is of the RX72M/72N kind is inferred, from its 4 MB of flash and the RAM at 0x800000; the RX64M, 71M and 66N have the same blocks.
- So two parts of the gap are emptied by any update that works, because Yaesu's own bytes share their blocks: 0xFFF83A26-0xFFF87FFF and 0xFFFD0000-0xFFFD7F77. Open: 0xFFF88000-0xFFFCFFFF.
  A file must therefore name the whole gap: if it left it out and the updater emptied only the blocks a file names, old bytes would stay in the open part alone, and the check value inside
  would be wrong (worked out for blocks of 8, 32 and 64 KB; test_update_files tries them with our file). So `kept()` still holds. Since the final merge of 2026-12-26 nothing in RADIO uses the gap (mods/release.py).

## The voice leveler, the volume chips and the setup menu's tables (found 2026-12-26; code and emulator, not a radio)

- Volume: two chips at I2C address 0x88, by that and by Yaesu's table (0xFFE9032D) most likely NJU72341: 1 dB a step, 119 = 0 dB, 0 = mute. Every write goes through 0xFFEB777C (register 1 or 2, value, chip 0
  or 1); it returns 1 and writes nothing while the bus is busy. Register 1 = receiver 2, which has the selected band. 0x808756-0x808759 hold what he last wrote; he writes only what changed.
- Which receiver is heard: P73 low (amplifier), PD0 = receiver 2, P93 = receiver 1. Band records 0x8009E0 (upper) and 0x8009F0: byte 0 bit 7 transmitting, bit 4 AM; byte 7 bit 6 C4FM.
- Panel to body, 210 bytes, built at 0x30 and received at 0x8076B4: he fills it up to byte 81. Ours: 100 the loudness, 101 a counter. Only bit 7 of the first byte may be set, so seven bits a byte.
- Ours in RAM: body 0x48C0 (32 bytes), panel 0x7B800 (10 bytes).
- **To find out on a radio**: is the panel's input before the volume control? The emulator takes it so. Test: VOICE LEVELER on, a steady signal, turn the volume. The knob must work
  as usual. If loudness creeps, pumps or hardly follows the knob, the leveler works against its own correction: switch it off. Also unknown: how strong the input is; the aim starts at 200 of 2048 and follows by up to 15 dB.
- Near full volume there is nothing left to turn a weak voice up with: the chip ends at 0 dB.
- The setup menu has eleven tables with a row for each of the places 0-129 (`TABLES` in `mods/level.py`). One left short is not harmless: a function address is then read from the table behind it. The list ends
  at 128; 129 is DG-ID SETUP, a page reached another way.
- After power-on in the view by groups the group RESET opens at item 73, and others beside theirs: Yaesu's own fault, his unchanged firmware does it too. His starts are laid before the setting is read.

## When a C4FM caller's callsign is shown (found 2026-12-26; MAIN's code and the emulator, not a real voice chip)

- Menu 57 DIGITAL POPUP (0x80005B: 0 = OFF, 1-8 = 2 to 60 s, 255 = CONTINUE) must not be OFF. The callsign then stands in the frequency's place during the call and for that long after it.
- DN: MAIN shows nothing until the whole data field (A9 messages, numbered, 03 and a sum at the end) has come with 22 or 5E, then 61 or 62, at its start (or 4E; 5D with 6D, 76, 4D, 56). Long position data (47 64) alone shows nothing.
  Any A6-A9 of the round with bits 6-7 of its byte 6 set (an error), or an A9 missing, drops that round; the next one (0.8 s) can show it. VW: A6, A7 and A8 with 20 characters each are enough.
- The panel is told by bit 0 of 0x5C002 + band: a text stands in the frequency's place.

## Who is heard, in the body (found 2026-12-26 for mods/activity.py; code and emulator, not a radio)

- Band records 0x8009E0 (upper) and 0x8009F0: bytes 1-3 the frequency, byte 12 bit 1 C4FM is coming in, byte 13 bit 6 open with the right tone. The meter's 0-10: 0x800A9A and 0x800AAA.
- A caller's sign is turned into the panel's codes by 0xFFED42B2 (upper, to 0x808D34) and 0xFFED4586 (lower, 0x808D52), called from six places, in every round of a call. The text stays there afterwards.
  With DIGITAL POPUP OFF they are not called.
- 0xFFEE58A0 deals with a key that was pressed, its code at 0x809A90 (27 = the scope key), with all his conditions; 0x809AB3 holds the key events that wait (bit 5 pressed, bit 3 held); 0xFFEF5C79 alone is the scope key without most of them. That the scope is open: bit 3 of 0x809F0F, EEPROM 0xFB. 0x809A9B is the screen: 1 main, 7 with the scope, 25 setup menu. GM closes the scope.
- Holding DISP (bit 2 of 0x8076B9) does nothing in Yaesu's firmware on the main screen and the scope.
- EEPROM 0xC6 (RAM 0x809EDA) is ours: the activity view, and in its marker (upper four bits 10, 11, 12) the scope's speed (`mods/c/own.h`). 0xA7, 0xC5 and 0xD5 are free as well: named nowhere in his code, and they kept their values through all keys, menus, band changes and a supply cut.
- Ours in RAM: body 0x4900-0x4D5B, panel 0x7B900-0x7B9F5. The panel's byte 0xE16A has bit 7 set while the view is in the scope's place.

## When the voice chip gets your callsign and the spare fields (found 2026-12-27; MAIN's code and the emulator, not a real voice chip)

- Commands 06 (called, callsign), 07 (repeaters) and 08 (four spare fields) go out one after another when the radio starts (0xFFEA8F88, 0xFFEA8F96, 0xFFEA8FA4). Later only 06 comes again: with PTT, before 19 (transmit),
  when it has changed. 07 and 08 never do, so whatever we put into 08 has to be sent again by us.
- The last step before 19: 0xFFEAA51D for the upper band's transmission, its packet made at 0x801E42 and sent by 0xFFEB1BB4 (r1: what comes next); 0xFFEAB2B9, 0x801EA2 and 0xFFEB1C1F for the lower. Both copy to 0x808966
  (0xFFEB1C83, 0xFFEB1CB6). `mods/glyphmenu.py` sends 08 there when the glyph is another than the chip has (body RAM 0x4808).
