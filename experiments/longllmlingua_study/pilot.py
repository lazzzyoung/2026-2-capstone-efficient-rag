from common import *
import time,platform
qs,cs,gold=load_data();m=model();out=ROOT/'pilot';out.mkdir(exist_ok=True)
q=qs[0];c=context_for(q,cs);t=time.perf_counter();r=m.compress_prompt(c,**kwargs(q))
r.pop('saving',None)
x=dict(query_id=q['query_id'],question=q['query'],selector_seconds=time.perf_counter()-t,result=r,ranked_context_ids=m.context_idxs[-1],model='openai-community/gpt2',device='cpu',threads=4,torch=torch.__version__,platform=platform.platform())
(out/'first.json').write_text(json.dumps(x,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in x.items() if k not in ['result','ranked_context_ids']},indent=2));print('tokens',r['origin_tokens'],r['compressed_tokens'],flush=True)
