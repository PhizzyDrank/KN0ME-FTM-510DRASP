/* What stands below the frequency on the page of the SCOPE key, and the band scope's colour, in one byte to the panel (0xE16A): colour + 20 x picture, so never above 191 (from 240 up they are signals).
   Pictures: 0 Yaesu's band scope, 1 to 4 those of the received sound (mods/visual.py), 7 the activity view (mods/activity.py). */
#define PICTURE_STEP 20
#define PICTURE_VIEW 7
#define FROM_BODY (*(volatile unsigned char *)0xE16A)
#define PICTURE (FROM_BODY / PICTURE_STEP)
#define SCOPE_SHADE (FROM_BODY % PICTURE_STEP)
