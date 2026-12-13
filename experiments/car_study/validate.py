"""Independent consistency checks without rerunning the full expensive selector study."""
import json,csv,hashlib,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent;CAR=ROOT.parent/'car';sys.path.insert(0,str(CAR));from car import boundary_cut
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
protocol=json.loads((ROOT/'protocol.json').read_text());out=ROOT/'results';manifest=json.loads((out/'manifest.json').read_text());summary=json.loads((out/'summary.json').read_text())
assert sha(ROOT/'protocol.json')==manifest['protocol_sha256'];assert sha(ROOT/'run_study.py')==manifest['script_sha256']
for path,h in protocol['provenance'].items():assert sha(ROOT.parent/path)==h
queries=[json.loads(x) for x in (CAR/'results/multihop_top40/retrievals.jsonl').read_text().splitlines()];qs={q['query_id']:q for q in queries}
rows=list(csv.DictReader((out/'per_query.csv').open()));detail={d['query_id']:d for d in map(json.loads,(out/'details.jsonl').read_text().splitlines())};fixed=np.load(out/'fixed_topk.npz');pos={int(qid):i for i,qid in enumerate(fixed['query_ids'])}
assert len(rows)==4378 and len(detail)==2189
assert len({(r['query_id'],r['method']) for r in rows})==4378
for r in rows:
 qid=int(r['query_id']);q=qs[qid];k=int(r['chunks']);ids={x['chunk_id'] for x in q['top40'][:k]};hits=[bool(ids&set(opt)) for opt in q['gold_fact_chunk_options']]
 assert int(all(hits))==int(r['all_evidence']);assert abs(sum(hits)/len(hits)-float(r['fact_recall']))<1e-10
 assert int(r['prompt_tokens'])==fixed['tokens'][pos[qid],k-1]
 x=detail[qid]['raw' if r['method']=='car_raw' else 'normalized'];d=(1-np.array([a['score'] for a in q['top40']],dtype=np.float32)).astype(float);d=(d-d.min())/np.ptp(d)
 cutoff,bounds=boundary_cut(d,x['labels']);assert cutoff==k and bounds==x['boundaries']
for m,s in summary['methods'].items():
 rr=[r for r in rows if r['method']==m]
 assert len(rr)==2189 and sum(int(r['all_evidence']) for r in rr)==s['all_evidence_count']
 assert abs(np.mean([int(r['prompt_tokens']) for r in rr])-s['prompt_tokens'])<1e-8
assert int(fixed['all_evidence'][:,39].sum())==869
assert np.all(np.diff(fixed['all_evidence'],axis=1)>=0)
assert np.all(np.diff(fixed['fact_recall'],axis=1)>=0)
assert np.all(np.diff(fixed['tokens'],axis=1)>0)
result=dict(status='passed',queries=2189,paired_rows=len(rows),fixed_k_rows=int(fixed['tokens'].size),checks=['frozen protocol and source/input hashes','all baseline metric rows audited in runner','64 exact baseline replays','all evidence rows independently recomputed','every cutoff reconstructed from labels and boundary formula','fixed-k monotonicity','summary count and token recomputation'],file_hashes={p.name:sha(p) for p in [ROOT/'analyze.py',ROOT/'validate.py',out/'summary.json',out/'per_query.csv',out/'fixed_topk.npz']})
(out/'validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
