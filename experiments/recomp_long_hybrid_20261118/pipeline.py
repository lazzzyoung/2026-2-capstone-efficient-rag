"""Wait for experiment1, then execute the authorized combination pilot serially."""
from hc import *
import sys,subprocess,fcntl,traceback

def main():
 lock=(H/'run.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 watched=list(H.glob('*.py'))+[H/'protocol.json',FIRST/'common.py',FIRST/'study.py',FIRST/'report.py',FIRST/'protocol.json',E/'longllmlingua_study/common.py',E/'longllmlingua_study/traced.py',E/'answer_pilot_20261029/tokenizer_local.py']
 hashes={str(p.relative_to(R)):sha(p) for p in watched};manifest=O/'code_manifest.json'
 if manifest.exists():assert read(manifest)==hashes,'Queued code changed; do not mix outputs'
 else:save(manifest,hashes)
 while True:
  stopcheck();prior=read(FIRST/'results/pipeline_status.json')
  if prior['state']=='complete':break
  if prior['state'] in ['failed','stopped']:raise RuntimeError('First study did not complete successfully; do not start combination.')
  save(O/'pipeline_status.json',dict(state='queued',stage='waiting_for_first',first_stage=prior.get('stage'),pid=os.getpid(),updated_at=now()))
  time.sleep(30)
 c=read(H/'protocol.json');tag=next(m for m in api('/api/tags')['models'] if m['name']==c['model']);assert tag['digest']==c['model_tag_digest']
 assert api('/api/version')==c['expected_ollama_version']
 save(O/'runtime_manifest.json',dict(started_at=now(),model=tag,version=api('/api/version'),first_completion=prior))
 py=E/'car/.venv/bin/python';lp=E/'longllmlingua_study/.venv/bin/python'
 stages=[('recomp_prepare',py,'prepare.py'),('compress',lp,'compress.py'),('assemble',py,'assemble.py'),('answers',py,'answers.py')]
 for stage,interpreter,script in stages:
  marker=O/f'{stage}.done.json'
  if marker.exists():continue
  stopcheck()
  for rel,value in hashes.items():assert sha(R/rel)==value,rel
  save(O/'pipeline_status.json',dict(state='running',stage=stage,pid=os.getpid(),updated_at=now()))
  subprocess.run([str(py),str(H/'report.py')],cwd=R,check=True)
  print('STAGE',stage,now(),flush=True)
  with (O/f'{stage}.log').open('a') as log:
   result=subprocess.run([str(interpreter),'-u',str(H/script)],cwd=R,stdout=log,stderr=subprocess.STDOUT)
  if result.returncode:raise RuntimeError(f'{stage} exited{result.returncode}; see stage log')
  save(marker,dict(completed_at=now()))
 save(O/'pipeline_status.json',dict(state='complete',stage='complete',completed_at=now()))
 subprocess.run([str(py),str(H/'report.py')],cwd=R,check=True)

if __name__=='__main__':
 try:main()
 except BaseException as e:
  save(O/'pipeline_status.json',dict(state='stopped' if isinstance(e,SystemExit) and e.code==75 else 'failed',error=str(e),updated_at=now()))
  traceback.print_exc();raise
