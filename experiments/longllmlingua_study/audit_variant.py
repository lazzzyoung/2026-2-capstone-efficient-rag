from common import *
import time
qs,cs,gold=load_data();q=next(q for q in qs if q['query_id']==0)
row=next(r for r in readlines(ROOT/'development/details.jsonl') if r['query_id']==0 and r['method']=='reduced50')
m=model();t=time.perf_counter();result=m.compress_prompt(context_for(q,cs),**kwargs(q,.5,'+100'))
assert result['compressed_prompt']==row['compression_only']
audit=dict(query_id=0,setting='reduced50',native_equals_instrumented=True,seconds=time.perf_counter()-t,official_source_sha256=sha(OFFICIAL/'llmlingua/prompt_compressor.py'))
(ROOT/'pilot/variant_audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit))
