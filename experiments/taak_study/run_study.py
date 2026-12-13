import os,sys,json,csv,time,hashlib,platform,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent;EXP=ROOT.parent;os.environ['LOKY_MAX_CPU_COUNT']='1'
import numpy as np,scipy
from threadpoolctl import threadpool_limits
from variant import full_window,from_trace
sys.path.insert(0,str(EXP/'taak'));from taak import select as original
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def readlines(p):return [json.loads(x) for x in p.read_text().splitlines()]
def main():
 protocol=json.loads((ROOT/'protocol.json').read_text());out=ROOT/'results'
 for path,h in protocol['provenance'].items():assert sha(EXP/path)==h,path
 queries=readlines(EXP/'car/results/multihop_top40/retrievals.jsonl');baseline={d['query_id']:d['taak'] for d in readlines(EXP/'taak/results/full/details.jsonl')};old={int(r['query_id']):r for r in csv.DictReader((EXP/'taak/results/full/per_query.csv').open()) if r['method']=='taak_official'}
 fixed=np.load(EXP/'car_study/results/fixed_topk.npz');assert fixed['query_ids'].tolist()==[q['query_id'] for q in queries]
 sample=sorted(np.random.default_rng(protocol['fixed']['seed']).choice(len(queries),32,replace=False).tolist());records=[];rows=[];start=time.perf_counter()
 with threadpool_limits(1),(out/'traces.jsonl').open('w') as log:
  full_window(np.linspace(.9,.1,40));original(np.linspace(.9,.1,40))
  for i,q in enumerate(queries):
   qid=q['query_id'];scores=np.asarray([x['score'] for x in q['top40']],dtype=np.float32).astype(float);t=time.perf_counter();result=full_window(scores,trace=True);trace_ms=(time.perf_counter()-t)*1000
   old_detail=baseline[qid];window=result['original_window']
   assert all(window[k]==old_detail[k] for k in window)
   reconstructed=from_trace(result['trace'],window['window_min'],window['window_max']);assert reconstructed==old_detail['cutoff'],(qid,reconstructed,old_detail)
   if i in sample:assert original(scores)==old_detail
   new_k=result['cutoff'];assert from_trace(result['trace'],1,40)==new_k
   indices=[x['chunk_id'] for x in q['top40']];need=[]
   for options in q['gold_fact_chunk_options']:
    ranks=[j+1 for j,cid in enumerate(indices) if cid in options];need.append(min(ranks) if ranks else 41)
   required=max(need);max_orig=min(window['window_max'],35);record=dict(query_id=qid,raw_cutoff=reconstructed,wide_cutoff=new_k,required_cutoff=required,original_max=max_orig,trace_ms=trace_ms,**result);records.append(record)
   for method,k in [('taak_official',reconstructed),('taak_wide',new_k)]:
    hit=[bool(set(o)&set(indices[:k])) for o in q['gold_fact_chunk_options']];all_kept=int(all(hit));recall=sum(hit)/len(hit);assert all_kept==fixed['all_evidence'][i,k-1];assert abs(recall-fixed['fact_recall'][i,k-1])<1e-10
    row=dict(query_id=qid,question_type=q['question_type'],method=method,chunks=k,prompt_tokens=int(fixed['tokens'][i,k-1]),fact_recall=recall,all_evidence=all_kept,top40_all_evidence=int(required<=40),selection_failure=int(required<=40 and not all_kept),knee=window['knee'],window_min=max(1,window['window_min']) if method=='taak_official' else 1,window_max=max_orig if method=='taak_official' else 35,required_cutoff=required)
    if method=='taak_official':
     for key in ['chunks','prompt_tokens','fact_recall','all_evidence']:assert abs(float(old[qid][key])-row[key])<1e-9,(qid,key)
    rows.append(row)
   log.write(json.dumps(record,allow_nan=False)+'\n');log.flush()
   if i%25==0:print(f'{i+1}/{len(queries)} elapsed={time.perf_counter()-start:.1f}s',flush=True)
 with (out/'per_query.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 full_seconds=time.perf_counter()-start;timing=[]
 with threadpool_limits(1):
  for j,i in enumerate(sample):
   q=queries[i];scores=np.array([x['score'] for x in q['top40']],dtype=np.float32).astype(float);r=dict(query_id=q['query_id'])
   for method in (['taak_official','taak_wide'] if j%2==0 else ['taak_wide','taak_official']):
    times=[]
    for _ in range(3):
     t=time.perf_counter();result=original(scores) if method=='taak_official' else full_window(scores);times.append((time.perf_counter()-t)*1000);assert result['cutoff']==records[i]['raw_cutoff' if method=='taak_official' else 'wide_cutoff']
    r[method]=times
   timing.append(r)
   if j%8==0:print(f'timing {j+1}/32',flush=True)
 (out/'timing.json').write_text(json.dumps(dict(n=32,seed=protocol['fixed']['seed'],sample_indices=sample,repeats=3,rows=timing),indent=2))
 manifest=dict(protocol_sha256=sha(ROOT/'protocol.json'),selector_sha256=sha(ROOT/'variant.py'),runner_sha256=sha(Path(__file__)),n=len(queries),direct_original_replays=32,all_original_reconstructions_verified=True,full_seconds=full_seconds,total_seconds=time.perf_counter()-start,python=sys.version,numpy=np.__version__,scipy=scipy.__version__,platform=platform.platform(),threads=1,ended_at=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat())
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2),flush=True)
if __name__=='__main__':main()
