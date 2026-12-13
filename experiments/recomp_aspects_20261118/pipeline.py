"""Run authorized dev30 -> frozen choice -> test100 -> audience-facing report."""
from common import *
import subprocess, fcntl, traceback

def main():
    lock=(H/'run.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    files=list(H.glob('*.py'))+[H/'protocol.json',E/'car/run.py',E/'car/generate.py',E/'answer_pilot_20261029/tokenizer_local.py']
    hashes={str(p.relative_to(R)):sha(p) for p in files}
    manifest=O/'code_manifest.json'
    if manifest.exists():assert read(manifest)==hashes,'Frozen experiment code changed'
    else:save(manifest,hashes)
    c=cfg();tag=next(m for m in api('/api/tags')['models'] if m['name']==c['model'])
    assert tag['digest']==c['model_tag_digest'];version=api('/api/version');assert version==c['expected_ollama_version']
    save(O/'runtime_manifest.json',dict(version=version,model=tag,protocol_sha256=sha(H/'protocol.json'),started_at=now()))
    stages=[('dev_decomposition',['study.py','decompose','--split','dev']),
      ('dev_inputs',['study.py','inputs','--split','dev']),('dev_answers',['study.py','answers','--split','dev']),
      ('choose',['study.py','choose']),('test_decomposition',['study.py','decompose','--split','test']),
      ('test_inputs',['study.py','inputs','--split','test']),('test_answers',['study.py','answers','--split','test'])]
    for stage,args in stages:
        marker=O/f'{stage}.done.json'
        if marker.exists():continue
        stopcheck()
        for rel,digest_value in hashes.items():assert sha(R/rel)==digest_value,rel
        save(O/'pipeline_status.json',dict(state='running',stage=stage,pid=os.getpid(),updated_at=now()))
        print('STAGE',stage,now(),flush=True)
        with (O/f'{stage}.log').open('a') as log:
            r=subprocess.run([sys.executable,'-u',str(H/args[0])]+args[1:],cwd=R,stdout=log,stderr=subprocess.STDOUT)
        if r.returncode:raise RuntimeError(f'{stage} exited {r.returncode}; see stage log')
        save(marker,dict(completed_at=now()))
        subprocess.run([sys.executable,str(H/'report.py')],cwd=R,check=True)
    save(O/'pipeline_status.json',dict(state='complete',stage='complete',completed_at=now()))
    subprocess.run([sys.executable,str(H/'report.py')],cwd=R,check=True)

if __name__=='__main__':
    try:main()
    except BaseException as e:
        save(O/'pipeline_status.json',dict(state='stopped' if isinstance(e,SystemExit) and e.code==75 else 'failed',error=str(e),updated_at=now()))
        traceback.print_exc();raise
