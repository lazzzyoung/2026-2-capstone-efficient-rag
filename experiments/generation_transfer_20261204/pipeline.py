from util import *
import sys,subprocess,fcntl,traceback

def main():
 O.mkdir(exist_ok=True);lock=(H/'run.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 from transfer import prepare,old
 prepare();c=config();stop()
 assert old.api('/api/version')==c['expected_ollama_version']
 assert any(x['name']==c['model'] and x['digest']==c['model_tag_digest'] for x in old.api('/api/tags')['models'])
 paths=list(H.glob('*.py'))+[H/'protocol.json']
 paths += [E/p for p in ['generation_factors_20261202/study.py','citation_ablation_20261128/core.py','answer_first_20261125/common.py','answer_first_20261125/study.py','answer_first_20261125/protocol.json','recomp_aspects_20261118/common.py','longllmlingua_study/common.py','longllmlingua_study/traced.py','longllmlingua_study/run_study.py','car/run.py','car/generate.py','answer_pilot_20261029/tokenizer_local.py','car/results/multihop_top40/retrievals.jsonl','car/multihop_data/cache/chunks.jsonl','recomp/cache/chunks.json','recomp/cache/sentences.jsonl','recomp/cache/manifest.json']]
 paths+=list((E/'longllmlingua_study/sources/LLMLingua-5a4c78ae18ab17a98cf997e8259354e546081d64/llmlingua').glob('*.py'))
 hashes={str(p.relative_to(R)):sha(p) for p in paths};manifest=O/'frozen_manifest.json'
 if manifest.exists():assert read(manifest)['files']==hashes,'Frozen sources changed'
 else:save(manifest,dict(created_at=now(),files=hashes))
 py=E/'car/.venv/bin/python';lp=E/'longllmlingua_study/.venv/bin/python'
 for split in ['dev','test']:
  for name,interpreter,script in [('recomp',py,'recomp_inputs.py'),('long',lp,'long_inputs.py'),('answers',py,'transfer.py')]:
   marker=O/f'{split}_{name}.done.json'
   if marker.exists():continue
   stop()
   for rel,expected in hashes.items():assert sha(R/rel)==expected,rel
   mark(f'{split}_{name}',pid=os.getpid());print('STAGE',split,name,now(),flush=True)
   # Ensure CPU preprocessing does not contend with a resident generator.
   old.api('/api/generate',dict(model=c['model'],keep_alive=0))
   with (O/f'{split}_{name}.log').open('a') as log:
    result=subprocess.run([str(interpreter),'-u',str(H/script),split],cwd=R,stdout=log,stderr=subprocess.STDOUT)
   if result.returncode:raise RuntimeError(f'{split}_{name} exited {result.returncode}; inspect stage log')
   save(marker,dict(completed_at=now()))
 old.api('/api/generate',dict(model=c['model'],keep_alive=0));mark('complete')

if __name__=='__main__':
 try:main()
 except BaseException as e:
  mark('stopped' if isinstance(e,SystemExit) and e.code==75 else 'failed',error=str(e),traceback=traceback.format_exc());raise
