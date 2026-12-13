from common import *
import subprocess,fcntl,traceback
def main():
 lock=(H/'run.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);stopcheck();c=cfg()
 paths=list(H.glob('*.py'))+[H/'protocol.json']+[R/p for p in c['source_sha256']]
 hashes={str(p.relative_to(R)):sha(p) for p in paths}
 for p,v in c['source_sha256'].items():assert hashes[p]==v,('Shared input changed',p)
 if (O/'code_manifest.json').exists():assert read(O/'code_manifest.json')==hashes,'Frozen code changed'
 else:save(O/'code_manifest.json',hashes)
 model=next(m for m in api('/api/tags')['models'] if m['name']==c['model'])
 assert model['digest']==c['model_tag_digest'];assert api('/api/version')==c['expected_ollama_version']
 save(O/'runtime_manifest.json',dict(started_at=now(),model=model,version=api('/api/version'),protocol_sha256=sha(H/'protocol.json')))
 for stage in ['doctor','test','pilot']:
  if (O/f'{stage}.done.json').exists():continue
  stopcheck()
  for rel,v in hashes.items():assert sha(R/rel)==v,rel
  save(O/'pipeline_status.json',dict(state='running',stage=stage,pid=os.getpid(),updated_at=now()))
  with (O/f'{stage}.log').open('a') as log:
   out=subprocess.run([sys.executable,'-u',str(H/'study.py'),stage],cwd=R,stdout=log,stderr=subprocess.STDOUT)
  if out.returncode:raise RuntimeError(f'{stage} exited {out.returncode}; inspect stage log')
  save(O/f'{stage}.done.json',dict(completed_at=now()))
  subprocess.run([sys.executable,str(H/'report.py')],cwd=R,check=True)
 api('/api/generate',dict(model=c['model'],keep_alive=0))
 save(O/'pipeline_status.json',dict(state='complete',stage='complete',completed_at=now()))
 subprocess.run([sys.executable,str(H/'report.py')],cwd=R,check=True)
if __name__=='__main__':
 try:main()
 except BaseException as e:
  save(O/'pipeline_status.json',dict(state='stopped' if isinstance(e,SystemExit) and e.code==75 else 'failed',error=str(e),updated_at=now()))
  traceback.print_exc();raise
