from pathlib import Path
import subprocess,sys,json,datetime,os
H=Path(__file__).resolve().parent
if (H/'STOP').exists():raise SystemExit('STOP exists: explicit resume needed')
state=H/'results/launcher.json'
if state.exists():
 prior=json.loads(state.read_text())
 try:os.kill(prior['pid'],0)
 except ProcessLookupError:pass
 else:raise SystemExit('Existing launcher still alive; inspect status instead of starting twice')
with (H/'results/worker.log').open('a') as log:
 p=subprocess.Popen(['/usr/bin/caffeinate','-i',sys.executable,'-u',str(H/'pipeline.py')],cwd=H.parents[1],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
r=dict(pid=p.pid,started_at=datetime.datetime.now().astimezone().isoformat(),log=str(H/'results/worker.log'))
state.write_text(json.dumps(r,indent=2));print(json.dumps(r))
