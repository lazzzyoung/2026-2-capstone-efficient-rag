"""Refresh the offline report once the already authorized diagnostic run finishes."""
from pathlib import Path
import json,sys,time,subprocess,os,fcntl
H=Path(__file__).resolve().parent;O=H/'results'
if len(sys.argv)>1 and sys.argv[1]=='launch':
 with (O/'finish.log').open('a') as log:
  p=subprocess.Popen([sys.executable,'-u',str(H/'finish.py')],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
 print(json.dumps({'report_refresh_pid':p.pid}));raise SystemExit
lock=(H/'finish.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
while True:
 state=json.loads((O/'progress.json').read_text()) if (O/'progress.json').exists() else {}
 if state.get('stage')=='complete':
  subprocess.run([sys.executable,str(H/'audit.py')],cwd=H.parents[1],check=True)
  (O/'report_refreshed.json').write_text(json.dumps({'completed':True,'calls':state['completed_calls'],'study_finished_at':state['updated_at']}));break
 if (O/'failure.json').exists() or (H/'STOP').exists():
  print('Experiment stopped or failed; no final report claimed.');break
 launcher=json.loads((O/'launcher.json').read_text())
 try:os.kill(launcher['pid'],0)
 except ProcessLookupError:
  print('Worker exited without completion; no final report claimed.');break
 time.sleep(30)
