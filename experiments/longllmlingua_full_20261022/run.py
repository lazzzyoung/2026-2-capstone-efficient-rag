from shared import *
from traced import TracedCompressor
from run_study import trace_metrics
from types import SimpleNamespace
from threadpoolctl import threadpool_limits
import argparse,time,fcntl,platform,traceback,gc
R=FULL/'results'

def publish(state,**extra):
 t=count_records(R/'timing.jsonl');q=count_records(R/'details.jsonl')
 status={'state':state,'updated_at':now(),'pid':os.getpid(),'timing_completed':t,'timing_total':384,'quality_completed':q,'quality_total':8756,**extra}
 writejson(R/'status.json',status)
 from report import render
 render()
 print(json.dumps(status,ensure_ascii=False),flush=True)

def verify(p):
 for rel,digest in {**p['input_hashes'],**p['code_hashes']}.items():assert sha(PROJECT/rel)==digest,rel
 for name,digest in p['model_hashes'].items():assert sha(PILOT/'model'/name)==digest,name
 assert p['question_ids'] and len(set(p['question_ids']))==2189

def reuse(p):
 dest=R/'details.jsonl';rows=records(dest);done={(r['query_id'],r['method']) for r in rows};assert len(done)==len(rows)
 for old in records(PILOT/'evaluation/details.jsonl'):
  assert old['query_id'] in p['pilot_reuse_ids']
  key=old['query_id'],old['method']
  if key in done:continue
  row=dict(old,record_origin='pilot_20261015',previously_reviewed=True)
  append(dest,row);done.add(key)

def warm(m):
 m.compress_prompt(['A small test sentence.','A second test sentence.'],question='What is a test?',rate=.5,rank_method='longllmlingua',condition_in_question='after_condition',condition_compare=True)

def timing(p,byid,chunks):
 existing=records(R/'timing.jsonl');done={(r['query_id'],r['method'],r['repeat']) for r in existing}
 assert len(done)==len(existing)
 if len(done)==384 and (R/'timing_summary.json').exists():return
 torch.set_num_threads(1)
 m=model(PromptCompressor);torch.set_num_threads(1);warm(m)
 assert torch.get_num_threads()==1
 checksums={(r['query_id'],r['method']):r['output_sha256'] for r in existing}
 fixed_done={(r['query_id'],r['k'],r['repeat']) for r in records(R/'fixed_timing.jsonl')}
 with threadpool_limits(limits=1):
  for qi,qid in enumerate(p['timing']['query_ids']):
   q=byid[qid];texts=context_for(q,chunks);ids=[x['chunk_id'] for x in q['top40']]
   for rep in range(3):
    for k in range(1,41):
     if (qid,k,rep) not in fixed_done:
      t=time.perf_counter_ns()
      for _ in range(1000):selected=ids[:k]
      elapsed=(time.perf_counter_ns()-t)/1e9/1000
      append(R/'fixed_timing.jsonl',dict(query_id=qid,k=k,repeat=rep,seconds=elapsed,batch=1000))
    order=METHODS[(qi+rep)%4:]+METHODS[:(qi+rep)%4]
    for name,rate,budget in order:
     if (qid,name,rep) in done:continue
     publish('timing_running',active_query=qid,active_method=name,active_repeat=rep+1,threads=1)
     m.context_idxs=[];t=time.perf_counter();result=m.compress_prompt(texts,**kwargs(q,rate,budget));elapsed=time.perf_counter()-t
     digest=hashlib.sha256(result['compressed_prompt'].encode()).hexdigest();key=qid,name
     assert key not in checksums or checksums[key]==digest,('non-deterministic repeated output',key)
     checksums[key]=digest
     append(R/'timing.jsonl',dict(query_id=qid,method=name,repeat=rep,seconds=elapsed,output_sha256=digest,threads=1,recorded_at=now()))
     done.add((qid,name,rep));publish('timing_running',last_query=qid,last_method=name,last_seconds=elapsed)
 del m;gc.collect()
 summary={}
 for name,_,_ in METHODS:
  medians=[float(np.median([r['seconds'] for r in records(R/'timing.jsonl') if r['query_id']==qid and r['method']==name])) for qid in p['timing']['query_ids']]
  summary[name]={'mean_seconds':float(np.mean(medians)),'p95_seconds':float(np.percentile(medians,95)),'query_medians_seconds':dict(zip(p['timing']['query_ids'],medians))}
 for k in range(1,41):
  rr=records(R/'fixed_timing.jsonl');medians=[float(np.median([r['seconds'] for r in rr if r['query_id']==qid and r['k']==k])) for qid in p['timing']['query_ids']]
  summary['top'+str(k)]={'mean_seconds':float(np.mean(medians)),'p95_seconds':float(np.percentile(medians,95))}
 writejson(R/'timing_summary.json',{'n':32,'repeats':3,'threads':1,'boundary':p['timing'],'methods':summary})
 publish('timing_complete')

def check_full(m,q,texts,chunks,gold):
 original=q['query']+'\n\n'+'\n\n'.join(texts);ids=m.tokenizer(original,add_special_tokens=False)['input_ids']
 probe=SimpleNamespace(tokenizer=m.tokenizer,trace_original=original,trace_input_ids=ids,coarse_used=list(range(40)),trace_final=list(range(len(ids))))
 metrics,_=trace_metrics(probe,q,texts,chunks,gold)
 assert metrics['all_gold_exact']==q['top40_all_evidence'],q['query_id']
 assert abs(metrics['mean_gold_exact_recall']-metrics['coarse_fact_recall'])<1e-9,q['query_id']
 maximum=max(len(m.tokenizer(t+q['query']+' We can get the answer to this question in the given documents.',add_special_tokens=False)['input_ids']) for t in texts)
 assert maximum<m.max_position_embeddings,(q['query_id'],maximum)
 return maximum

def quality(p,byid,chunks,gold):
 existing=records(R/'details.jsonl');done={(r['query_id'],r['method']) for r in existing};assert len(done)==len(existing)
 m=model(TracedCompressor);warm(m);enc=tiktoken.get_encoding('o200k_base')
 checked={r['query_id'] for r in records(R/'full_text_checks.jsonl')};reviewed=set(p['reviewed_pilot_or_development_ids'])
 for qi,qid in enumerate(p['question_ids']):
  q=byid[qid];texts=context_for(q,chunks)
  if qid not in checked:
   max_len=check_full(m,q,texts,chunks,gold);append(R/'full_text_checks.jsonl',dict(query_id=qid,status='passed',max_ranking_input_tokens=max_len));checked.add(qid)
  order=METHODS[qi%4:]+METHODS[:qi%4]
  for name,rate,budget in order:
   if (qid,name) in done:continue
   publish('quality_running',active_query=qid,active_method=name,threads=4)
   m.context_idxs=[];t=time.perf_counter();result=m.compress_prompt(texts,**kwargs(q,rate,budget));elapsed=time.perf_counter()-t
   metrics,detail=trace_metrics(m,q,texts,chunks,gold)
   decoded=m.tokenizer.decode([m.trace_input_ids[i] for i in m.trace_final]).replace('<s> ','').replace('<s>','').strip()
   assert decoded==result['compressed_prompt'].strip(),('native/trace output differs',qid,name)
   assert metrics['all_gold_exact']<=metrics['coarse_all_gold']<=q['top40_all_evidence']
   assert 0<=metrics['mean_gold_exact_recall']<=metrics['coarse_fact_recall']+1e-9
   assert 0<=metrics['gold_token_coverage']<=metrics['coarse_fact_recall']+1e-9
   full=make_prompt(q,[result['compressed_prompt']])
   row=dict(query_id=qid,question_type=q['question_type'],method=name,rate=rate,context_budget=budget,prompt_tokens=len(enc.encode(full)),compression_seconds=elapsed,**metrics,top40_all_gold=q['top40_all_evidence'],prompt=full,compression_only=result['compressed_prompt'],details=detail,record_origin='full_extension_20261022',previously_reviewed=qid in reviewed)
   append(R/'details.jsonl',row);done.add((qid,name));publish('quality_running',last_query=qid,last_method=name,last_seconds=elapsed)
 del m;gc.collect()
 assert len(done)==8756 and len(checked)==2189

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--validate-only',action='store_true');args=parser.parse_args()
 R.mkdir(exist_ok=True);lock=(FULL/'run.lock').open('w')
 try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:raise SystemExit('Another worker is already active.')
 try:
  p=json.loads((FULL/'protocol.json').read_text());verify(p)
  if args.validate_only:print('Protocol, input, model and code hashes passed.');raise SystemExit(0)
  for name in ['timing','fixed_timing','details','full_text_checks']:recover(R/(name+'.jsonl'))
  reuse(p);writejson(R/'manifest.json',{'pid':os.getpid(),'started_at':now(),'protocol_sha256':sha(FULL/'protocol.json'),'platform':platform.platform(),'python':sys.version,'torch':torch.__version__,'cuda':False,'phases':['timing_1thread_3repeats','quality_4threads','analysis_and_report']})
  qs,chunks,gold=load_data();byid={q['query_id']:q for q in qs};assert list(byid)==p['question_ids']
  publish('starting');timing(p,byid,chunks);quality(p,byid,chunks,gold)
  publish('analyzing')
  from finish import analyze
  analyze();publish('complete')
 except Exception as e:
  traceback.print_exc();publish('failed',error=repr(e));raise
 finally:fcntl.flock(lock,fcntl.LOCK_UN)
