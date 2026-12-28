"""The rest of the menu words in MAIN, in Yaesu's own places and lengths: the lines and choices inside an item, the pop-ups, the questions, and the function list's short names.
Left as they are because their meaning is not sure: 'Busy Error', 'RX FREQ Error', 'Rx Frequency Error', 'No Memory', 'Deactivate Set', 'PMG MEMORY Over Write' and the remote-control ones."""
import re
MAIN, STEP, SHORT = 0xFFE80000, 0x44, 0xFFE8C79B                     # SHORT: item 2's, 16 letters UTF-16 and the length
LETTERS = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~'
POPUP, QUESTION, BOX = 0xFFE81161, 0xFFE80CBB, 34                    # kind (3 and 7 one line, 5 and 9 two), ?, length, length, 15 + 15 letters
coded = lambda t: bytes(100 if c == ' ' else LETTERS.index(c) for c in t)
wide = lambda t: t.encode('utf-16-be')
# from one text to the next, letters there are, now, then ('' = stays).  Labels stand left, choices in the middle
CELLS = '''
10 9 VOX,DELAY,VOX MIC > VOX LEVEL,HOLD TIME,WHICH MIC
24 12 SUB BAND,SUBBAND MUTE > SHOW IT,AUTO MUTE
12 12 FRONT TONE,REAR  TONE,REAR  OUT,AESS  PHASE > ,REAR TONE,REAR VOLUME,REAR DELAY
9 9 OFF,FLAT,HI PITCH,LO PITCH,BPF,1KHz LPF,700Hz LPF > ,,BRIGHT,DEEP,MIDDLE,TO 1 kHz,TO 700 Hz
12 12 PMG TIMER,PMG CLEAR,PMG HOLD > RESUME AFTER,REMOVE ALL,SHOW BAR FOR
12 12 OFF,2nd PTT,GM,REC/STOP,SCAN,HOME CH,RPT SHIFT,REVERSE,TX POWER,SQL OFF,T-CALL,VOICE,D_X,WX,STN LIST,MSG LIST,REPLY,MSG EDIT,DW > ,,GROUP MON.,RECORD,,,SHIFT,SWAP TX/RX,,,TONE CALL,SAY FREQ,MODE (D_X),WEATHER,STATIONS,MESSAGES,,WRITE MSG,WATCH HOME
10 9 BAND,MIC > RECEIVER,MY VOICE
12 12 MAIN,SUB,MAIN+SUB > UPPER,LOWER,BOTH
9 9 RX CODE 1,RX CODE 2,TX CODE 1,TX CODE 2 > MY CODE 1,MY CODE 2,TO CODE 1,TO CODE 2
12 12 MANUAL,PRESET > AS TUNED,STORED ONE
10 9 SPEED,OUTPUT,WP FORMAT,WP FILTER > ,SEND OUT,CALL SIGN,STATIONS
12 12 OFF,GPS OUT,PACKET,WAYPOINT > NOTHING,OWN GPS,PACKETS,STATIONS
12 12 NMEA 9,NMEA 8,NMEA 7,NMEA 6 > LAST 9,LAST 8,LAST 7,LAST 6
12 12 ALL,MOBILE,FREQUENCY,OBJECT/ITEM,DIGIPEATER,VoIP,WEATHER,YAESU,OTHER,CALL RINGER,RANGE RINGER > ,,,,RELAYS,,,,,FRIENDS,NEAR ME
12 12 ALL,MOBILE,FREQUENCY,OBJECT/ITEM,DIGIPEATER,VoIP,WEATHER,YAESU,OTHER PACKET,CALL RINGER,RANGE RINGER > ,,,,RELAYS,,,,NON-APRS,FRIENDS,NEAR ME
12 12 MAIN BAND,SUB BAND,THIS BAND,OTHER BAND > ALWAYS UPPER,ALWAYS LOWER,NOW UPPER,NOW LOWER
10 9 APRS,DATA > ,DATA JACK
10 9 APRS,DATA,TX > ,DATA JACK,WHILE TX
12 12 RX BAND,TX/RX BAND > ITS OWN,BOTH
13 12 Mic-E,POSITION,WEATHER,OBJECT,ITEM,STATUS,OTHER,RANGE LIMIT,ALTNET > ,,,,,,NON-APRS,MAX RANGE,OTHER NETS
13 12 TX BEACON,TX MESSAGE,RX BEACON,RX MESSAGE,MY PACKET,CALL RINGER,RANGE RINGER,MSG VOICE > SENT BEACON,SENT MESSAGE,NEW BEACON,NEW MESSAGE,MINE RELAYED,FRIENDS,NEARER THAN,READ ALOUD
10 9 POSITION,DISTANCE,SPEED,ALTITUDE,BARO,TEMP > ,,,,PRESSURE,
13 12 AMBIGUITY,SPEED/COURSE,ALTITUDE > BLUR,,
9 9 OFF,1 digit,2 digits,3 digits,4 digits > EXACT,,,,
9 9 SELECT,TX RATE,TEXT > USE TEXT,HOW OFTEN,
12 12 AUTO,INTERVAL,PROPORTIONAL,DECAY,LOW SPEED,RATE LIMIT > ,EVERY,FEWER HOPS,SLOW IF IDLE,IDLE BELOW,AT LEAST
13 12 REPLY,CALLSIGN,REPLY TEXT > AUTO REPLY,ONLY TO,TEXT
10 9 SORT,FILTER > SORT BY,SHOW ONLY
12 12 STATUS,LOW SPEED,HIGH SPEED > USE TYPE,,
9 9 NORMAL,TONE SQL,DCS,RX-TSQL,RX-DCS > OFF,TONE,,TONE RX,DCS RX
'''
WIDE = '''
BEACON|POSITIONS
MESSAGE|MESSAGES
MY PACKET|MY OWN
WRITE TO SD|SAVE TO CARD
READ FROM SD|LOAD FROM CARD
'''
POPUPS = {0: 'Not finished', 4: 'Done', 8: 'Transmitting|not possible', 9: 'Sending|stopped', 10: 'Picture failed', 11: 'Search stopped', 21: 'Data transfer|was canceled', 28: 'TOO HOT',
          29: 'Picture|stopped', 30: 'Cannot write|to the card', 31: 'Card is full', 32: 'No file found', 33: 'Picture data|not readable', 34: 'Enter your|call sign', 38: 'Press PTT|to upload',
          39: 'No memory card', 45: 'No saved setup', 46: 'Erasing|channels...', 48: 'Transmitting|not possible', 53: 'Done', 54: 'Recording done', 55: 'Emergency|recording done', 56: 'Playing done',
          57: 'Emergency|playing done', 58: 'Erased', 59: 'Emergency|rec. erased', 85: 'Cannot erase|the card', 86: 'Add to the|quick menu', 87: 'Home channel|watch on',
          88: 'DUAL RECEIVE|Start', 89: 'S-meter sort|off', 90: 'S-meter sort|on', 97: 'Home channel|watch on', 98: 'Home channel|watch off', 100: 'Copy to lower'}
QUESTIONS = {'ALL STATION|DELETE': 'DELETE ALL|STATIONS?', 'ALL MESSAGE|DELETE': 'DELETE ALL|MESSAGES?', 'CLEAR ALL REC|DATA': 'DELETE ALL|RECORDINGS?', 'FACTORY RESET': 'FACTORY RESET?', 'PRESET': 'SAVE MY SETUP?',
             'RECALL PRESET': 'LOAD MY SETUP?', 'MEMORY CH RESET': 'ERASE ALL|CHANNELS?', 'MEMORY CH SORT': 'SORT CHANNELS?', 'APRS RESET': 'RESET APRS?', 'MEMORY CH DATA|Only': 'CHANNELS ONLY',
             'SETUP Only': 'SETTINGS ONLY', 'OVER WRITE?': 'REPLACE IT?', 'FORMAT?': 'ERASE THE CARD?', 'DELETE MEMBER': 'DELETE MEMBER?', 'DELETE GROUP': 'DELETE GROUP?', 'Write to SD': 'SAVE TO CARD?',
             'Read from SD': 'LOAD FROM CARD?', 'ALL MSG DELETE': 'DELETE ALL|MESSAGES?', 'ALL PICT DELETE': 'DELETE ALL|PICTURES?', 'OVER WRITE HOME': 'REPLACE THE|HOME CHANNEL?', 'PMG MEMORY|CLEAR': 'REMOVE ALL|PMG CHANNELS?'}
# 4, 8, 25, 26, 28, 45, 46 and 76 show their value beside the name: 5 letters
SHORTS = {3: 'FREQ COLOR', 5: 'GPS SCREEN', 7: 'GPS/TIMER', 8: 'POWER', 9: 'AMS SENDS', 10: 'MIC LEVEL', 12: 'DTMF ON TX', 13: 'TX LIMIT', 14: 'WIDE VW', 15: 'FM WIDTH', 17: 'LOWER RX', 18: 'SOUND', 19: 'HOME CH',
          20: 'MEM LIST', 21: 'DIAL LIST', 22: 'PMG', 23: 'KEY BEEP', 24: 'BANDS USED', 25: 'A-SFT', 26: 'SHIFT', 27: 'SHIFT SIZE', 28: 'SWAP', 29: 'MIC KEYS', 30: 'SET CLOCK', 31: 'DATE STYLE', 33: 'STEP',
          34: 'OWN NOISE', 35: 'UNITS', 36: 'AUTO OFF', 37: 'GPS MAP', 38: 'GPS SOURCE', 39: 'GPS TRACK', 40: 'REC WHAT', 41: 'RECORD', 42: 'FRONT SPKR', 43: 'SEND DTMF', 44: 'DTMF NOS.', 45: 'T/DCS', 46: 'TONE',
          47: 'MIXED TONE', 48: 'CALL CODES', 49: 'HI TONE', 50: 'CALL BELL', 51: 'WX ALERT', 53: 'WATCH HOME', 54: 'HOME EVERY', 55: 'HOME PTT', 56: 'AFTER SCAN', 57: 'CALLER', 58: 'SEND GPS', 59: 'END BEEP',
          60: 'PAIRED', 61: 'RANGE BELL', 63: 'SAVED', 65: 'ROOM ORDER', 66: 'ROOM NAMES', 67: 'DEL ROOM', 69: 'DATA PORT', 70: 'DATA RX', 72: 'DATA WAITS', 73: 'APRS MODEL', 74: 'APRS SHOWS', 75: 'APRS TEXTS',
          78: 'APRS NEWS', 79: 'APRS BELLS', 80: 'FRIENDS', 81: 'APRS DELAY', 83: 'POS DETAIL', 84: 'BCN TEXT', 85: 'BCN TIMING', 86: 'APRS RELAY', 87: 'OWN PATH 1', 88: 'OWN PATH 2', 89: 'OWN PATH 3', 90: 'OWN PATH 4',
          91: 'LONG PATH1', 92: 'LONG PATH2', 93: 'APRS CALL', 94: 'MSG GROUPS', 95: 'AUTO REPLY', 96: 'POS FROM', 97: 'TYPE POS', 98: 'MAP SYMBOL', 99: 'MY STATUS', 100: 'SMART BCN', 101: 'APRS ORDER', 102: 'APRS VOICE',
          103: 'STATIONS', 104: 'MESSAGES', 105: 'SEND BCNS', 106: 'BEACON NOW', 107: 'BACKUP', 108: 'CARD SPACE', 109: 'ERASE CARD', 110: 'IMPORT PIC', 112: 'VOICE UNIT', 113: 'VOICE REC', 114: 'TRACK', 115: 'VOICE PLAY',
          116: 'VOICE STOP', 117: 'VOICE DEL', 118: 'SAY FREQ', 119: 'COPY TO', 120: 'COPY FROM', 121: 'MY CALL', 122: 'ERASE MEM', 123: 'RESET APRS', 124: 'SAVE SETUP', 125: 'LOAD SETUP', 126: 'VERSION', 128: 'FACT RESET', 129: 'HOLD BAND'}


def cells(rom, step, room, now, then):
    """where these texts stand one after another in the menu's tables, and what takes their place"""
    part = bytes(rom[0x50D0:0x6D00]); hits = []
    for x in re.finditer(re.escape(coded(now[0])), part):
        best = None
        for lead in range(room - len(now[0]) + 1):
            c = [part[x.start() - lead + step * i:][:room] for i in range(len(now))]
            t = [''.join(' ' if v == 100 else LETTERS[v] if v < len(LETTERS) else '\0' for v in b) for b in c]
            if [v.strip() for v in t] != now: continue
            skew = sum(abs(len(v) - len(v.lstrip()) - len(v) + len(v.rstrip())) for v in t); left = all(v[0] != ' ' for v in t)
            if best is None or (not left and skew < best[0]): best = skew if not left else -1, x.start() - lead, left, c
            if left: break
        if best: hits.append(best)
    assert hits, now
    for _, at, left, c in hits:
        for i, w in enumerate(then):
            if w: assert len(w) <= room, w; yield MAIN + 0x50D0 + at + step * i, c[i], coded(w.ljust(room) if left else w.center(room))


def box(rom, a, text):
    lines = text.split('|'); assert len(lines) < 3 and all(len(l) < 16 for l in lines), text; old = bytes(rom[a - MAIN:a - MAIN + BOX]); assert old[0] in (3, 5, 7, 9), old
    lines += [''] * (2 - len(lines)); kind = (3 if old[0] < 6 else 7) + (2 if lines[1] else 0)
    return a, old, bytes([kind, old[1], len(lines[0]), len(lines[1])]) + b''.join(coded(l).ljust(15, b'\0') for l in lines)


def said(rom, a):
    b = rom[a - MAIN:a - MAIN + BOX]; return '|'.join(''.join(' ' if v == 100 else (LETTERS + '\0' * 200)[v] for v in b[s:s + n]) for s, n in ((4, b[2]), (19, b[3])) if n) if b[0] in (7, 9) and b[2] < 16 and b[3] < 16 else ''


def runs(rom):
    """[(address, old, new)] with what stands in rom, which may already have mods/names.py's names"""
    out = []
    for l in CELLS.strip().split('\n'):
        head, then = l.split(' > '); step, room, now = head.split(' ', 2); now, then = now.split(','), then.split(','); assert len(now) == len(then), l; out += cells(rom, int(step), int(room), now, then)
    for l in WIDE.strip().split('\n'):
        now, then = l.split('|'); area = bytes(rom[0x5BF0:0x6720]); i = area.find(wide(now)); assert i > 0 and area.find(wide(now), i + 1) < 0, now
        n = max(len(now), len(then)); old = area[i:i + 2 * n]; assert old[2 * len(now):] == wide(' ' * (n - len(now))), (now, old); out.append((MAIN + 0x5BF0 + i, old, wide(then.ljust(n))))
    assert all(len(l) < 15 for t in POPUPS.values() for l in t.split('|'))          # the pop-up is 14 letters wide, the question 15
    out += [box(rom, POPUP + BOX * i, t) for i, t in POPUPS.items()]
    area = bytes(rom[0x3000:0x7000])                     # his slips: KHz in the tuning steps, and Bluetooth's Not Conncted
    for x in re.finditer(re.escape(wide(' KHz')), area): out.append((MAIN + 0x3000 + x.start(), wide(' KHz'), wide(' kHz')))
    i = area.index(coded('Not Conncted ')); out.append((MAIN + 0x3000 + i, coded('Not Conncted '), coded('Not Connected')))
    left = dict(QUESTIONS)
    for i in range((POPUP - QUESTION) // BOX):
        a = QUESTION + BOX * i; t = said(rom, a)
        if t in QUESTIONS: left.pop(t, 0); out.append(box(rom, a, QUESTIONS[t]))
    assert not left, left
    for n, t in SHORTS.items(): a = SHORT + STEP * (n - 2); assert len(t) <= 10, t; out.append((a, bytes(rom[a - MAIN:a - MAIN + 33]), t.ljust(16).encode('utf-16-be') + bytes([len(t)])))
    seen = {}
    for a, old, new in out: assert seen.setdefault(a, new) == new and len(old) == len(new), (hex(a), new)
    return [(a, o, n) for a, o, n in {r[0]: r for r in out}.values()]
