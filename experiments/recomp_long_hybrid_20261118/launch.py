from hc import *
import subprocess,sys
if (H/'STOP').exists():raise SystemExit('STOP file exists')
with (O/'worker.log').open('a') as log:
 p=subprocess.Popen(['/usr/bin/caffeinate','-i',sys.executable,'-u',str(H/'pipeline.py')],cwd=R,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
record=dict(pid=p.pid,queued_at=now(),prerequisite=str(FIRST/'results/pipeline_status.json'))
save(O/'launcher.json',record);print(json.dumps(record))
