"""Training run for librxcore's profile (build.sh --train): the FTM-510D boots to its operating screen and runs a few seconds of
radio time, with some keys, on the instrumented library given as argv[1]."""
import os, sys
from pathlib import Path
os.environ['RADIO_THREADS'] = '1'                       # the profile counters are not thread safe
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'rxvm'))
import rxcpu
rxcpu.LIB = Path(sys.argv[1])
import vm
vm.lib_for = lambda name, f=vm.lib_for: f('train-' + name)
from radio import Radio
r = Radio(eeprom=(ROOT / 'state/test-eeprom.bin').read_bytes())
r.run_ms(4000)
for k in (4, 1, 1):
    r.panel.tap(k); r.run_ms(700)
print('trained:', r.sub.insns, 'SUB,', r.main.insns, 'MAIN instructions')
