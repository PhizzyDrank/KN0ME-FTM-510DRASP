# FTM-510D: update files and firmware

## Decoder
- FT-710/FTX-1 tool does NOT work (tags MA1/SB/CD vs MC/PC/ID/SR; and a different key).
- 510D cipher: position-additive, period **N=43** (index-of-coincidence spike), mod 256.
  Record stride 2064 = 48*43, so every record is key-aligned -> key depends only on (pos mod 43).
- Recovered key (by forcing each residue class into the Motorola S-record charset):
  key = [36,17,29,28,19,5,16,31,25,33,15,10,42,24,11,7,4,20,35,1,38,9,3,8,13,30,6,14,41,2,21,26,39,27,40,34,18,12,37,32,23,22,43]
- MAIN and SUB both decode **100%** to clean Motorola S3 records.
- Decoder: `firmware/sfl510d.py`.

## CPU / layout  (verified independently from the 510D images, NOT assumed from FTX-1)
- MAIN (hdr "MA1", body header line "AH089MAIN"): S3 image 0xFFE80000..0xFFFF9FFB, 1 segment (~1.5 MB).
- SUB  (hdr "SB",  body header line "AH089MSUB"): S3 image 0xFFC00000..0xFFFD7FFB, 7 segments (~4 MB).
- Flash map 0xFFC00000..0xFFFFFFFF + fixed-vector layout = **Renesas RX family** (RX6xx/RX7xx).
  Exact RX sub-model NOT pinned (would need register/ID confirmation). (FTX-1 was RX651 — not assumed here.)
- Model confirmed by strings: "YAESU FTM-510D", product code "APY510", APRS tables, CLN/MEM/SYSFTM510D.
- Role split: SUB is the UI/panel CPU — holds the whole menu tree (DISPLAY, TX/RX, MEMORY, SIGNALING,
  SCAN, GM, WIRES-X, CONFIG, DATA, APRS, SD CARD, OPTION, RESET, CLONE, SETUP MENU) and SD/file handling.
  MAIN is the radio application (APRS symbol names, callsign/version).

## DSP (C4FM-DSP, hdr "CD")
- Different structure (variable-length records, binary payload); not an S-record text stream. Not decoded.

## Check values (2026-12-25), tool: `firmware/seal.py`
- crc = CRC-32 (zlib) of the scrambled body (file from byte 576), then of four secret bytes 8B 52 2B D9; the header shows the CRC's bytes in REVERSE order.
  The reversal is why simple tries fail.
- Found without the updater's code: with the secret unknown, two files that share it still give a 32-bit relation. 120 ranges x 4 byte orders x 2 starts x
  0-512 unknown bytes: one match, the expected shape (body, 4 bytes). MAIN and SUB then each give the same secret on their own.
- seal.py rebuilds Yaesu's MAIN and SUB byte for byte, and a modified file opens again to exactly the patched image (test_seal).
- A second check value is INSIDE both images (found 2026-12-26): the last 4 bytes are zlib.crc32(all before, 0xFFFFFFFF), lowest byte first, blanks as FF; the 4 before are the
  start address. MAIN d63366b3, SUB 3c43942d. Most likely the boot loader starts only an image where it is right. seal.patch sets it; files made before that day must not be flashed.
- The gap (SUB 0xFFF83A26-0xFFFD7F78, no records in Yaesu's file) counts as FF in that value. If the updater does not empty it, leftovers of ours would make Yaesu's own SUB fail the
  check. So everything of ours there is balanced by four bytes (`mods/gap.bin`, kept by `mods/release.py`).
- Not known: what else the radio's updater checks. It is not in the files: they end at 0xFFFD8000 (SUB) and 0xFFFFA000 (MAIN), so it could not be run in the emulator.
  Builds made with `seal.py` are accepted by a real FTM-510D (2026-12-28).

## Receivers, voice chip and transmit (MAIN), from traces of the running firmware
- Receiver 2 always has the selected band, receiver 1 the other. PE4 = lower band selected. Synthesizers look like TI LMX2571 (R0 commits),
  LO = N*2*ref*(R5&3)/D; IF 55.85 (receiver 1) / 56.75 MHz (receiver 2); LO above the signal below 400 MHz, below it from 400 MHz.
- P02 / PA1 inputs = synthesizer lock (needed for squelch and transmit). ADC0: 1/3 noise, 2/4 signal strength (receiver 1/2).
- Volume: I2C 0x88, register 1 upper, 2 lower band; 0x75 = full. P73 low = audio on, P93 = receiver 1, PD0 = receiver 2.
- 0x8009E0/F0 bit 7 = transmitting (upper/lower). Panel key 15 (SUB P24) = PTT.
- Voice chip on SCI0, 32/96-byte packets, last byte = sum; PC1 chip ready, P50 request, P72 go, PC4 reset. Chip to MAIN: 9F version, A0 op =
  taken, 9E = transmission finished; reception A6 callsigns, A7 repeaters, A8, A9 data frames, AB end (MAIN adds 16 itself for the lower band: 0xFFEA9D3D;
  the chip sends A for both bands). MAIN to chip: 12 mode, 19 start, 18 stop. The callsign reaches the screen only after valid A9 data frames
  (ten bytes each, 03 and a sum at the end), so MAIN fills its record only then.
- C4FM-DSP_V0720.SFL has the same 43-byte additive scramble as MAIN and SUB: removing it gives a 16-byte header "AH071M000" 07 14 20
  (V07.20) and spaces. The other 179678 bytes still look random (chi-square 242 for 255, as random data; no repeated 8-byte blocks).
  Protected or packed? Not proven either way. Deflate and bzip2 leave a visible bias (chi 1734 and 558 on MAIN) and are ruled out; LZMA output
  looks just as random, but its stream starts with 00 and there is none near the start. No common unpacker accepts any of the first 64
  offsets. That leaves encryption (most likely) or an unusual packer. MAIN and SUB hold neither the 43-byte key nor AES tables, so the
  code that handles this file is not in them (probably a boot loader outside the update files, or the voice chip itself).
- FTX-1 for comparison: its IFDSP file had only the light scramble; under it is a plain image with DVSI's AMBE+2 codec in it.

## Pictures and colours (SUB)

- 2,424 pictures: 12-byte headers (u16 w, u16 h, u32 address, u8 format, 3 zeros) around 0xFFEFCD3C-0xFFF032F0. Format 0 = RGB565 pixels,
  1-24 = one byte a pixel, palette n at 0xFFEC41F4 + 512 (n - 1). `rxvm/pictures.py` writes them all out.
- Drawing: 0xFFF4F443 (x, y, header, -1 = no transparency) unpacks formats 1-24 at 0xFFF5F2FC, then copies at 0xFFF4F48F into the frame
  buffer (pointer at 377360 + 12). Rectangle restore: 0xFFF4F3C7.
- Frequency digits, 38x42: grey 0xFFF00480, blue 0xFFF00510, orange 0xFFF005A0 (PMG), red 0xFFF00630, white 0xFFF006C0. Small last
  digits 17x20 (0 2 3 5 6 7): white 0xFFEFF400. Blue, white and orange are the FTX-1's (0x633F, 0xFFFF, 0xFC00). They stay white on transmit.
- Blank flash: 345,426 bytes from 0xFFF83A26. MAIN and SUB code can be patched there.
- Hold MODE = WIRES-X search: command 19 with byte 3 = 1 (data; voice has 2), the request `5D 71 5F` inside, no stop command from MAIN.
- After a transmission MAIN resets the voice chip (PC4) and sends its next command 18 ms later. The chip's 9F must come before that, or
  MAIN collects nothing more for over a second.
- Menu texts: UTF-16 in MAIN, long and short form (for example 0xFFE8A557 FREQUENCY COLOR, short DISP COLOR).
