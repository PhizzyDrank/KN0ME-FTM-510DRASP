"""Clearer names for Yaesu's shortened menu items, in the space Yaesu gave them: 16 characters in the setup menu, 10 in the function list.
UTF-16 text in MAIN, one item every 0x44 bytes.  Only the English names change; the Japanese half of each entry and all else stays."""
MAIN, STEP = 0xFFE80000, 0x44
LONG, SHORT = 0xFFE8A4CF, 0xFFE8C79B                    # KEYPAD ... RPT LIST; BRIGHTNESS ... RPT LIST
MENU = {'TOT': 'TX TIME LIMIT', 'APO': 'AUTO POWER OFF', 'RPT ARS': 'AUTO RPT SHIFT', 'RPT SHIFT': 'REPEATER SHIFT', 'RPT REVERSE': 'REPEATER REVERSE',
        'MIC PROGRAM KEY': 'MIC PROGRAM KEYS', 'DATE&TIME ADJUST': 'SET DATE & TIME', 'FRONT SP MUTE': 'FRONT SPKR MUTE', 'WX ALERT': 'WEATHER ALERT',
        'DUAL RX INTRVAL': 'DUAL RX INTERVAL', 'EDIT CATEGORYTAG': 'EDIT CATEGORIES', 'APRS RINGER (CS)': 'APRS RING CALLS', 'BEACON STATUSTXT': 'BEACON TEXT',
        'APRS MSG TEXT': 'APRS MESSAGES', 'RPT LIST': 'REPEATER LIST'}
LIST = {'DISP COLOR': 'FREQ COLOR', 'TOT': 'TX LIMIT', 'APO': 'AUTO OFF', 'MEMORYLIST': 'MEM LIST', 'MLIST MODE': 'LIST MODE', 'MIC PGMKEY': 'MIC KEYS',
        'DATE ADJ': 'SET CLOCK', 'DATE FORM': 'DATE STYLE', 'BELLRINGER': 'BELL', 'D-RX INTVL': 'DUAL TIME', 'PRI-REVERT': 'PRI REVERT',
        'SCAN RESUM': 'SCN RESUME', 'LOCATE ON': 'LOCATION', 'STNBY BEEP': 'STBY BEEP', 'RANGE RNGR': 'RANGE BELL', 'SRCH SETUP': 'SEARCH SET',
        'EDIT CTGRY': 'CATEGORIES', 'DEL RM/ND': 'DEL ROOM', 'APRS RNGR': 'APRS RING', 'APRS RNGCS': 'RING CALLS',
        'APRS TXDLY': 'APRS DELAY', 'CALL(APRS)': 'APRS CALL', 'MY POSTION': 'POSITION', 'POS COMENT': 'POS TEXT', 'SORT FLTR': 'SORT',
        'STN LIST': 'STATIONS', 'MSG LIST': 'MESSAGES', 'MEMORYINFO': 'MEM INFO', 'MCH RESET': 'MEM RESET', 'CONFIG RCL': 'CFG RECALL', 'SOFT VER': 'VERSION',
        'FCTRY RST': 'FACT RESET'}


def runs(rom):
    out = []
    for table, n, width, new in ((LONG, 129, 16, MENU), (SHORT, 129, 10, LIST)):
        left = dict(new)
        for i in range(n):
            a = table + STEP * i; old = rom[a - MAIN:a - MAIN + 2 * width]; t = old.decode('utf-16-be', 'replace').rstrip()
            if t in left:
                w = left.pop(t); assert len(w) <= width, w; out.append((a, old, w.ljust(width).encode('utf-16-be')))
        assert not left, left
    return out
