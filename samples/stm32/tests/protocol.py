"""Build the firmware's two pure telemetry functions without HAL or Keil."""
from pathlib import Path
import re
import subprocess
import tempfile
import os

root = Path(__file__).resolve().parents[1]
mdk = root / 'MDK-ARM'


def source(path):
    # Strip comments so older MSVC installations can read the UTF-8 source.
    return re.sub(r'/\*.*?\*/|//[^\n]*', ' ', path.read_text('utf8'), flags=re.S)


tx = source(mdk/'Src/task_tx_pack.c')
parts = [source(mdk/'Inc/app_types.h')]
for pattern in (r'static const uint16_t crc16_table\b.*?};',
                r'static uint16_t crc16_modbus\([^;]*?\{.*?^}',
                r'static void pack_adc12\([^;]*?\{.*?^}'):
    matches = re.findall(pattern, tx, re.M | re.S)
    if len(matches) != 1:
        raise SystemExit('Review function extraction: ' + pattern)
    parts.extend(matches)

harness = (root/'tests/protocol.c').read_text('utf8')
checks = sorted((root/'tests').glob('check_*.c'))
required = {'check_adc', 'check_crc', 'check_layout'}
missing = required.difference(p.stem for p in checks)
if missing:
    raise SystemExit('Missing protocol checks: ' + ', '.join(sorted(missing)))
for marker in ('/* EXTRA_CHECKS */', '/* RUN_CHECKS */'):
    if harness.count(marker) != 1:
        raise SystemExit('Missing or duplicate harness marker: ' + marker)
definitions = '\n'.join(p.read_text('utf8') for p in checks)
calls = '\n'.join('    ' + p.stem + '();' for p in checks)
parts.append(harness.replace('/* EXTRA_CHECKS */', definitions)
                    .replace('/* RUN_CHECKS */', calls))
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    (folder/'test.c').write_text('\n'.join(parts), encoding='ascii')
    if os.name == 'nt':
        command = ['cl','/nologo','/TP','/W4','/WX','test.c','/Fetest.exe']
        exe = folder/'test.exe'
    else:
        command = ['cc','-std=c99','-Wall','-Wextra','-Werror','test.c','-o','test']
        exe = folder/'test'
    subprocess.run(command, cwd=folder, check=True)
    raise SystemExit(subprocess.run([str(exe)], cwd=folder, timeout=15).returncode)
