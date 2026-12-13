import json,csv
from common import *
cache=ROOT/'cache';ss=readlines(cache/'sentences.jsonl');chunks={int(k):v for k,v in json.loads((cache/'chunks.json').read_text()).items()};qs=readlines(CAR/'results/multihop_top40/retrievals.jsonl');gold=json.loads((CAR/'multihop_data/MultiHopRAG.json').read_text())
baseline={int(r['query_id']):r for r in csv.DictReader((ROOT.parent/'taak/results/full/per_query.csv').open()) if r['method']=='top40'}
issues=[]
for q in qs:
 selected=[ss[sid] for c in q['top40'] for sid in chunks[c['chunk_id']]['sentence_ids']]
 m=evidence_metrics(gold[q['query_id']]['evidence_list'],selected,chunks);old=baseline[q['query_id']]
 if abs(m['fact_recall']-float(old['fact_recall']))>1e-10:issues.append(dict(query_id=q['query_id'],new=m,old=old))
print('ceiling discrepancies',len(issues));print(issues[:3]);assert not issues
