"""The words of the setup menu: number | name, up to 16 letters ('' = Yaesu's or mods/names.py's) | explanation, two lines of 35
and below an item its choices, indented: value as the radio has it > what is shown instead, up to 16 ('' = the same) | explanation while it is being chosen.
\\x02 and \\x01 are Yaesu's signs for minus and plus.  A1 to A17 are our own lines, behind the items named in OWN; A5 only with mods/activity.py, A15 with mods/level.py, A17 with both (mods/visual.py).  Meanings: Yaesu's Advance, APRS and GM manuals; SEARCH SETUP from the FT3D's WIRES-X manual."""
TITLES = {'TX': 'TRANSMIT', 'RX': 'RECEIVE', 'SIGNALING': 'TONES AND CALLS', 'GM': 'GROUP MONITOR', 'SD CARD': 'MEMORY CARD', 'OPTION': 'ACCESSORIES', 'CONFIG': 'RADIO SETTINGS', 'CLONE': 'COPY RADIO', 'FUNCTION MENU': 'QUICK MENU'}
ADD = 0xFFEF301A, 'Write to FUNCTION MENU', '   Add to QUICK MENU  '        # under the quick menu while an item is being added to it
OWN = {2: ['A16'], 3: ['A4'], 4: ['A1', 'A6', 'A17'], 5: ['A5'], 6: ['A8', 'A9', 'A10', 'A11', 'A12', 'A13', 'A14'], 8: ['A7'], 16: ['A15'], 21: ['A2'], 47: ['A3']}      # at most seven (mods/c/help_panel.c: height)
def own(activity, leveler=False): return {n: k if n != 4 or activity and leveler else k[:2] for n, k in OWN.items() if (k != ['A5'] or activity) and (k != ['A15'] or leveler)}
def parents(activity, leveler=False):
    """for the C code, n = Yaesu's number of an item: how many lines of ours are behind it, how many are before it in the list, and which of our records is its first"""
    o = own(activity, leveler); at = [0]
    for k in o.values(): at.append(at[-1] + len(k))
    pick = lambda v: '(' + '+'.join(f'{x}*((n)=={n})' for n, x in zip(o, v)) + ')'      # a sum: from a choice the compiler would make a table, and there is no place for one
    return {'BEHIND(n)': pick(map(len, o.values())), 'BEFORE(n)': '(' + '+'.join(f'{len(k)}*((n)>{n})' for n, k in o.items()) + ')', 'FIRST(n)': pick(at), 'SCOPE_ITEM': 4}
WORDS = '''
1|ENTER FREQUENCY|Type a frequency, or a channel number in memory mode.
2|BRIGHTNESS|How bright the screen and the keys are.
 3 MIN>3|1 is the darkest, 11 the brightest.
 5 MID>5|1 is the darkest, 11 the brightest.
 11 MAX>11 BRIGHTEST|1 is the darkest, 11 the brightest.
 1>1 DARKEST|1 is the darkest, 11 the brightest.
A16|STYLE|Colors of the whole screen, five dark and five light.
 DARK>|Black, with yellow for what is chosen.
 BLACKICE>|Dark: black with cold blue keys.
 LAKE>|Dark: deep blue-grey.
 GHOST>|Dark: black and plain grey.
 SLATE>|Dark: soft black with grey keys.
 GLACIER>|Light: ice blue with white keys.
 STRATA>|Light: pale blue, darker bar on top.
 TINT>|Light: almost white.
 CERAMIC>|Light: cool white with bright keys.
 DRIFT>|Light: plain light grey.
3|FREQ COLOR A|Color of the large frequency on receiver A.
A4|FREQ COLOR B|Color of the large frequency on receiver B.
4|SCOPE WIDTH|How many channels the band scope shows at once.
 WIDE>|61 channels. In memory mode 21.
 NARROW>|31 channels. In memory mode 11.
A1|SCOPE COLOR|Colors of the bars in the band scope.
 RAINBOW>|Blue below, then green, yellow, red.
 BLUE>|The radio's original blue.
 LAVENDER>|One pale purple for all bars.
 WHITE>|White for all bars.
 ORANGE>|Orange for all bars.
 DUSK>|Blue below, red above.
 DAWN>|Red below, blue above.
 ORCHID>|Blue-violet below, pink above.
 VIOLET>|Pink below, blue-violet above.
 GLACIER>|Pale ice below, clear blue above.
 AURORA>|Green below, blue above.
 FIRE>|Yellow below, red above.
 NEON>|Olive below, bright yellow above.
 DARK>|Greys, easy on the eyes at night.
 TOXIC>|Dark green below, bright lime above.
 PLASMA>|Purple, blue, cyan and pale yellow.
 CRIMSON>|Dark red below, pale pink above.
 OCEAN>|Navy below, aqua and white above.
A6|SCOPE SPEED|How often the bars of the band scope are measured again.
 NORMAL>|About 3 times a second, as Yaesu made it.
 FAST>|About 5 times a second. If bars drop or smear, choose NORMAL.
 FASTEST>|About 8 times a second. If bars drop or smear, choose FAST.
A17|VISUALIZER|What the SCOPE key shows below the frequency.
 BAND SCOPE>|The signals near your frequency.
 BARS>|The sound you hear. Low tones left, high tones right.
 LINE>|The same as one curve.
 MIRROR>|The same, to both sides of a middle line.
 WAVE>|The sound itself, as on an oscilloscope.
5|POSITION SCREEN|How your GPS position is shown.
 COMPASS>|A compass with the direction and distance of other stations.
 NUMERIC>COORDINATES|Latitude and longitude in figures.
A5|ACTIVITY VIEW|Who was heard on this frequency, in the lower half of the screen.
 OFF>|The lower half is as it was before.
 ON>|The last four transmissions on this frequency.
6|TOP OF COMPASS|What points up on the compass.
 HEADING UP>DRIVING AHEAD|The way you are driving is up.
 NORTH UP>NORTH|North is always up.
A8|LED: VFO|Light above the dial while you tune freely (VFO).
 OFF>|The light stays dark.
A9|LED: CHANNELS|Light above the dial with the list of all channels (M-ALL).
 OFF>|The light stays dark.
A10|LED: BAND LISTS|Light above the dial with the air, VHF, UHF and other lists.
 OFF>|The light stays dark.
A11|LED: GROUPS|Light above the dial with a channel group (M-GRP).
 OFF>|The light stays dark.
A12|LED: PMG|Light above the dial while PMG watches your favorites.
 OFF>|The light stays dark.
A13|LED: RECEIVING|Light above the dial while a station is heard.
 NO CHANGE>|The light stays as it is.
A14|LED: SENDING|Light above the dial while you transmit.
 NO CHANGE>|The light stays as it is.
7|GPS AND TIMER|Opens a screen: way back to a place, altitude, timer, or GPS position.
8|TRANSMIT POWER|How strongly you transmit.
 LOW>LOW 5 W|Enough nearby. Saves power and keeps the radio cool.
 MID>MID 25 W|Half power.
 HIGH>HIGH 50 W|Full power, for the longest range.
A7|MY GLYPH|Shown at start-up, in the top bar and with your calls.
9|AMS TRANSMITS AS|With AMS the radio picks FM or digital. This is how you answer.
 AUTO>SAME AS RECEIVED|You answer in FM or digital, as the other station called.
 TX FM FIXED>ALWAYS FM|You always transmit FM.
 TX DN FIXED>ALWAYS DIGITAL|You always transmit digital (DN).
10|MIC SENSITIVITY|How loud your voice is sent. Too high sounds distorted.
 MIN>LOWEST|For very loud voices.
 MAX>HIGHEST|For very quiet voices.
11|HANDS-FREE (VOX)|Your voice switches the transmitter on, without PTT.
12|DTMF DIAL ON PTT|Send the chosen DTMF number each time you press PTT.
 OFF>|PTT sends only your voice.
 ON>|PTT sends the DTMF number chosen in the item DTMF TO SEND.
13||Stops a transmission that runs this long.
14|WIDE DIGITAL VW|Offer VW, the digital mode with wide voice, on the mode key too.
 OFF>NOT OFFERED|The mode key leaves VW out.
 ON>CAN BE CHOSEN|The mode key also offers VW.
15|FM TX WIDTH|How wide your FM signal is.
 WIDE>WIDE (NORMAL)|The usual setting.
 NARROW>NARROW (HALF)|Half the width, where narrow FM is required.
16|RECEIVE MODE|How the selected receiver listens.
 AUTO>AUTO BY BAND|The radio picks FM or AM to suit the frequency.
 FM>|Always FM.
 AM>|Always AM, as aircraft use it.
A15|VOICE LEVELER|Makes all voices you hear about equally loud.
17|LOWER RECEIVER|Hide the lower receiver, or mute it while the upper one receives.
18|SPEAKER SOUND|Tone, volume and delay of the front and rear speakers.
19|GO TO HOME CH|Jumps to the home channel of this band.
20||The list of all stored channels.
21|DIAL OPENS LIST|What the DIAL knob does in memory mode.
 OFF>|The knob steps from channel to channel.
 ON>|The knob opens a list of the channels.
A2|BIG CHANNEL NAME|Which is large in memory mode, name or frequency.
 OFF>|The frequency is large.
 ON>|The channel's name is large, the frequency small.
22|PMG WATCH LIST|Your favorite channels, watched together (PMG key).
23|KEY BEEP|How loud the keys beep.
24|BANDS IN USE|Which bands the BAND key stops at. ON = used, OFF = left out.
25|AUTO SHIFT|Shift by itself on the frequencies where repeaters are.
 AUTO>ON|The radio sets the shift itself in the repeater range.
 OFF>|No shift by itself.
26|SHIFT DIRECTION|For repeaters: transmit lower or higher than you listen.
 AUTO>|As usual for the band.
 \x02 REPEAT>TX LOWER (-)|You transmit below the frequency you hear.
 \x01 REPEAT>TX HIGHER (+)|You transmit above the frequency you hear.
27|SHIFT AMOUNT|How far the transmit frequency is moved for a repeater.
28|SWAP TX/RX FREQ|Listen where the other station sends: do you hear it directly?
 NORMAL>|Listen to the repeater.
 REVERSE>SWAPPED|Listen on the repeater's input.
29|MIC KEYS P1-P4|What the keys P1 to P4 on the microphone do.
30||GPS also sets the clock by itself.
31|DATE/TIME STYLE|How date and time are written.
32||Hours between your time and world time (UTC).
33|TUNING STEP|How far one click of the DIAL knob tunes.
 AUTO>AUTO BY BAND|The usual step of the band.
34|AVOID OWN NOISE|Moves the radio's own clock if you hear a steady false signal.
 A>AUTO (NORMAL)|The usual setting. Moves only where the radio needs it.
 B>ALWAYS MOVED|Try this if a steady signal is there without the antenna too.
35|UNITS|Units for distance, speed and altitude.
 METRIC>KILOMETERS|Kilometers and meters.
 INCH>MILES AND FEET|Miles and feet.
36||Turns the radio off when it was not used for this long.
37|GPS MAP SYSTEM|The map system for positions.
 WGS-84>WORLD (WGS-84)|Right for all present maps.
 TOKYO MEAN>JAPAN (TOKYO)|Only for old maps of Japan.
38|GPS RECEIVER|Which GPS receiver is used.
 INTERNAL>BUILT-IN|The one inside the radio.
 EXTERNAL>PLUGGED IN|One connected from outside.
39|SAVE GPS TRACK|Saves your position to the memory card this often.
40|WHAT TO RECORD|Which receivers are recorded, and your own voice or not.
41|RECORD NOW|Starts or stops recording to the memory card.
 REC>START|Press the knob to start recording.
 STOP>|Press the knob to stop.
42|FRONT SPEAKER|The front speaker when an external one is plugged in.
 CONTINUE>ALWAYS ON|Both speakers play.
 AUTO MUTE>OFF WITH EXT.|Only the external speaker plays.
43|DTMF TO SEND|Choose a stored DTMF number, then press PTT to send it.
44|DTMF NUMBERS|DTMF = telephone key tones, to control repeaters. Stores nine.
45|TONE / DCS MODE|Tone or code sent with your voice, or needed before you hear others.
 OFF>|No tone. You hear everyone.
 TONE ENC>SEND TONE|Sends the tone, as most repeaters need it. You hear everyone.
 TONE SQL>TONE BOTH WAYS|Sends the tone, and you hear only stations that send it too.
 REV TONE>MUTE ON TONE|Silent while the tone is there.
 DCS>DCS BOTH WAYS|Sends the DCS code, and you hear only stations with that code.
 PR FREQ>MUTE ON HI TONE|Silent while the tone of HI TONE FREQ is there.
 PAGER>TWO-TONE CALL|Calls one station, and opens only when your own code is sent.
 DCS ENC>SEND DCS|Sends the DCS code. You hear everyone.
 TONE DCS>TONE OUT, DCS IN|Sends the tone, and you hear only stations with the DCS code.
 DCS TSQL>DCS OUT, TONE IN|Sends the DCS code, and you hear only stations with the tone.
46|TONE FREQUENCY|The tone or code for the item TONE / DCS MODE.
47|MIXED TONE + DCS|Three more choices in the item TONE / DCS MODE.
 OFF>|The same kind both ways.
 ON>|Also: send only DCS, or send one kind and listen for the other.
A3|BUSY CH LOCKOUT|No transmitting while the channel is in use.
 OFF>|PTT always transmits.
 ON>|PTT is refused on a busy channel. Press it again to send anyway.
48|TWO-TONE CODES|Your own code, and the code of the station you call.
49|HI TONE FREQ|The tone for MUTE ON HI TONE in the item TONE / DCS MODE.
50|BELL WHEN CALLED|Rings when a station with your tone, DCS or two-tone code calls.
 OFF>|No bell.
 CONTINUOUS>UNTIL A KEY|Rings until you press a key.
51||Sounds an alarm when a weather station sends its warning tone.
52|START SCAN|Searches for a signal. PTT stops it.
53|WATCH HOME CH|Look at the home channel now and then while you listen elsewhere.
 OFF>|The home channel is not watched.
 PRIORITY SCAN>ON|You hear the home channel as soon as someone is there.
54|CHECK HOME EVERY|How often WATCH HOME CH looks at the home channel.
55|HOME WATCH PTT|Where you transmit while the home channel is being watched.
 OFF>ON SHOWN CH|On the frequency you see.
 ON>ON HOME CH|PTT always goes to the home channel.
56|AFTER SCAN STOPS|What the scan does when it has found a signal.
 BUSY>WAIT FOR SILENCE|Stays until the signal has gone, then goes on searching.
 HOLD>STAY THERE|Stays there and searches no more.
 1 sec>GO ON AFTER 1 s|Listens for 1 second, then goes on searching.
 3 sec>GO ON AFTER 3 s|Listens for 3 seconds, then goes on searching.
 5 sec>GO ON AFTER 5 s|Listens for 5 seconds, then goes on searching.
57|SHOW CALLER INFO|How long the other station's call sign and data stay on screen.
 OFF>|Call signs are never shown.
 CONTINUE>STAYS|Stays until something else comes.
58|SEND MY POSITION|Send your GPS position with your digital calls.
 ON>|Others can see where you are.
 OFF>|Your position stays private.
59|END-OF-CALL BEEP|Beeps when the other station has finished talking.
60|PAIRED RADIOS|Registered radios always reach you, whatever their group number.
61|IN-RANGE BELL|Rings when a station of your digital group comes into range.
62|THIS RADIO'S ID|This radio's fixed number. PAIRED RADIOS recognizes it by this.
63|SAVED ITEMS|Your recordings, messages and pictures.
64|WIRES-X FREQ|WIRES-X links radios by internet. The frequency to reach a node.
 MANUAL>AS TUNED|The frequency the radio is on.
 PRESET>STORED ONE|The frequency stored in this item.
65|ROOM LIST ORDER|How the list of WIRES-X rooms is sorted.
 HISTORY>LAST USED FIRST|The rooms you used last come first.
 ACTIVITY>BUSIEST FIRST|The rooms with most stations come first.
66|ROOM GROUP NAMES|Names for your five groups of saved rooms.
67|FORGET A ROOM|Removes a saved room or node from a group.
68|WIRES-X DG-ID|Group number for WIRES-X. It must match the node; AUTO fits most.
69|DATA JACK PORT|What the DATA jack sends to a computer or a GPS map.
70|DATA RECEIVER|Which of the two receivers is used for APRS and for the DATA jack.
71||1200 is usual for APRS. Both sides need the same speed.
72|DATA WAITS FOR|Which receiver must be quiet before data is sent.
73|APRS MODEL CODE|Fixed code that tells others which radio model this is.
74|APRS LIST SHOWS|Which kinds of APRS stations are put into the list.
75|READY-MADE TEXTS|Eight short texts to drop into APRS messages.
76|APRS|Position and messages by radio. Uses one of the receivers.
77|MUTE APRS SOUND|No sound from the receiver that is used for APRS.
 OFF>|You hear the data signals.
 ON>|That receiver is silent.
78|SHOW APRS NEWS|How long new positions and messages stay on the screen.
79|APRS BELLS|Which APRS events ring a bell.
80|APRS FRIENDS|Call signs that ring a bell of their own.
81|APRS START DELAY|Pause before your data is sent. Try longer if nobody decodes you.
82||Units on the APRS screens.
83|POSITION DETAILS|What your APRS position tells others.
84|TEXT WITH BEACON|A text that is sent along with your APRS position.
85|BEACON TIMING|When your APRS position is sent by itself.
86|APRS RELAYS|How many stations pass your APRS position on.
 OFF>NO RELAY|Only stations that hear you directly.
 WIDE1-1>1 RELAY|One station passes it on.
 WIDE1-1,WIDE2-1>2 RELAYS|Two stations pass it on. The usual setting.
 PATH 1>OWN PATH 1|The way you stored in OWN PATH 1.
 PATH 2>OWN PATH 2|The way you stored in OWN PATH 2.
 PATH 3>OWN PATH 3|The way you stored in OWN PATH 3.
 PATH 4>OWN PATH 4|The way you stored in OWN PATH 4.
 FULL 1>LONG PATH 1|The way you stored in LONG PATH 1.
 FULL 2>LONG PATH 2|The way you stored in LONG PATH 2.
87|OWN PATH 1|Up to two relay stations of your choice.
88|OWN PATH 2|Up to two relay stations of your choice.
89|OWN PATH 3|Up to two relay stations of your choice.
90|OWN PATH 4|Up to two relay stations of your choice.
91|LONG PATH 1|Up to eight relay stations of your choice.
92|LONG PATH 2|Up to eight relay stations of your choice.
93|APRS CALL SIGN|Your call sign for APRS. Usual: -9 behind it in a car.
94|MESSAGE GROUPS|Which group messages and bulletins you receive.
95|AUTO REPLY|Answers APRS messages by itself.
96|POSITION FROM|Where APRS takes your position from.
 GPS>|From the GPS receiver.
 MANUAL>TYPED IN|From the item TYPE IN POSITION.
97|TYPE IN POSITION|Your fixed position, used with TYPED IN.
98|MY MAP SYMBOL|The picture others see for you on their map.
99|MY STATUS|A word sent with your position. EMERGENCY only if it is one.
100|SMART BEACON|Sends your position more often when you drive fast or turn.
101|APRS LIST ORDER|Order of the APRS station list, and which kind it shows.
102|APRS VOICE ALERT|APRS stations with the same tone can call you by voice.
103|APRS STATIONS|APRS stations that were received.
104|APRS MESSAGES|APRS messages received and sent.
105|SEND BEACONS|How your APRS position is sent.
 MANUAL>BY HAND|Only when you send it yourself.
 AUTO>BY TIMER|By itself, as set in BEACON TIMING.
 SmartBeaconing>SMART|More often when you drive fast or turn. Needs GPS.
106|SEND BEACON NOW|Sends your APRS position once.
107|CARD BACKUP|Copies channels and settings to the memory card, or back.
108|CARD SPACE|Used and free space on the memory card.
109|ERASE CARD|Deletes everything on the card and prepares it for this radio.
110|IMPORT PICTURES|Makes pictures from the card usable on this radio.
111|BLUETOOTH|Headset. Needs the BU-5 unit.
112|VOICE UNIT SETUP|Settings of the FVS-2 voice unit.
113|VOICE UNIT REC|Records received sound in the FVS-2 voice unit.
114|VOICE UNIT TRACK|Which recording is played.
115|VOICE UNIT PLAY|Plays the chosen recording.
116|VOICE UNIT STOP|Stops recording or playing.
117|VOICE UNIT ERASE|Deletes all recordings in the FVS-2 voice unit.
118|SAY FREQUENCY|Speaks the frequency. Needs the FVS-2 voice unit.
119|COPY TO OTHER|Sends all settings by cable to another FTM-510D.
120|COPY FROM OTHER|Takes all settings from another FTM-510D. Yours are replaced.
121|MY CALL SIGN|Shown at start-up and sent with your digital calls.
122|ERASE CHANNELS|Deletes all stored channels.
123|RESET APRS|Sets all APRS settings back to Yaesu's.
124|SAVE MY SETUP|Keeps the present settings, to return to them later.
125|LOAD MY SETUP|Returns to the settings kept with SAVE MY SETUP.
126||Versions of the radio's programs.
127||Deletes everything and sets the radio back to new.
128|HOLD BAND KEY|What the BAND key does when you hold it down.
 OFF>BANDS IN USE|Opens the item BANDS IN USE.
 ON>REPEATERS|Shows only channels marked as repeaters. If none is, nothing opens.
'''


def table():
    """{number or A1-A17: (name, explanation, [(value, shown, explanation)])}"""
    out, last = {}, None
    for l in WORDS.strip('\n').split('\n'):
        if l[0] == ' ': v, rest = l[1:].split('>', 1); s, h = rest.split('|'); assert len(s) <= 16, l; last[2].append((v, s, h))
        else: n, name, h = l.split('|'); assert len(name) <= 16, l; last = out[int(n) if n[0] != 'A' else n] = (name, h, [])
    assert all(n in out for n in range(1, 129)); return out
