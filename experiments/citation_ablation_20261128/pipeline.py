from core import *
import fcntl, traceback

def state(stage,**extra):save(O/'pipeline_status.json',dict(stage=stage,updated_at=now(),**extra))
def freeze():
 sources=list(H.glob('*.py'))+[H/'protocol.json']
 sources += [E/'answer_first_20261125'/f for f in ['common.py','study.py','protocol.json']]
 sources += [E/p for p in ['car/run.py','car/generate.py','answer_pilot_20261029/tokenizer_local.py','car/results/multihop_top40/retrievals.jsonl','car/multihop_data/cache/chunks.jsonl','car/multihop_data/corpus.json','recomp/cache/chunks.json','recomp/cache/sentences.jsonl']]
 hashes={str(p.relative_to(R)):sha(p) for p in sources}
 path=O/'frozen_manifest.json'
 if path.exists():assert read(path)['files']==hashes,'Frozen sources changed; do not resume'
 else:save(path,dict(created_at=now(),files=hashes))
def report():
 # core imports historical helpers; load this study's reporter by absolute path.
 import importlib.util
 spec=importlib.util.spec_from_file_location('citation_ablation_report',H/'report.py')
 reporting=importlib.util.module_from_spec(spec);spec.loader.exec_module(reporting)
 reporting.main()
def smoke(enc):
 path=O/'smoke.json'
 if path.exists():return
 checks=[]
 for name,schema in [('answer_only',ANSWER_SCHEMA),('evidence_first',{'type':'object','properties':{k:prior.CITATION_SCHEMA['properties'][k] for k in ['evidence','missing','answer']},'required':['evidence','missing','answer'],'additionalProperties':False})]:
  ins='Use only this text: [D1S1] Cedar launched in April. [D2S1] Maple launched in February. Question: Did Cedar launch before Maple? Return JSON. '
  if name=='evidence_first':ins+='Return evidence with two conditions and their sentence IDs, then missing, then answer, in that order.'
  else:ins+='Return only the answer field.'
  out=old.generate(enc,old.render(ins),640 if name=='evidence_first' else 64,schema)
  j=json.loads(out['server']['response']);assert 'answer' in j and out['server'].get('done_reason')!='length'
  if name=='evidence_first':assert list(j)==['evidence','missing','answer'],'Backend did not honor evidence-first key order'
  checks.append(dict(name=name,response=j,**out))
 save(path,checks);save(O/'backend.json',old.api('/api/ps'))
def choose():
 path=O/'selected.json'
 if path.exists():return read(path)
 rows=lines(O/'development_calls.jsonl');assert len(rows)==30*len(DEV)
 a=aggregate(rows)['methods']
 def best(names):return min(names,key=lambda m:(-a[m]['correct'],-a[m]['f1'],a[m]['output_tokens'],m))
 selected=dict(simple=best(SIMPLE),new=best(NEW),fixed_before_test=now(),development=a)
 save(path,selected);return selected
def controls(ids,methods,data,bm,enc,split):
 path=O/f'{split}_controls.json'
 if path.exists():return read(path)
 fixed={k:[] for k in range(1,41)};target={m:[] for m in methods};trend=[]
 for qid in ids:
  q=data[0][qid];rr=[]
  for k in range(1,41):
   s=build(q,f'top{k}',data,bm);n=old.tokens(enc,s['prompt']);assert n+s['limit']<16384
   kept=[bool(set(g)&set(s['chunk_ids'])) for g in q['gold_fact_chunk_options']]
   fixed[k].append(n);rr.append(dict(k=k,input_tokens=n,all_evidence=int(all(kept)),fact_recall=sum(kept)/len(kept)))
  trend.append(dict(query_id=qid,rows=rr))
  for m in methods:
   s=build(q,m,data,bm);n=old.tokens(enc,s['prompt']);assert n+s['limit']<16384;target[m].append(n)
 means={k:float(np.mean(v)) for k,v in fixed.items()};ks={5,10,20,40};brackets={}
 for m,v in target.items():
  mean=float(np.mean(v));lo=max((k for k,n in means.items() if n<=mean),default=None);hi=min((k for k,n in means.items() if n>=mean),default=None)
  ks.update(k for k in [lo,hi] if k is not None);brackets[m]=dict(mean_tokens=mean,lower_k=lo,upper_k=hi,mean_chunk_count=10)
 out=dict(fixed_k=sorted(ks),brackets=brackets,means=means);save(path,out);save(O/f'{split}_trend.json',trend);return out
def run_group(split,ids,methods,data,bm,enc):
 for index,qid in enumerate(ids):
  order=methods[index%len(methods):]+methods[:index%len(methods)]
  for m in order:perform(split,qid,m,data,bm,enc)
  if (index+1)%10==0:report()
 report()
def main():
 O.mkdir(exist_ok=True);lock=(H/'run.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 try:
  stop();freeze();p=protocol();state('preflight')
  assert old.api('/api/version')==p['expected_ollama_version']
  tags=old.api('/api/tags');assert any(m['name']==p['model'] and m['digest']==p['model_tag_digest'] for m in tags['models'])
  enc=old.tokenizer();smoke(enc);t=time.perf_counter();data=inputs();load_s=time.perf_counter()-t;t=time.perf_counter();bm=BM25(data[1]);index_s=time.perf_counter()-t
  save(O/'startup.json',dict(input_cache_load_seconds=load_s,bm25_offline_index_seconds=index_s,recorded_at=now()))
  state('development',total_calls=30*len(DEV));run_group('development',p['dev_ids'],DEV,data,bm,enc)
  selected=choose();methods=['citation10',selected['simple'],selected['new']]
  c=controls(p['test_ids'],methods,data,bm,enc,'evaluation');methods=[f'top{k}' for k in c['fixed_k']]+methods
  save(O/'evaluation_plan.json',dict(methods=methods,total_questions=200,total_calls=200*len(methods),frozen_at=now()))
  for j,ids in enumerate(p['test_blocks'],1):
   state(f'evaluation_block{j}',total_calls=100*len(methods));run_group(f'block{j}',ids,methods,data,bm,enc)
  state('complete');report()
 except BaseException as e:
  state('stopped' if isinstance(e,SystemExit) and e.code==75 else 'failed',error=str(e),traceback=traceback.format_exc());report();raise
if __name__=='__main__':main()
