"""Independent artifact checks: provenance, budgets, unchanged order, and metrics."""
from pathlib import Path
import json,csv,sys,hashlib
HERE=Path(__file__).parent;EXP=HERE.parent;OUT=HERE/'results';sys.path.insert(0,str(EXP/'recomp'))
from common import readlines,evidence_metrics
from variant import unique_source_sentences
# Adversarial case: duplicate in same article removed; same text from another article retained.
ss=[{'doc_id':1,'text':'A','sid':0},{'doc_id':1,'text':'A','sid':1},{'doc_id':2,'text':'A','sid':2},{'doc_id':1,'text':'B','sid':3}]
assert [x['sid'] for x in unique_source_sentences(ss)]==[0,2,3]
manifest=json.loads((OUT/'manifest.json').read_text())
for p,h in manifest['source_sha256'].items():assert hashlib.sha256((EXP/p).read_bytes()).hexdigest()==h,p
sentences=readlines(EXP/'recomp/cache/sentences.jsonl');chunks={int(k):v for k,v in json.loads((EXP/'recomp/cache/chunks.json').read_text()).items()};gold=json.loads((EXP/'car/multihop_data/MultiHopRAG.json').read_text());details=readlines(OUT/'details.jsonl');rows=list(csv.DictReader((OUT/'per_query.csv').open()));by={(int(r['query_id']),r['method']):r for r in rows};ranks={r['query_id']:r['sids'] for r in readlines(EXP/'recomp/results/rankings.jsonl')};checks=0
for d in details:
 qid=d['query_id'];ranked=ranks[qid];unique=[];seen=set()
 for sid in ranked:
  x=sentences[sid];key=(x['doc_id'],x['text'])
  if key not in seen:unique.append(sid);seen.add(key)
 for name,v in d['methods'].items():
  ids=v['sids'];source=unique if name.startswith('dedup') else ranked;assert ids==source[:len(ids)]
  selected=[sentences[sid] for sid in ids];metric=evidence_metrics(gold[qid]['evidence_list'],selected,chunks);r=by[qid,name]
  assert metric['kept']==v['kept'];assert metric['all_evidence']==int(r['all_evidence']);assert abs(metric['fact_recall']-float(r['fact_recall']))<1e-9
  if 'budget' in name:assert int(r['prompt_tokens'])<=int(name.split('budget')[1])
  checks+=1
assert manifest['baseline_parity_rows']==2189*6
result={'status':'passed','queries':len(details),'validated_selection_rows':checks,'unchanged_baseline_replay_rows':manifest['baseline_parity_rows'],'same_source_dedup_cross_source_preserved':True,'evidence_recomputed_for_every_selection':True,'budgets_and_stable_prefix_verified':True,'source_hashes_verified':True}
(OUT/'validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
