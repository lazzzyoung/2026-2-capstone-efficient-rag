"""Check output alignment, recomputed evidence, baseline reproducibility and source hashes."""
from pathlib import Path
import json,csv,hashlib
ROOT=Path(__file__).resolve().parent;out=ROOT/'results/full';car=ROOT.parent/'car'
rs=list(csv.DictReader((out/'per_query.csv').open()))
qs={q['query_id']:q for q in map(json.loads,(car/'results/multihop_top40/retrievals.jsonl').read_text().splitlines())}
s=json.loads((out/'summary.json').read_text());m=json.loads((out/'manifest.json').read_text())
assert len(qs)==2189 and len(rs)==2189*5
assert len({(r['query_id'],r['method']) for r in rs})==len(rs)
assert not s['legacy_audit_differences'],s['legacy_audit_differences'][:5]
for r in rs:
 q=qs[int(r['query_id'])];k=int(r['chunks']);ids={c['chunk_id'] for c in q['top40'][:k]}
 kept=[bool(ids&set(g)) for g in q['gold_fact_chunk_options']]
 assert int(r['all_evidence'])==int(all(kept))
 assert abs(float(r['fact_recall'])-sum(kept)/len(kept))<1e-12
 if r['method']=='taak_official':assert 1<=k<=35
 if r['method'].startswith('top'):assert k==int(r['method'][3:])
for name,h in m['official_source_sha256'].items():
 assert hashlib.sha256((ROOT/'sources/official'/name).read_bytes()).hexdigest()==h
assert hashlib.sha256((car/'results/multihop_top40/retrievals.jsonl').read_bytes()).hexdigest()==m['retrievals_sha256']
assert hashlib.sha256((car/'multihop_data/cache/chunks.jsonl').read_bytes()).hexdigest()==m['chunks_sha256']
assert all(sum(a['cutoff_histogram'].values())==2189 for a in s['methods'].values())
print('PASS: 10,945 unique rows, 2,189 aligned queries, all evidence recomputed, exact legacy metrics, source/input hashes, cutoff bounds.')
(out/'validation.txt').write_text('PASS: 10,945 unique method-query rows; 2,189 identical query sets; independently recomputed evidence; unchanged input/source SHA256; exact legacy quality/token metrics; valid cutoff bounds.\n')
