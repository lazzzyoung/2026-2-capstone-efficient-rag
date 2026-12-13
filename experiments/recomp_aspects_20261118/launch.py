from pathlib import Path
import json,subprocess,sys,datetime
H=Path(__file__).resolve().parent
if (H/'STOP').exists():raise SystemExit('STOP file exists; do not restart without resuming authorization.')
with (H/'results/worker.log').open('a') as log:
    p=subprocess.Popen(['/usr/bin/caffeinate','-i',sys.executable,'-u',str(H/'pipeline.py')],cwd=H.parents[1],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
r=dict(pid=p.pid,started_at=datetime.datetime.now().astimezone().isoformat(),log=str(H/'results/worker.log'))
(H/'results/launcher.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
