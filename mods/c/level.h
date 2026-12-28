/* LEVEL: what the panel (level_panel.c) tells the body (level_body.c), in two bytes of the panel's 210-byte message that Yaesu leaves 0 (he fills it up to byte 81).
   A byte of the message has seven bits. */
#define LEVEL_LOUDNESS 100                               /* of the last block: 8 steps for a doubling of the sound, 0.75 dB each; 0 = silence */
#define LEVEL_COUNT 101                                  /* goes up by one with each block */
#define LEVEL_BLOCK 256                                  /* samples, 16 ms */
