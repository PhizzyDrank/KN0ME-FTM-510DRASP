/* Panel (SUB): keeps the samples of Yaesu's voice recorder for the leveler (mods/c/level_panel.c): converter 0, input 1, 12 bits, 16,000 a second.  His interrupt runs all the time and drops
   them unless he records.  RAM 0x78000, which Yaesu neither uses nor clears: +4 how many so far, +20 the last 1024.
   This is the end of that interrupt: registers 1-5, 14 and 15 are his to spoil, and the flags are saved. */
__asm__(".global _sampled\n_sampled:\n mov.l #0x78000, r14\n mov.l 4[r14], r15\n add #1, r15\n mov.l r15, 4[r14]\n and #1023, r15\n mov.l #0x89022, r1\n movu.w [r1], r1\n"
        " add #-2048, r1\n shll #1, r15\n add r15, r14\n mov.w r1, 20[r14]\n mov.l #561184, r1\n bra.a _sampled_on\n");
