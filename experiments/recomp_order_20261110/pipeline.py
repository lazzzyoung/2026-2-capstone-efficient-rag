"""Runs after the new100 pipeline, avoiding concurrent model/timing workloads."""
from pathlib import Path
import subprocess,sys,json,datetime,fcntl,hashlib
H=Path(__file__).resolve().parent;O=H/'results';R=H.parents[1]
def main():
    lock=(H/'run.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    sources=list(H.glob('*.py'))+[H/'protocol.json',H/'positions.json'];manifest={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    frozen=O/'code_manifest.json'
    if frozen.exists():assert json.loads(frozen.read_text())==manifest
    else:frozen.write_text(json.dumps(manifest,indent=2))
    for stage,script in [('preprocessing','benchmark.py'),('answer_generation','run.py'),('analysis','analyze.py')]:
        done=O/(stage+'.done.json')
        if done.exists():continue
        if (H/'STOP').exists():raise SystemExit(75)
        (O/'pipeline_status.json').write_text(json.dumps({'stage':stage,'state':'running','started_at':datetime.datetime.now().astimezone().isoformat()}))
        with (O/(stage+'.log')).open('a') as log:
            result=subprocess.run([sys.executable,'-u',str(H/script)],cwd=R,stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:
            (O/'pipeline_status.json').write_text(json.dumps({'stage':stage,'state':'failed','returncode':result.returncode}));raise SystemExit(result.returncode)
        done.write_text(json.dumps({'completed_at':datetime.datetime.now().astimezone().isoformat()}))
    (O/'pipeline_status.json').write_text(json.dumps({'stage':'complete','state':'complete','completed_at':datetime.datetime.now().astimezone().isoformat()}))
if __name__=='__main__':main()
