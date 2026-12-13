"""Deterministic CPU latency sample; cold means no sentence-vector cache, not model load."""
import sys,json,time,statistics
import numpy as np,torch
from transformers import AutoTokenizer,AutoModel
from threadpoolctl import threadpool_limits
from common import *
from selector import encode,rank
sys.path.insert(0,str(CAR));from car import select as car_select
sys.path.insert(0,str(ROOT.parent/'taak'));from taak import select as taak_select

def main():
 torch.set_num_threads(4);torch.set_num_interop_threads(1);threadpool_limits(1,user_api='blas')
 cache=ROOT/'cache';sentences=readlines(cache/'sentences.jsonl');chunks={int(k):v for k,v in json.loads((cache/'chunks.json').read_text()).items()};vectors=np.load(cache/'sentence_embeddings.npy',mmap_mode='r')
 qs=readlines(CAR/'results/multihop_top40/retrievals.jsonl');indices=sorted(np.random.default_rng(20261006).choice(len(qs),16,replace=False).tolist())
 tokenizer=AutoTokenizer.from_pretrained(str(MODEL),local_files_only=True);model=AutoModel.from_pretrained(str(MODEL),local_files_only=True).eval()
 # Compare unmodified official function with separately encoded query/corpus.
 original=source_function('get_contriever_scores');original.__globals__['mean_pooling']=mean_pooling
 sample=[s['text'] for s in sentences[:4]];query=qs[0]['query']
 with torch.inference_mode():official=np.array(original(model,tokenizer,dict(query=query,retrieved_docs=[dict(text=t) for t in sample]),'cpu',-1))
 separate=encode(sample,model,tokenizer)@encode([query],model,tokenizer)[0]
 np.testing.assert_allclose(official,separate,atol=1e-3,rtol=1e-4)
 maxdiff=float(np.max(np.abs(official-separate)))
 car_select(np.linspace(0,1,40));taak_select(np.linspace(1,0,40));rows=[]
 for ix in indices:
  q=qs[ix];candidates=[sentences[sid] for c in q['top40'] for sid in chunks[c['chunk_id']]['sentence_ids']];scores=np.array([c['score'] for c in q['top40']],dtype=np.float32)
  r=dict(query_id=q['query_id'],sentences=len(candidates))
  t=time.perf_counter();car_select((1-scores).astype(float));r['car_ms']=(time.perf_counter()-t)*1000
  t=time.perf_counter();taak_select(scores.astype(float));r['taak_ms']=(time.perf_counter()-t)*1000
  t=time.perf_counter();v=encode([q['query']],model,tokenizer)[0];warm,_=rank(v,candidates,vectors);r['recomp_cached_ms']=(time.perf_counter()-t)*1000
  t=time.perf_counter();full=encode([q['query']]+[s['text'] for s in candidates],model,tokenizer);raw=full[1:]@full[0];order=np.argsort(-raw,kind='stable');r['recomp_uncached_ms']=(time.perf_counter()-t)*1000
  cached_scores=vectors[[s['text_id'] for s in candidates]]@v
  r['cached_uncached_max_score_difference']=float(np.max(np.abs(raw-cached_scores)))
  np.testing.assert_allclose(raw,cached_scores,atol=1e-3,rtol=1e-4)
  rows.append(r);print(json.dumps(r),flush=True)
 result=dict(n=len(rows),seed=20261006,sample_indices=indices,device='cpu',torch_threads=4,numerical_threads=1,batch_size=32,model_load_excluded=True,packing_excluded=True,official_function_parity_max_abs_difference=maxdiff,rows=rows,summary={})
 for k in ['car_ms','taak_ms','recomp_cached_ms','recomp_uncached_ms']:
  result['summary'][k]=dict(mean=statistics.mean(r[k] for r in rows),p95=float(np.percentile([r[k] for r in rows],95)))
 (ROOT/'results/latency.json').write_text(json.dumps(result,indent=2));print(json.dumps(result['summary'],indent=2),flush=True)
if __name__=='__main__':main()
