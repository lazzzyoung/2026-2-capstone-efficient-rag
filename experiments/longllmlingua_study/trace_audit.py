from common import *
from traced import TracedCompressor,reconstruct_sources
import time
qs,cs,gold=load_data();m=model(TracedCompressor);q=qs[0];contexts=context_for(q,cs)
t=time.perf_counter();r=m.compress_prompt(contexts,**kwargs(q));sources,decoded=reconstruct_sources(m,contexts)
base=json.loads((ROOT/'pilot/first.json').read_text())
assert r['compressed_prompt']==base['result']['compressed_prompt']
assert decoded.replace('<s> ','').replace('<s>','').strip()==r['compressed_prompt'].strip()
ids=[x['chunk_id'] for x in q['top40']]
hits=[any(cs[ids[i]]['title']==e['title'] and norm(e['fact']) in norm(s) for i,s in sources.items()) for e in gold[q['query_id']]['evidence_list']]
coarse=[any(ids[i] in opts for i in m.coarse_used) for opts in q['gold_fact_chunk_options']]
record=dict(query_id=q['query_id'],exact_native_output_match=True,token_trace_decoding_match=True,coarse_count=len(m.coarse_used),coarse_fact_hits=coarse,final_fact_hits=hits,seconds=time.perf_counter()-t)
(ROOT/'pilot/trace_audit.json').write_text(json.dumps(record,indent=2));(ROOT/'pilot/traced_example.json').write_text(json.dumps(dict(record=record,coarse_indices=m.coarse_used,compressed_by_context=sources,compressed=r['compressed_prompt']),ensure_ascii=False,indent=2));print(json.dumps(record,indent=2))
