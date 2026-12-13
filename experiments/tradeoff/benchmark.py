"""Comparable selector timing, with frozen outputs checked; no retrieval/LLM."""
from pathlib import Path
import os,sys,json,csv,time,statistics,platform,hashlib
ROOT=Path(__file__).resolve().parents[2];EXP=ROOT/'experiments';HERE=Path(__file__).parent
os.environ['LOKY_MAX_CPU_COUNT']='1'
sys.path[:0]=[str(EXP/'car'),str(EXP/'taak'),str(EXP/'taak_study')]
import numpy as np
from threadpoolctl import threadpool_limits
from car import select as car
from taak import select as taak
from variant import full_window
p=json.loads((HERE/'protocol.json').read_text());cfg=p['timing']
qs=[json.loads(x) for x in (EXP/'car/results/multihop_top40/retrievals.jsonl').read_text().splitlines()]
expected={}
for folder in ['car_study','taak_study']:
 for r in csv.DictReader((EXP/folder/'results/per_query.csv').open()):expected[int(r['query_id']),r['method']]=int(r['chunks'])
methods=['top5','top10','top16','top20','top40','car_raw','car_normalized','taak_official','taak_wide']
ixs=sorted(np.random.default_rng(cfg['seed']).choice(len(qs),cfg['questions'],replace=False).tolist());rows=[]
def call(name,scores,ids):
 if name.startswith('top'):return ids[:int(name[3:])]
 if name.startswith('car'):r=car((np.float32(1)-scores).astype(float),normalize_rank=name=='car_normalized')
 elif name=='taak_official':r=taak(scores.astype(float))
 else:r=full_window(scores.astype(float))
 return ids[:r['cutoff']]
with threadpool_limits(1):
 q=qs[ixs[0]];scores=np.array([d['score'] for d in q['top40']],dtype=np.float32);ids=[d['chunk_id'] for d in q['top40']]
 for name in methods:call(name,scores,ids)
 for j,ix in enumerate(ixs):
  q=qs[ix];scores=np.array([d['score'] for d in q['top40']],dtype=np.float32);ids=[d['chunk_id'] for d in q['top40']];row={'query_id':q['query_id']}
  order=methods[j%len(methods):]+methods[:j%len(methods)]
  for name in order:
   vals=[];loops=cfg['fixed_k_inner_repeats'] if name.startswith('top') else 1
   for rep in range(cfg['repeats']):
    start=time.perf_counter_ns()
    for _ in range(loops):chosen=call(name,scores,ids)
    vals.append((time.perf_counter_ns()-start)/1e6/loops)
    assert len(chosen)==(int(name[3:]) if name.startswith('top') else expected[q['query_id'],name])
   row[name]=vals
  rows.append(row)
  print(f'timing {j+1}/{len(ixs)}',flush=True)
result={'protocol_sha256':hashlib.sha256((HERE/'protocol.json').read_bytes()).hexdigest(),'platform':platform.platform(),'sample_indices':ixs,'n':len(ixs),'repeats':cfg['repeats'],'rows':rows,'summary':{}}
for name in methods:
 v=[statistics.median(r[name]) for r in rows];result['summary'][name]={'mean_ms':statistics.mean(v),'p95_ms':float(np.percentile(v,95))}
(HERE/'results/timing.json').write_text(json.dumps(result,indent=2));print(json.dumps(result['summary'],indent=2))
