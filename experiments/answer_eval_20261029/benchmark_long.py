"""Fresh official uninstrumented LongLLMLingua preprocessing; exact cached-output checks."""
from pathlib import Path
import sys,json,time,hashlib,os
H=Path(__file__).parent;R=H.parents[1];E=R/'experiments';O=H/'results'
sys.path.insert(0,str(E/'longllmlingua_study'))
import common as lc
from threadpoolctl import threadpool_limits

def main():
 cfg=json.loads((H/'protocol.json').read_text());dest=O/'preprocessing_long.jsonl';done={r['query_id'] for r in lc.readlines(dest)} if dest.exists() else set()
 qs,chunks,gold=lc.load_data();qs={q['query_id']:q for q in qs};old={(r['query_id'],r['method']):r for r in lc.readlines(E/'longllmlingua_study/evaluation/details.jsonl')}
 t=time.perf_counter();m=lc.model();load_s=time.perf_counter()-t;threadpool_limits(1,user_api='blas')
 m.compress_prompt(['A small test sentence.','A second test sentence.'],question='What is a test?',rate=.5,rank_method='longllmlingua',condition_in_question='after_condition',condition_compare=True)
 for i,qid in enumerate(cfg['query_ids']):
  if qid in done:continue
  q=qs[qid];t=time.perf_counter();texts=lc.context_for(q,chunks);assembly=(time.perf_counter()-t)*1000
  print('LongLLMLingua START',i+1,'/24 Q',qid,flush=True);m.context_idxs=[]
  t=time.perf_counter();a=m.compress_prompt(texts,**lc.kwargs(q,.5,'+100'));selection=(time.perf_counter()-t)*1000
  assert a['compressed_prompt']==old[qid,'reduced50']['compression_only'],('compressed output differs',qid)
  t=time.perf_counter();p=lc.make_prompt(q,[a['compressed_prompt']]);packing=(time.perf_counter()-t)*1000
  assert p==old[qid,'reduced50']['prompt']
  row=dict(query_id=qid,method='long_reduced50',candidate_assembly_ms=assembly,query_encoding_ms=None,scoring_sort_ms=None,selection_ms=selection,final_prompt_ms=packing,online_preprocess_ms=assembly+selection+packing,threads=lc.torch.get_num_threads(),repeat=0,prompt_parity=True,output_sha256=hashlib.sha256(a['compressed_prompt'].encode()).hexdigest())
  with dest.open('a') as f:f.write(json.dumps(row)+'\n');f.flush()
  print('LongLLMLingua DONE',i+1,'/24',round(selection/1000,2),'seconds, parity OK',flush=True)
 (O/'preprocessing_long_manifest.json').write_text(json.dumps({'model_load_seconds':load_s,'threads':lc.torch.get_num_threads(),'repeats':1,'torch':lc.torch.__version__,'native_implementation':True,'trace_observer':False},indent=2))
if __name__=='__main__':main()
