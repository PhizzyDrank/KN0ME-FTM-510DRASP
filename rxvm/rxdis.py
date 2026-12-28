"""python rxvm/rxdis.py sub|main ADDR [N]  -- disassemble; `find sub VALUE` lists where a 32-bit constant occurs."""
import sys
from vm import VM
if __name__ == '__main__':
    vm = VM(sys.argv[1])
    for a in sys.argv[2].split(','):
        print(vm.cpu.dis(int(a, 16), int(sys.argv[3]) if len(sys.argv) > 3 else 40)); print('--')
