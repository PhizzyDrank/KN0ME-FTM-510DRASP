/* The activity view (mods/activity.py): who was heard on this frequency, in the lower half of Yaesu's band scope screen.  Needs own.h.
   Its byte (view(), own.h).  Yaesu's scope screen can be opened and closed only from the main screen, so what the menu chose waits until that is there. */
#define VIEW_ON 1
#define VIEW_OPEN 2
#define VIEW_CLOSE 4
#define VIEW_BEFORE 8
#define SCOPE_OPEN (OWN_AT(0x809F0F) >> 3 & 1)           /* Yaesu's, saved by him */
#define SCREEN_NOW OWN_AT(0x809A9B)                      /* 1 main screen, 7 the same with the scope, 25 the setup menu */
#define ON_MAIN (SCREEN_NOW == 1 || SCREEN_NOW == 7)

/* One row of the list, sent in place of the scope's 61 levels, a row a message (about 20 a second).  No byte is above 191: from 240 up they are signals to the panel. */
#define ROWS 4
#define BARS 50
#define LETTERS 10
struct sent { unsigned char row, kind, count, name[LETTERS], bars[BARS / 2], none[22], check; };      /* row: 0x50 + number; kind: 0 no such row, else below, + 16 while it is heard; name: Yaesu's panel codes; bars: 0-10, two a byte */
enum { FM = 1, AM, C4FM, NAMED };
static inline int check(const volatile unsigned char *p) { int n = 0x2A; for (int i = 0; i < 60; i++) n = n * 3 + p[i]; return n & 127; }
