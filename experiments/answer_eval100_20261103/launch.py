"""Launch the authorized local study in the background and keep idle sleep away."""
from pathlib import Path
import datetime
import json
import subprocess
import sys

H = Path(__file__).resolve().parent
if (H / 'STOP').exists():
    raise SystemExit('STOP 파일이 있습니다. 재개하려면 직접 제거한 뒤 실행하세요.')
with (H / 'results/worker.log').open('a') as log:
    process = subprocess.Popen(['/usr/bin/caffeinate', '-i', sys.executable, '-u', str(H / 'pipeline.py')],
        cwd=H.parents[1], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
        start_new_session=True)
record = {'pid': process.pid, 'started_at': datetime.datetime.now().astimezone().isoformat(),
          'log': str(H / 'results/worker.log'), 'scope': 'local Ollama + offline CPU compression, sequential'}
(H / 'results/launcher.json').write_text(json.dumps(record, indent=2))
print(json.dumps(record, ensure_ascii=False))
