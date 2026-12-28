"""What the settings inside an item do: the pages behind the setup menu's items with '>'.  Shown below three rows by mods/helptext.py and mods/c/page_panel.c.
Item or items (Yaesu's numbers); indented by one: how a row's name begins | explanation; by two: a choice > explanation while it is being chosen (* at the end = begins with).
'?' as a name = every row.  The names are those of mods/plainwords.py.  Meanings: Yaesu's Advance and APRS manuals."""
KIND = '''  ALL>Every station.
  MOBILE>Only stations on the move.
  FREQUENCY>Only stations that also send a frequency.
  OBJECT/ITEM>Only things that others have put on the map.
  RELAYS>Only relay stations.
  VoIP>Only stations linked by internet, such as WIRES-X.
  WEATHER>Only weather stations.
  YAESU>Only stations with a Yaesu radio.
  FRIENDS>Only stations from the item APRS FRIENDS.
  NEAR ME>Only stations closer than NEARER THAN in the item APRS BELLS.'''
PLACE = '''  ALWAYS UPPER>Always the receiver in the upper half of the screen.
  ALWAYS LOWER>Always the receiver in the lower half of the screen.
  NOW UPPER>The one in the upper half now. It stays the same when you swap them.
  NOW LOWER>The one in the lower half now. It stays the same when you swap them.'''
POPUP = '''  OFF>Nothing pops up.
  HOLD>Stays until you press a key.
  CALL*>Shows only the call sign.'''
WORDS = f'''
7
 BACKTRACK|Shows the way back to a place you stored.
 ALTITUDE|Your altitude, and how it changed on the way.
 TIMER|A stopwatch, a countdown and the clock.
 GPS|Which GPS satellites are received, and how well.
11
 VOX LEVEL|How easily your voice starts the transmitter.
  OFF>Your voice does nothing. Only PTT transmits.
  LOW>Less sensitive: only a loud voice starts it.
  HIGH>More sensitive: a quiet voice starts it, but noise may too.
 HOLD TIME|How long it goes on transmitting after you stop speaking.
 WHICH MIC|The microphone that listens for your voice.
  FRONT>The microphone on the front.
  REAR>The microphone on the main body.
17
 SHOW IT|Shows the lower receiver on the screen, or hides it.
 AUTO MUTE|Silences the lower receiver while the upper one receives a signal.
18
 FRONT TONE|Sound of the front speaker.
  OFF>The two speakers are not matched to each other.
  FLAT>Both speakers work together. The sound is not changed.
  BRIGHT>More of the high sounds.
  DEEP>More of the low sounds.
  MIDDLE>Less of the highest and the lowest sounds.
 REAR TONE|Sound of the speaker on the main body.
  FLAT>The sound is not changed.
  BRIGHT>More of the high sounds.
  DEEP>More of the low sounds.
  MIDDLE>Less of the highest and the lowest sounds.
  TO 1 kHz>Leaves out everything above 1 kHz.
  TO 700 Hz>Leaves out everything above 700 Hz.
 REAR VOLUME|How loud the speaker on the main body is.
 REAR DELAY|A small delay between the front and the rear speaker. Try what sounds best.
22
 RESUME AFTER|How long PMG waits after a signal has ended before it goes on looking.
 REMOVE ALL|Takes all channels off the PMG watch list.
 SHOW BAR FOR|On the PMG screen: how long a signal's bar stays up after the signal ends.
 TX FOLLOWS|PTT sends on the channel heard last (CALLS) or on the one you chose (OFF).
24
 AIR|The aircraft band. ON = the BAND key stops here.
 VHF|The band around 2 meters. ON = the BAND key stops here.
 UHF|The band around 70 centimeters. ON = the BAND key stops here.
 OTHER|All remaining frequencies. ON = the BAND key stops here.
29
 [P|What this key on the microphone does.
  OFF>The key does nothing.
  2nd PTT>Transmits on the other receiver's frequency.
  GROUP MON.>Shows which stations of your digital group are in range.
  RECORD>Starts or stops recording to the memory card.
  SCAN>Starts or stops searching for a signal.
  HOME CH>Jumps to the home channel.
  SHIFT>Changes the shift direction for repeaters.
  SWAP TX/RX>Listens where the other station sends.
  TX POWER>Changes the transmit power.
  SQL OFF>Opens the squelch, to hear very weak signals.
  TONE CALL>Sends the tone that opens some repeaters.
  SAY FREQ>Speaks the frequency. Needs the FVS-2 voice unit.
  MODE (D_X)>Changes between FM and digital.
  WEATHER>Goes to the weather channels.
  STATIONS>Opens the list of APRS stations.
  MESSAGES>Opens the list of APRS messages.
  REPLY>Answers an APRS message.
  WRITE MSG>Writes an APRS message.
  WATCH HOME>Also looks at the home channel while you listen elsewhere.
31
 DATE|The order of year, month and day.
 TIME|24 hours, or 12 hours with AM and PM.
40
 RECEIVER|Which receiver is recorded.
 MY VOICE|Also records what you say while you transmit.
48
 MY CODE|Your own code has two tones. Others send both to call you.
 TO CODE|The two tones of the station you want to call.
64
 FREQUENCY|The frequency used for WIRES-X.
  AS TUNED>The frequency the radio is on.
  STORED ONE>The frequency in the line below.
 PRESET|The stored frequency for WIRES-X. Press the knob to change it.
66 67
 ?|A group for saved WIRES-X rooms. Press the knob to open it.
69
 SPEED|Speed of the DATA jack. The computer must be set to the same.
 SEND OUT|What the DATA jack sends.
  NOTHING>The jack is not used.
  OWN GPS>What the GPS receiver delivers.
  PACKETS>The data packets of the built-in modem.
  STATIONS>The places of other APRS stations, for a map.
 CALL SIGN|How many letters of a call sign are sent. Only used with STATIONS.
 STATIONS|Which stations are sent. Only used when SEND OUT is STATIONS.
{KIND}
70
 APRS|Which receiver is used for APRS.
{PLACE}
 DATA JACK|Which receiver is used by the DATA jack.
{PLACE}
71
 APRS|Speed of APRS data. 1200 is usual.
 DATA JACK|Speed of the data that goes through the DATA jack.
72
 APRS|Which receiver must be quiet before APRS sends.
  ITS OWN>Only the receiver that is used for APRS.
  BOTH>Neither receiver may be hearing a signal.
 DATA JACK|Which receiver tells the device on the DATA jack that it must wait.
  ITS OWN>Only the receiver that the jack uses.
  BOTH>Either receiver, as soon as it hears a signal.
 WHILE TX|Tells the device on the DATA jack to wait while you transmit, too.
74
 Mic-E|Position reports in the short Mic-E form.
 POSITION|Ordinary position reports.
 WEATHER|Reports of weather stations.
 OBJECT|Things that others put on the map, such as events.
 ITEM|Lasting things that others put on the map, such as buildings.
 STATUS|Short texts of other stations about themselves.
 NON-APRS|Data packets that are not APRS.
 MAX RANGE|Only stations within this distance. OFF = any distance.
 OTHER NETS|Packets of special groups (Altnet).
75
 ?|Press the knob to write a text. You can drop it into messages later.
44
 ?|Press the knob to store a DTMF number in this place.
80
 ?|Press the knob to enter the call sign of a friend.
78
 POSITIONS|How long a new position of another station stays on the screen.
{POPUP}
 MESSAGES|How long a new message stays on the screen.
{POPUP}
 MY OWN|Also shows your own position when a relay has passed it on.
79
 SENT BEACON|A bell when your position is sent.
 SENT MESSAGE|A bell when you send a message.
 NEW BEACON|A bell when another station's position arrives.
 NEW MESSAGE|A bell when a message arrives.
 MINE RELAYED|A bell when a relay has passed your position on.
 FRIENDS|A bell for the stations in the item APRS FRIENDS.
 NEARER THAN|A special bell when a station is closer than this.
 READ ALOUD|Reads new messages aloud. Needs the FVS-2 voice unit.
82
 POSITION|Minutes with decimals, or minutes and seconds.
 DISTANCE|Kilometers or miles.
 SPEED|Kilometers per hour, miles per hour, or knots.
 ALTITUDE|Meters or feet.
 PRESSURE|The unit for air pressure in weather reports.
 TEMP|Celsius or Fahrenheit.
 RAIN|Millimeters or inches.
 WIND|The unit for wind speed in weather reports.
83
 BLUR|Hides exactly where you are.
  EXACT>Others see your exact position.
  1 digit>Others see your position to about 200 m (600 ft).
  2 digits>Others see your position to about 2 km (1 mile).
  3 digits>Others see your position to about 20 km (12 miles).
  4 digits>Others see your position to about 110 km (70 miles).
 SPEED/COURSE|Also sends how fast and in which direction you are moving.
 ALTITUDE|Also sends your altitude.
84
 USE TEXT|Which of your five texts is sent with your position.
 HOW OFTEN|1/1 = every time, 1/2 = every other time. FREQ = always the frequency too.
 TEXT|Press the knob to write this text.
85
 AUTO|Sends your position by itself.
  OFF>Only when you send it yourself.
  ON>By itself, as often as set in EVERY.
  SMART>More often when you drive fast or turn. Needs GPS and SMART BEACON.
 EVERY|The time between two positions. SMART does not use it.
 FEWER HOPS|Uses distant relays less often than near ones, to keep the channel free.
 SLOW IF IDLE|Sends less and less often while you stand still, down to every 30 minutes.
 IDLE BELOW|Below this speed you count as standing still.
 AT LEAST|The shortest time between two positions sent by itself.
87 88 89 90 91 92
 ADDRESS|Call sign of a relay station, or a general name such as WIDE1-1.
94
 GROUP|You see messages sent to this name. * stands for any letter.
 BULLETIN|You see bulletins with this name. ? stands for any number.
95
 AUTO REPLY|Answers every APRS message with your text.
 ONLY TO|Answers only this station. Left empty, it answers everyone.
 TEXT|The answer that is sent.
100
 USE TYPE|Three sets of values. All are the same until you change them.
  OFF>SMART BEACON is not used.
  TYPE*>Uses this set. Its values are in the lines below.
 LOW SPEED|Below this speed your position is sent at the SLOW RATE.
 HIGH SPEED|Above this speed your position is sent at the FAST RATE.
 SLOW RATE|The time between two positions when you are slow.
 FAST RATE|The time between two positions when you are fast.
 TURN ANGLE|A turn sharper than this sends your position at once.
 TURN SLOPE|Higher = at low speed only sharper turns count.
 TURN TIME|The shortest time between two positions sent because of turns.
101
 SORT BY|The order of the list of APRS stations.
  TIME>The station heard last comes first.
  CALLSIGN>By call sign, from A to Z.
  DISTANCE>The nearest station comes first.
 SHOW ONLY|Which stations the list shows.
{KIND}
  NON-APRS>Only packets that are not APRS.
  1200*>Only stations that send at 1200 bps.
  9600*>Only stations that send at 9600 bps.
102
 VOICE ALERT|Keeps the APRS receiver silent until someone calls you by voice.
  OFF>You hear everything on the APRS channel.
  TONE>You hear only voices with your tone. Your data carries the tone too.
  DCS>You hear only voices with your code. Your data carries the code too.
  TONE RX>You hear only voices with your tone. Your data is sent without it.
  DCS RX>You hear only voices with your code. Your data is sent without it.
 TONE SQL|The tone that is used with TONE and TONE RX.
 DCS|The code that is used with DCS and DCS RX.
111
 Bluetooth|Switches Bluetooth on, for a headset.
 DEVICE|Searches for headsets, and connects one.
 STATUS|Shows whether a headset is connected.
 AUDIO|Received sound from the headset only, or from the speaker too.
112
 PLAY/REC|Records up to 5 minutes, or always keeps the last 30 seconds.
 ANNOUNCE|When the voice unit speaks the frequency.
  OFF>Never.
  AUTO>When you change the band, or between VFO and memory.
  MANUAL>Only when you use the item SAY FREQUENCY.
 LANGUAGE|The language it speaks.
 VOLUME|How loud it speaks.
 RX MUTE|Silences the receiver while it speaks or plays.
'''


def table():
    """[((items), [(name, explanation, [(choice, explanation)])])]"""
    out = []
    for l in WORDS.strip('\n').split('\n'):
        if l[:2] == '  ': v, h = l[2:].split('>', 1); out[-1][1][-1][2].append((v, h))
        elif l[0] == ' ': n, h = l[1:].split('|'); out[-1][1].append((n, h, []))
        else: out.append((tuple(map(int, l.split())), []))
    for _, rows in out:                                  # the first that fits is taken
        for i, (n, _, c) in enumerate(rows):
            assert not any(n.startswith(m) for m, _, _ in rows[:i]), n
            assert not any(v.startswith(w[:-1]) if w[-1] == '*' else v == w for j, (v, _) in enumerate(c) for w, _ in c[:j]), n
    return out
