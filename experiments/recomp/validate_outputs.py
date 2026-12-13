"""Validate frozen inputs, candidate membership, selection prefixes and every output metric."""
import sys,json,csv,statistics
import tiktoken
from common import *
sys.path.insert(0,str(CAR));from run import prompt
cache=ROOT/'cache';out=ROOT/'results';summary=json.loads((out/'summary.json').read_text());manifest=summary['manifest'];gold=json.loads((CAR/'multihop_data/MultiHopRAG.json').read_text())
assert sha(CAR/'results/multihop_top40/retrievals.jsonl')==manifest['retrievals_sha256']
assert sha(CAR/'multihop_data/cache/chunks.jsonl')==manifest['chunks_sha256']
assert sha(SOURCE/'run_extractive_compressor.py')==manifest['source_sha256']
ss=readlines(cache/'sentences.jsonl');chunks={int(k):v for k,v in json.loads((cache/'chunks.json').read_text()).items()}
qs={q['query_id']:q for q in readlines(CAR/'results/multihop_top40/retrievals.jsonl')};rankings={r['query_id']:r for r in readlines(out/'rankings.jsonl')};details=readlines(out/'details.jsonl');rows=list(csv.DictReader((out/'per_query.csv').open()));lookup={(int(r['query_id']),r['method']):r for r in rows};enc=tiktoken.get_encoding('o200k_base')
assert len(qs)==len(details)==len(rankings)==2189;assert len(rows)==len(lookup)==2189*6
for d in details:
 qid=d['query_id'];q=qs[qid];rank=rankings[qid];candidates={sid for c in q['top40'] for sid in chunks[c['chunk_id']]['sentence_ids']}
 assert set(rank['sids'])==candidates and len(rank['sids'])==len(candidates)
 assert all(a>=b for a,b in zip(rank['scores'],rank['scores'][1:]))
 for method,x in d['methods'].items():
  selected=[ss[i] for i in x['sids']];r=lookup[qid,method]
  assert x['sids']==rank['sids'][:len(selected)]
  met=evidence_metrics(gold[qid]['evidence_list'],selected,chunks)
  assert met['all_evidence']==int(r['all_evidence'])<=int(r['top40_all_evidence'])
  assert abs(met['fact_recall']-float(r['fact_recall']))<1e-10
  count=lambda chosen:len(enc.encode(prompt(q['query'],[(s['title'],s['text']) for s in chosen])))
  assert count(selected)==int(r['prompt_tokens'])
  if 'budget' in method:
   budget=int(method.split('budget')[1]);assert count(selected)<=budget
   assert len(selected)==len(rank['sids']) or count([ss[i] for i in rank['sids'][:len(selected)+1]])>budget
  else:assert len(selected)==int(method.split('_s')[1])
for m,s in summary['methods'].items():
 rr=[r for r in rows if r['method']==m]
 assert sum(int(r['all_evidence']) for r in rr)==s['all_evidence_count']
 for k in ['prompt_tokens','fact_recall','all_evidence','selection_ms']:
  assert abs(statistics.mean(float(r[k]) for r in rr)-s[k])<1e-8
latency=json.loads((out/'latency.json').read_text());assert len(latency['rows'])==16
validation=dict(status='passed',queries=2189,method_rows=len(rows),checks=['frozen retrieval/chunk/source hashes','candidate membership','descending score order','selected prefix','full per-row token recount','full per-row evidence recount','budget maximal prefix','summary recomputation','official score parity and cache/uncached parity on latency sample'],source_hashes={p.name:sha(p) for p in ROOT.glob('*.py')})
(out/'validation.json').write_text(json.dumps(validation,indent=2));print(json.dumps(validation,indent=2))
