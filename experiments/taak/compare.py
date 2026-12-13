"""Replay frozen CAR Top-40 candidates; no retrieval or LLM calls."""
import os,sys,json,csv,time,hashlib,platform,argparse
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent;CAR=ROOT.parent/'car'
sys.path.insert(0,str(CAR))
os.environ['TIKTOKEN_CACHE_DIR']=str(CAR/'.cache/tiktoken')
import numpy as np
import scipy,sklearn,tiktoken
from threadpoolctl import threadpool_limits
from car import select as car_select
from run import prompt
from taak import select as taak_select

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def metrics(gold,ids):
 kept=[bool(set(o)&set(ids)) for o in gold]
 return dict(fact_recall=sum(kept)/len(kept),all_evidence=int(all(kept)))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--limit',type=int);args=ap.parse_args()
 out=ROOT/'results'/('pilot' if args.limit else 'full');out.mkdir(parents=True,exist_ok=True)
 rp=CAR/'results/multihop_top40/retrievals.jsonl';cp=CAR/'multihop_data/cache/chunks.jsonl'
 retrievals=[json.loads(x) for x in rp.read_text().splitlines()]
 if args.limit:retrievals=retrievals[:args.limit]
 chunks={x['chunk_id']:x for x in map(json.loads,cp.read_text().splitlines())}
 enc=tiktoken.get_encoding('o200k_base')
 methods=['top16','top20','top40','car_raw','taak_official'];rows=[]
 manifest=dict(status='official_selector_on_MultiHopRAG_application_test',n=len(retrievals),
  retrievals_sha256=sha(rp),chunks_sha256=sha(cp),selector_sha256=sha(ROOT/'taak.py'),
  car_sha256=sha(CAR/'car.py'),python=sys.version,numpy=np.__version__,scipy=scipy.__version__,
  sklearn=sklearn.__version__,platform=platform.platform(),machine=platform.machine(),
  threads=1,timing='one warmed call per query; rotated method order; selection only; same process',
  fixed_baseline_timing='measured cutoff dispatch, not assumed zero',
  notes=['no gold used by selectors','no retrieval/model calls','prompt token count is o200k estimate, not API usage',
   'author selector functions loaded unchanged; log10 floor window; GPD loc=0 initial guess (not fixed); CVM statistic',
   'source files API accessible although repository landing page returned not_connected; no API calls in evaluation'])
 manifest['official_source_sha256']={p.name:sha(p) for p in (ROOT/'sources/official').glob('*.py')}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
 with threadpool_limits(limits=1), (out/'details.jsonl').open('w') as details:
  for _ in range(3):
   car_select(np.linspace(0,1,40));taak_select(np.linspace(1,0,40))
  for pos,q in enumerate(retrievals):
   scores=np.array([a['score'] for a in q['top40']],dtype=np.float32)
   distances=(1-scores).astype(float);ids=[a['chunk_id'] for a in q['top40']]
   assert len(ids)==40 and len(set(ids))==40
   assert all(scores[i]>=scores[i+1] for i in range(39))
   docs=[(chunks[i]['title'],chunks[i]['text']) for i in ids]
   success=metrics(q['gold_fact_chunk_options'],ids)['all_evidence']
   assert success==q['top40_all_evidence']
   bycut={};ds={}
   rotated=methods[pos%5:]+methods[:pos%5]
   for m in rotated:
    start=time.perf_counter_ns()
    if m=='car_raw':d=car_select(distances)
    elif m=='taak_official':d=taak_select(scores.astype(float))
    else:d=dict(cutoff=int(m[3:]))
    ms=(time.perf_counter_ns()-start)/1e6;k=d['cutoff'];ds[m]=d
    if k not in bycut:bycut[k]=len(enc.encode(prompt(q['query'],docs[:k])))
    met=metrics(q['gold_fact_chunk_options'],ids[:k])
    rows.append(dict(query_id=q['query_id'],question_type=q['question_type'],method=m,chunks=k,
     prompt_tokens=bycut[k],selection_ms=ms,top40_all_evidence=success,
     selection_failure=int(success and not met['all_evidence']),**met))
   details.write(json.dumps(dict(query_id=q['query_id'],car=ds['car_raw'],taak=ds['taak_official'],
      source='official_selector'))+'\n');details.flush()
   if (pos+1)%50==0:print(f'{pos+1}/{len(retrievals)}',flush=True)
 with (out/'per_query.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 summary={'n':len(retrievals),'methods':{}}
 for m in methods:
  rr=[r for r in rows if r['method']==m];a={key:float(np.mean([r[key] for r in rr])) for key in
   ['chunks','prompt_tokens','selection_ms','fact_recall','all_evidence']}
  a['selection_ms_p95']=float(np.percentile([r['selection_ms'] for r in rr],95))
  a['all_evidence_count']=sum(r['all_evidence'] for r in rr)
  a['selection_failures']=sum(r['selection_failure'] for r in rr)
  a['selection_failure_given_top40_success']=a['selection_failures']/sum(r['top40_all_evidence'] for r in rr)
  a['cutoff_histogram']=dict(sorted(Counter(r['chunks'] for r in rr).items()))
  summary['methods'][m]=a
 old=list(csv.DictReader((CAR/'results/multihop_top40/per_query.csv').open()))+list(csv.DictReader((CAR/'results/multihop_top40/top20_per_query.csv').open()))
 lookup={(int(r['query_id']),r['method']):r for r in old}
 differences=[]
 for r in rows:
  old=lookup.get((r['query_id'],r['method']))
  if old:
   for key in ['chunks','prompt_tokens','all_evidence','fact_recall']:
    if abs(float(old[key])-r[key])>1e-8:differences.append([r['query_id'],r['method'],key,old[key],r[key]])
 summary['legacy_audit_differences']=differences
 (out/'summary.json').write_text(json.dumps(summary,indent=2))
 print(json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':main()
