"""Independently validate the entire study using saved candidates and fit traces."""
import sys,json,csv,hashlib
from pathlib import Path
import numpy as np
from scipy.stats import cramervonmises
ROOT=Path(__file__).resolve().parent;EXP=ROOT.parent;OUT=ROOT/'results'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def readlines(p):return [json.loads(x) for x in p.read_text().splitlines()]
protocol=json.loads((ROOT/'protocol.json').read_text());manifest=json.loads((OUT/'manifest.json').read_text());summary=json.loads((OUT/'summary.json').read_text());traces=readlines(OUT/'traces.jsonl');rows=list(csv.DictReader((OUT/'per_query.csv').open()));qs={q['query_id']:q for q in readlines(EXP/'car/results/multihop_top40/retrievals.jsonl')};trace_by_id={t['query_id']:t for t in traces};old={d['query_id']:d['taak'] for d in readlines(EXP/'taak/results/full/details.jsonl')};fixed=np.load(EXP/'car_study/results/fixed_topk.npz');positions={int(qid):i for i,qid in enumerate(fixed['query_ids'])}
for f,h in protocol['provenance'].items():assert sha(EXP/f)==h,f
assert sha(ROOT/'protocol.json')==manifest['protocol_sha256'];assert sha(ROOT/'variant.py')==manifest['selector_sha256'];assert sha(ROOT/'run_study.py')==manifest['runner_sha256']
assert len(traces)==len(trace_by_id)==2189 and len(rows)==4378
assert len({(r['query_id'],r['method']) for r in rows})==len(rows)
rechecked=0
for t in traces:
 q=qs[t['query_id']];scores=np.array([x['score'] for x in q['top40']],dtype=np.float32).astype(float);assert [r['k'] for r in t['trace']]==list(range(1,36))
 valid=[r for r in t['trace'] if r.get('statistic') is not None and np.isfinite(r['statistic'])]
 expected=min(valid,key=lambda r:(r['statistic'],r['k']))['k'] if valid else 1;assert expected==t['wide_cutoff']
 w=t['original_window'];lo=max(1,w['window_min']);hi=min(35,w['window_max']);subset=[r for r in valid if lo<=r['k']<=hi]
 expected=min(subset,key=lambda r:(r['statistic'],r['k']))['k'] if subset else lo
 assert expected==t['raw_cutoff']==old[t['query_id']]['cutoff']
 for r in valid:
  k=r['k'];tail=scores[k]-scores[k:];recomputed=float(cramervonmises(tail,'genpareto',args=r['params']).statistic)
  assert abs(recomputed-r['statistic'])<1e-10;rechecked+=1
for r in rows:
 qid=int(r['query_id']);q=qs[qid];k=int(r['chunks']);ids={x['chunk_id'] for x in q['top40'][:k]};hit=[bool(ids&set(o)) for o in q['gold_fact_chunk_options']]
 assert int(all(hit))==int(r['all_evidence']);assert abs(sum(hit)/len(hit)-float(r['fact_recall']))<1e-10
 assert int(r['prompt_tokens'])==fixed['tokens'][positions[qid],k-1]
 assert 1<=k<=35
for m,stat in summary['methods'].items():
 rr=[r for r in rows if r['method']==m];assert len(rr)==2189
 for field in ['chunks','prompt_tokens','all_evidence','fact_recall']:assert abs(np.mean([float(r[field]) for r in rr])-stat[field])<1e-9
 assert sum(int(r['all_evidence']) for r in rr)==stat['all_evidence_count']
assert summary['mechanism']['expanded_window_can_retain_all']==int(fixed['all_evidence'][:,34].sum())
result=dict(status='passed',queries=2189,paired_rows=len(rows),independently_recomputed_CvM_statistics=rechecked,checks=['frozen input/protocol/selector hashes','all original-window decisions reconstructed and matched','all widened-window minima independently selected','every valid CvM statistic recomputed from saved params','every source-specific gold evidence result recomputed','token lookup checked against exact shared prompt cache','aggregate metrics checked'],source_hashes={p.name:sha(p) for p in ROOT.glob('*.py')})
(OUT/'validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
