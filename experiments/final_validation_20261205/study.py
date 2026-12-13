"""Final configuration diagnostics; reuses the completed transfer cohort, not a new test set."""
from pathlib import Path
import sys,json,time,copy,fcntl,urllib.error,traceback
H=Path(__file__).resolve().parent;E=H.parent;R=E.parent;O=H/'results'
sys.path.insert(0,str(E/'generation_transfer_20261204'))
import transfer as ref
old=ref.old;previous=ref.previous
read=ref.read;save=ref.save;lines=ref.lines;sha=ref.sha;now=ref.now;append=ref.append
METHODS=['reference640','final64','no_documents64']

def sources():
 return {r['query_id']:r for r in lines(E/'generation_transfer_20261204/results/test_calls.jsonl') if r['method']=='top10:short_noids'}

def spec(row,method):
 p=row['prompt'];limit=640 if method=='reference640' else 64
 if method=='no_documents64':
  p=old.render(ref.f.BASE+ref.f.CHECKS+'\n'+ref.f.ANSWER+'\n\nQuestion: '+row['question'])
 return dict(prompt=p,schema=copy.deepcopy(row['schema']),limit=limit,valid_ids={})

def prepare():
 O.mkdir(exist_ok=True)
 path=H/'protocol.json';base=read(E/'generation_transfer_20261204/protocol.json')
 if not path.exists():
  save(path,dict(created_at=now(),query_ids=base['test_ids'],methods=METHODS,total_calls=300,
   cohort='Same previously evaluated transfer100. Diagnostic reuse after viewing results; not independent confirmation.',
   purpose='Check exact unnumbered short JSON output limit64 versus640; diagnostic removal of documents.',
   comparisons='reference640 and final64 have byte-identical prompts and schemas. no_documents64 removes only the document context from final64. Same question, conditions instruction, answer schema and model.',
   timing='Fresh isolated generation only, including generator load. Cached prompt reconstruction, original retrieval, selection, and offline processing are not timed; not treated as zero end-to-end cost. Common sleep-free timing questions across all three methods. Reset and failed attempts recorded separately.',
   interpretation='No-document success can reflect prior knowledge, question cues or answer tendencies. Failure cannot prove grounding. Reference rerun detects reproducibility drift. No parameter selection or answer-guided retries.',
   generation=dict(model=base['model'],temperature=0,seed=20261029,num_ctx=16384),
   model_tag_digest=base['model_tag_digest'],expected_ollama_version=base['expected_ollama_version'],
   retries='At most two transport retries, never retry based on answer or format. Partial results descriptive only.'))
 rows=sources();p=read(path);assert set(rows)==set(p['query_ids']) and len(rows)==100
 for row in rows.values():
  a,b,c=[spec(row,m) for m in METHODS]
  assert a['prompt']==b['prompt']==row['prompt'] and a['schema']==b['schema']==c['schema']
  assert (a['limit'],b['limit'],c['limit'])==(640,64,64)
  assert c['prompt']==old.render(ref.f.BASE+ref.f.CHECKS+'\n'+ref.f.ANSWER+'\n\nQuestion: '+row['question'])
  assert a['limit']==row['limit'] and not row['valid_ids']
 # Inherited source hashes protect all historical dependencies without modifying them.
 manifest=read(E/'generation_transfer_20261204/results/frozen_manifest.json')['files'].copy()
 for rel,expected in manifest.items():assert sha(R/rel)==expected,rel
 for fp in [H/'study.py',H/'launch.py',path,E/'generation_transfer_20261204/results/test_calls.jsonl']:
  manifest[str(fp.relative_to(R))]=sha(fp)
 frozen=O/'frozen_manifest.json'
 if frozen.exists():assert read(frozen)['files']==manifest,'Source or protocol changed after freeze'
 else:save(frozen,dict(created_at=now(),files=manifest))
 return rows,p

def summarize():
 rows=lines(O/'calls.jsonl');done={r['query_id'] for r in rows if sum(x['query_id']==r['query_id'] for x in rows)==3}
 bad={r['query_id'] for r in rows if r['sleep_suspected']};timing=done-bad
 report=dict(updated_at=now(),completed_calls=len(rows),total_calls=300,complete=len(rows)==300,
  cohort='Reused transfer100 diagnostic',timing_scope='generation including load only',timing_ids=sorted(timing),excluded_sleep_ids=sorted(bad),methods={},paired={})
 for m in METHODS:
  rr=[r for r in rows if r['method']==m];tt=[r for r in rr if r['query_id'] in timing]
  if not rr:continue
  report['methods'][m]=dict(n=len(rr),correct=sum(r['em'] for r in rr),f1=float(ref.np.mean([r['f1'] for r in rr])),invalid=sum(not r['parse_valid'] for r in rr),
   input_tokens=float(ref.np.mean([r['input_tokens'] for r in rr])),output_tokens=float(ref.np.mean([r['output_tokens'] for r in rr])),
   timing_n=len(tt),generation_mean=float(ref.np.mean([r['client_seconds'] for r in tt])) if tt else None,
   generation_p95=float(ref.np.percentile([r['client_seconds'] for r in tt],95)) if tt else None)
 if done:
  full=[r for r in rows if r['query_id'] in done]
  for a,b in [('final64','reference640'),('final64','no_documents64')]:report['paired'][a+' - '+b]=previous.paired(full,a,b)
  idx={(r['query_id'],r['method']):r for r in full};historical=sources()
  report['exact_output_changes_64_vs_640']=sum(idx[q,'final64']['prediction']!=idx[q,'reference640']['prediction'] for q in done)
  report['reference_changes_vs_historical']=sum(idx[q,'reference640']['prediction']!=historical[q]['prediction'] for q in done)
 save(O/'summary.json',report)

def run():
 O.mkdir(exist_ok=True);lock=(H/'run.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 rows,p=prepare();assert old.api('/api/version')==p['expected_ollama_version']
 assert any(x['name']==p['generation']['model'] and x['digest']==p['model_tag_digest'] for x in old.api('/api/tags')['models'])
 enc=old.tokenizer();cache={r['key']:r for r in lines(O/'calls.jsonl')}
 for j,qid in enumerate(p['query_ids']):
  for m in METHODS[j%3:]+METHODS[:j%3]:
   if (H/'STOP').exists():raise SystemExit(75)
   source=rows[qid];s=spec(source,m);key=f'{qid}:{m}';signature=ref.sig(s)
   if key in cache:assert cache[key]['spec_sha256']==signature;continue
   print('CALL',key,now(),flush=True);failed=[]
   for attempt in range(3):
    started=time.perf_counter()
    try:out=old.generate(enc,s['prompt'],s['limit'],s['schema']);break
    except (urllib.error.HTTPError,urllib.error.URLError,TimeoutError) as e:
     if isinstance(e,urllib.error.HTTPError) and e.code<500:raise
     failure=dict(key=key,attempt=attempt+1,error=str(e),seconds=time.perf_counter()-started,at=now());append(O/'transport_failures.jsonl',failure);failed.append(failure)
     if attempt==2:raise
     time.sleep(3)
   pred,valid,citation=previous.parse(out,s);em,f1=old.answer_metrics(pred,source['gold_answer'])
   row=dict(key=key,query_id=qid,method=m,question=source['question'],question_type=source['question_type'],gold_answer=source['gold_answer'],prediction=pred,parse_valid=valid,citation=citation,
    em=em if valid else 0.,f1=f1 if valid else 0.,spec_sha256=signature,**s,**out,input_tokens=out['server']['prompt_eval_count'],output_tokens=out['server']['eval_count'],failed_attempt_seconds=sum(x['seconds'] for x in failed))
   append(O/'calls.jsonl',row);cache[key]=row
   save(O/'progress.json',dict(stage='running',completed_calls=len(cache),total_calls=300,last_key=key,updated_at=now()))
  if (j+1)%5==0:summarize()
 summarize();old.api('/api/generate',dict(model=p['generation']['model'],keep_alive=0));save(O/'progress.json',dict(stage='complete',completed_calls=300,total_calls=300,updated_at=now()))

if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='check':prepare();print('100 questions: prompt/schema identity, context removal, limits, historical hashes OK')
 elif len(sys.argv)>1 and sys.argv[1]=='summary':summarize()
 else:
  try:run()
  except BaseException as e:
   save(O/'failure.json',dict(at=now(),error=str(e),traceback=traceback.format_exc()));raise
