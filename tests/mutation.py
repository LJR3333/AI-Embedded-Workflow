"""Change one operation in a disposable copy and require the exact assertion."""
from pathlib import Path
import shutil
import sys
import subprocess
import tempfile

source = Path(__file__).resolve().parents[1]/'samples/stm32'
with tempfile.TemporaryDirectory() as temp:
    sample = shutil.copytree(source, Path(temp)/'stm32')
    path = sample/'MDK-ARM/Src/task_tx_pack.c'
    code = path.read_text('ascii')
    if code.count('src[i] >> 4') != 1:
        raise SystemExit('Mutation point changed')
    path.write_text(code.replace('src[i] >> 4', 'src[i] >> 3'), encoding='ascii')
    result = subprocess.run([sys.executable, '-B', 'tests/protocol.py'],
                            cwd=sample, capture_output=True, timeout=60)
    if (result.returncode != 1 or
            b'FAIL memcmp(buf+1,expected,15)==0' not in result.stderr):
        sys.stderr.buffer.write(result.stdout + result.stderr)
        raise SystemExit('ADC mutation was not caught by the expected assertion')
    print('PASS injected ADC shift error rejected by reference vector')
