"""Launch/resume the frozen CPU study; the worker holds its own exclusive lock."""
from pathlib import Path
import json,subprocess,fcntl,datetime
root=Path(__file__).resolve().parents[1]
d=root/'experiments/longllmlingua_full_20261022'
with (d/'run.lock').open('a') as lock:
 try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:raise SystemExit('The study is already running; no second worker launched.')
 fcntl.flock(lock,fcntl.LOCK_UN)
status=d/'results/status.json'
if status.exists() and json.loads(status.read_text())['state']=='complete':raise SystemExit('Study already complete.')
with (d/'worker.log').open('ab',buffering=0) as log:
 child=subprocess.Popen(['/usr/bin/caffeinate','-i',str(root/'experiments/longllmlingua_study/.venv/bin/python'),'-u',str(d/'run.py')],cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
record={'pid':child.pid,'started_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':'caffeinate -i python -u run.py','log':str(d/'worker.log')}
(d/'launcher.json').write_text(json.dumps(record,indent=2))
with (d/'launch_history.jsonl').open('a') as f:f.write(json.dumps(record)+'\n')
print(json.dumps(record))
