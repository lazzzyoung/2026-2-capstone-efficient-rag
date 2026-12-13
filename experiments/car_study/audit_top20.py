"""Audit CAR versus Top-20; replay only the 39 differing selection lengths."""
import csv,json,collections,sys,hashlib
from pathlib import Path
import numpy as np
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parent;CAR=ROOT.parent/'car';OUT=ROOT/'results'
sys.path.insert(0,str(CAR))
from car import select
from run import prompt
import tiktoken
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
protocol=json.loads((ROOT/'protocol.json').read_text())
for name,h in protocol['provenance'].items():assert sha(ROOT.parent/name)==h,name
rows=[r for r in csv.DictReader((OUT/'per_query.csv').open()) if r['method']=='car_raw']
f=np.load(OUT/'fixed_topk.npz');assert [int(r['query_id']) for r in rows]==f['query_ids'].tolist()
qs={q['query_id']:q for q in map(json.loads,(CAR/'results/multihop_top40/retrievals.jsonl').read_text().splitlines())}
chunks={c['chunk_id']:c for c in map(json.loads,(CAR/'multihop_data/cache/chunks.jsonl').read_text().splitlines())}
enc=tiktoken.get_encoding('o200k_base');changed=[];pairs=collections.Counter()
with threadpool_limits(1):
 for i,r in enumerate(rows):
  q=qs[int(r['query_id'])];k=int(r['chunks']);ids=[x['chunk_id'] for x in q['top40']]
  hits=lambda n:[bool(set(ids[:n])&set(o)) for o in q['gold_fact_chunk_options']]
  hc,ht=hits(k),hits(20)
  assert int(all(hc))==int(r['all_evidence']);assert int(all(ht))==f['all_evidence'][i,19]
  assert abs(sum(hc)/len(hc)-float(r['fact_recall']))<1e-12
  assert abs(sum(ht)/len(ht)-f['fact_recall'][i,19])<1e-12
  assert int(r['prompt_tokens'])==f['tokens'][i,k-1]
  pairs['both_success' if all(hc) and all(ht) else 'car_only' if all(hc) else 'top20_only' if all(ht) else 'both_failure']+=1
  if k==20:continue
  dist=(1-np.array([x['score'] for x in q['top40']],dtype=np.float32)).astype(float)
  assert select(dist,normalize_rank=False)['cutoff']==k
  docs=[(chunks[c]['title'],chunks[c]['text']) for c in ids]
  assert len(enc.encode(prompt(q['query'],docs[:k])))==int(r['prompt_tokens'])
  assert len(enc.encode(prompt(q['query'],docs[:20])))==int(f['tokens'][i,19])
  changed.append(dict(query_id=q['query_id'],car_cutoff=k,car_tokens=int(r['prompt_tokens']),top20_tokens=int(f['tokens'][i,19]),car_hits=hc,top20_hits=ht,car_all=all(hc),top20_all=all(ht)))
s=dict(status='passed',n=len(rows),distribution=dict(collections.Counter(int(r['chunks']) for r in rows)),car_tokens_mean=sum(int(r['prompt_tokens']) for r in rows)/len(rows),top20_tokens_mean=float(f['tokens'][:,19].mean()),total_token_difference=sum(int(r['prompt_tokens']) for r in rows)-int(f['tokens'][:,19].sum()),car_all_count=sum(int(r['all_evidence']) for r in rows),top20_all_count=int(f['all_evidence'][:,19].sum()),paired_outcomes=dict(pairs),all_outcome_differences=sum(x['car_all']!=x['top20_all'] for x in changed),fact_hit_differences=[x for x in changed if x['car_hits']!=x['top20_hits']],car_mean_fact_recall=sum(float(r['fact_recall']) for r in rows)/len(rows),top20_mean_fact_recall=float(f['fact_recall'][:,19].mean()),changed_rows=changed,replayed_selectors=len(changed),recomputed_prompts=2*len(changed),checks=['frozen input and implementation hashes','all questions independently evaluated from source-specific gold evidence','all 39 differing cutoffs replayed','all 78 differing prompts reconstructed and tokenized'],audit_script_sha256=sha(Path(__file__)))
(OUT/'top20_audit.json').write_text(json.dumps(s,ensure_ascii=False,indent=2))
print(json.dumps({k:v for k,v in s.items() if k!='changed_rows'},ensure_ascii=False,indent=2))
