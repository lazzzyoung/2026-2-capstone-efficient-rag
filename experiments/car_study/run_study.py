"""Single-factor CAR ablation; selectors receive sorted distances only."""
import os,sys,json,csv,time,hashlib,platform
from pathlib import Path
ROOT=Path(__file__).resolve().parent;CAR=ROOT.parent/'car';sys.path.insert(0,str(CAR))
os.environ['TIKTOKEN_CACHE_DIR']=str(CAR/'.cache/tiktoken');os.environ['LOKY_MAX_CPU_COUNT']='1'
import numpy as np,sklearn,tiktoken
from threadpoolctl import threadpool_limits
from car import select
from run import prompt

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readlines(p):return [json.loads(x) for x in p.read_text().splitlines()]
def metrics(options,ids):
 hits=[bool(set(o)&set(ids)) for o in options]
 return dict(fact_recall=sum(hits)/len(hits),all_evidence=int(all(hits)))

def main():
 p=json.loads((ROOT/'protocol.json').read_text());out=ROOT/'results'
 for name,h in p['provenance'].items():assert sha(ROOT.parent/name)==h,name
 queries=readlines(CAR/'results/multihop_top40/retrievals.jsonl');chunks={x['chunk_id']:x for x in readlines(CAR/'multihop_data/cache/chunks.jsonl')}
 old={(int(r['query_id']),r['method']):r for r in csv.DictReader((ROOT.parent/'taak/results/full/per_query.csv').open())};old_details={d['query_id']:d['car'] for d in readlines(ROOT.parent/'taak/results/full/details.jsonl')}
 indices=sorted(np.random.default_rng(p['controls']['seed']).choice(len(queries),64,replace=False).tolist())
 enc=tiktoken.get_encoding('o200k_base');rows=[];details=[];fixed_tokens=np.empty((len(queries),40),dtype=np.int32);fixed_all=np.empty_like(fixed_tokens);fixed_recall=np.empty((len(queries),40),dtype=np.float64)
 t0=time.perf_counter()
 with threadpool_limits(limits=1), (out/'details.jsonl').open('w') as f:
  for scaled in [False,True]:select(np.linspace(0,1,40),normalize_rank=scaled)
  for pos,q in enumerate(queries):
   qid=q['query_id'];scores=np.asarray([a['score'] for a in q['top40']],dtype=np.float32);dist=(1-scores).astype(float);ids=[a['chunk_id'] for a in q['top40']];docs=[(chunks[i]['title'],chunks[i]['text']) for i in ids]
   raw=old_details[qid]
   if pos in indices:
    replay=select(dist,normalize_rank=False);assert replay==raw,(qid,'baseline replay mismatch')
   start=time.perf_counter();scaled=select(dist,normalize_rank=True);ms=(time.perf_counter()-start)*1000
   for k in range(1,41):
    fixed_tokens[pos,k-1]=len(enc.encode(prompt(q['query'],docs[:k])));met=metrics(q['gold_fact_chunk_options'],ids[:k]);fixed_all[pos,k-1]=met['all_evidence'];fixed_recall[pos,k-1]=met['fact_recall']
   for method,selection,timing in [('car_raw',raw,None),('car_normalized',scaled,ms)]:
    k=selection['cutoff'];met=metrics(q['gold_fact_chunk_options'],ids[:k]);row=dict(query_id=qid,question_type=q['question_type'],method=method,chunks=k,clusters=selection['clusters'],silhouette=selection['silhouette'],prompt_tokens=int(fixed_tokens[pos,k-1]),fact_recall=met['fact_recall'],all_evidence=met['all_evidence'],top40_all_evidence=int(fixed_all[pos,39]),selection_failure=int(fixed_all[pos,39] and not met['all_evidence']),selection_ms=timing)
    if method=='car_raw':
     for key in ['chunks','prompt_tokens','fact_recall','all_evidence']:assert abs(float(old[qid,method][key])-row[key])<1e-9,(qid,key)
    rows.append(row)
   for method,k in [('top16',16),('top20',20),('top40',40)]:
    for key,arr in [('prompt_tokens',fixed_tokens),('all_evidence',fixed_all),('fact_recall',fixed_recall)]:assert abs(float(old[qid,method][key])-arr[pos,k-1])<1e-9,(qid,method,key)
   d=(dist-dist.min())/np.ptp(dist);rank=np.arange(1,41);rv=float(np.var(rank));dv=float(np.var(d));nrvar=float(np.var((rank-1)/39))
   detail=dict(query_id=qid,raw=raw,normalized=scaled,raw_rank_variance_share=rv/(rv+dv),normalized_rank_variance_share=nrvar/(nrvar+dv),distance_variance=dv)
   details.append(detail);f.write(json.dumps(detail)+'\n');f.flush()
   if pos%50==0:print(f'{pos+1}/{len(queries)} elapsed={time.perf_counter()-t0:.1f}s',flush=True)
 with (out/'per_query.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 np.savez_compressed(out/'fixed_topk.npz',query_ids=np.array([q['query_id'] for q in queries]),tokens=fixed_tokens,all_evidence=fixed_all,fact_recall=fixed_recall)
 elapsed=time.perf_counter()-t0
 timings=[]
 with threadpool_limits(limits=1):
  for sample,pos in enumerate(indices):
   q=queries[pos];dist=(1-np.array([a['score'] for a in q['top40']],dtype=np.float32)).astype(float);record=dict(query_id=q['query_id'])
   for method in (['car_raw','car_normalized'] if sample%2==0 else ['car_normalized','car_raw']):
    times=[]
    for repeat in range(3):
     start=time.perf_counter();r=select(dist,normalize_rank=method=='car_normalized');times.append((time.perf_counter()-start)*1000)
     assert r==details[pos]['normalized' if method=='car_normalized' else 'raw']
    record[method]=times
   timings.append(record)
 (out/'timing.json').write_text(json.dumps(dict(n=64,seed=p['controls']['seed'],repeats=3,sample_indices=indices,rows=timings),indent=2))
 manifest=dict(protocol_sha256=sha(ROOT/'protocol.json'),script_sha256=sha(Path(__file__)),car_sha256=sha(CAR/'car.py'),n=len(queries),raw_baseline_audit_all_rows=True,raw_exact_replay_queries=64,full_evaluation_seconds=elapsed,total_seconds=time.perf_counter()-t0,platform=platform.platform(),python=sys.version,numpy=np.__version__,sklearn=sklearn.__version__,threads=1,ended_at=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat())
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2),flush=True)
if __name__=='__main__':main()
