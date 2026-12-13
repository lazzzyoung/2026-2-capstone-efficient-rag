from common import *
import subprocess,fcntl,traceback
def main():
 lock=(H/'run.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 stopcheck();c=cfg()
 paths=list(H.glob('*.py'))+[H/'protocol.json']+[R/p for p in c['source_sha256']]
 hashes={str(p.relative_to(R)):sha(p) for p in paths}
 for p,v in c['source_sha256'].items():assert hashes[p]==v,('data or shared code changed',p)
 manifest=O/'code_manifest.json'
 if manifest.exists():assert read(manifest)==hashes,'Frozen code changed; audit before resuming'
 else:save(manifest,hashes)
 model=next(m for m in api('/api/tags')['models'] if m['name']==c['model'])
 assert model['digest']==c['model_tag_digest'];assert api('/api/version')==c['expected_ollama_version']
 save(O/'runtime_manifest.json',dict(started_at=now(),version=api('/api/version'),model=model,protocol_sha256=sha(H/'protocol.json')))
 if not (O/'synthetic_checks.json').exists():
  save(O/'pipeline_status.json',dict(state='running',stage='synthetic_checks',pid=os.getpid(),updated_at=now()))
  subprocess.run([sys.executable,'-u',str(H/'doctor.py')],cwd=R,check=True)
 checks=read(O/'synthetic_checks.json')
 assert len(checks)==2 and all(r['parse_valid'] and r['ready']==r['expected_ready'] for r in checks),'Synthetic evidence gate failed'
 for split in ['dev','test']:
  if (O/f'{split}.done.json').exists():continue
  for rel,v in hashes.items():assert sha(R/rel)==v,rel
  stopcheck();save(O/'pipeline_status.json',dict(state='running',stage=split,pid=os.getpid(),updated_at=now()))
  if split=='test':
   routes=lines(O/'dev_routes.jsonl');assert len(routes)==30
   valid=sum(not r['requirements_fallback'] for r in routes)/30
   gates=[v for r in routes for v in r['visits']];gate_valid=sum(v['parse_valid'] for v in gates)/max(1,len(gates))
   assert valid>=.8 and gate_valid>=.7,('operational quality gate failed',valid,gate_valid)
   save(O/'test_freeze.json',dict(frozen_at=now(),manifest=hashes,requirements_parse_rate=valid,gate_parse_rate=gate_valid,
     dev_summary_sha256=sha(O/'dev_logical.json'),rule='No EM-based tuning. Same source-backed-all-requirements stop rule fixed before test.'))
  with (O/f'{split}.log').open('a') as log:
   result=subprocess.run([sys.executable,'-u',str(H/'study.py'),split],cwd=R,stdout=log,stderr=subprocess.STDOUT)
  if result.returncode:raise RuntimeError(f'{split} failed ({result.returncode}); see {split}.log')
  save(O/f'{split}.done.json',dict(completed_at=now()))
  subprocess.run([sys.executable,str(H/'report.py')],cwd=R,check=True)
 api('/api/generate',dict(model=c['model'],keep_alive=0))
 save(O/'pipeline_status.json',dict(state='complete',stage='complete',completed_at=now()))
 subprocess.run([sys.executable,str(H/'report.py')],cwd=R,check=True)
if __name__=='__main__':
 try:main()
 except BaseException as e:
  save(O/'pipeline_status.json',dict(state='stopped' if isinstance(e,SystemExit) and e.code==75 else 'failed',error=str(e),updated_at=now()))
  traceback.print_exc();raise
