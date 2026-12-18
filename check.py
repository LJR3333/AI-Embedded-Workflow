"""Run host-only examples without network, board access or a service."""
from pathlib import Path
import subprocess
import sys
import tempfile
import os
import shutil

root = Path(__file__).resolve().parent

def run(*args, cwd=root):
    print('+', *args, flush=True)
    subprocess.run(args, cwd=cwd, check=True, timeout=90)

def ota():
    src = root / 'samples/ota'
    with tempfile.TemporaryDirectory() as temp:
        for path in [root/'tests/ota.c', src/'boot_control.c',
                     src/'boot_control.h', src/'boot_state.h']:
            shutil.copyfile(path, Path(temp)/path.name)
        files = ['ota.c', 'boot_control.c']
        if os.name == 'nt':
            (Path(temp)/'suite.cpp').write_text('#include "boot_control.c"\n#include "ota.c"\n', encoding='ascii')
            run('cl', '/nologo', '/TP', '/W4', '/WX',
                'suite.cpp', '/Feota.exe', cwd=temp)
            run(Path(temp)/'ota.exe', cwd=temp)
        else:
            run('cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                *files, '-o', 'ota', cwd=temp)
            run(Path(temp)/'ota', cwd=temp)

def stm32():
    run(sys.executable, '-B', 'samples/stm32/tests/protocol.py')
    run(sys.executable, '-B', 'tests/mutation.py')

jobs = {
    'stm32': stm32,
    'ota': ota,
    'nfc': lambda: run('node', 'tests/nfc.cjs'),
}
if __name__ == '__main__':
    for name in sys.argv[1:] or jobs:
        if name not in jobs:
            raise SystemExit('Choose stm32, ota or nfc')
        print('==', name, '==', flush=True)
        jobs[name]()
        print('PASS', name, flush=True)
