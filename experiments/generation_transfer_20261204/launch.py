from pathlib import Path
import subprocess,sys,json,datetime,os
H=Path(__file__).resolve().parent;O=H/'results';O.mkdir(exist_ok=True)
if (H/'STOP').exists():raise SystemExit('STOP exists')
state=O/'launcher.json'
if state.exists():
 prior=json.loads(state.read_text())
 try:os.kill(prior['pid'],0)
 except ProcessLookupError:pass
 else:raise SystemExit('Launcher alive; refusing duplicate')
with (O/'worker.log').open('a') as log:
 p=subprocess.Popen(['/usr/bin/caffeinate','-i',sys.executable,'-u',str(H/'pipeline.py')],cwd=H.parents[1],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
value=dict(pid=p.pid,started_at=datetime.datetime.now().astimezone().isoformat(),log=str(O/'worker.log'));state.write_text(json.dumps(value,indent=2));print(json.dumps(value))
