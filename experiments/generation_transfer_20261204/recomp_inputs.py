"""Rerun unchanged official-model scores and historical dedup+budget selector."""
from util import *
import sys,importlib.util
spec=importlib.util.spec_from_file_location('recomp_base',E/'recomp_aspects_20261118/common.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
import numpy as np,torch,tiktoken
from transformers import AutoModel,AutoTokenizer
from threadpoolctl import threadpool_limits

def prefix(items,cap,count):
 lo,hi=0,len(items)
 while lo<hi:
  mid=(lo+hi+1)//2
  if count(items[:mid])<=cap:lo=mid
  else:hi=mid-1
 assert count(items[:lo])<=cap
 assert lo==len(items) or count(items[:lo+1])>cap
 return items[:lo]

def main(split):
 torch.set_num_threads(4);torch.set_num_interop_threads(1);threadpool_limits(1,user_api='blas')
 d=base.data();p=config();ids=p[split+'_ids'];path=O/f'{split}_recomp.jsonl';done={r['query_id'] for r in lines(path)}
 prior={r['query_id']:r for r in lines(E/'recomp_study/results/details.jsonl')};ranks={r['query_id']:r for r in lines(E/'recomp/results/rankings.jsonl')}
 t=time.perf_counter();tok=AutoTokenizer.from_pretrained(str(base.MODEL),local_files_only=True);model=AutoModel.from_pretrained(str(base.MODEL),local_files_only=True).eval();load_s=time.perf_counter()-t
 def encode(text):
  with torch.inference_mode():
   b=tok([text],padding=True,truncation=True,return_tensors='pt');hidden=model(**b)[0];mask=b['attention_mask'].unsqueeze(-1).expand(hidden.size()).float()
   return (torch.sum(hidden*mask,1)/torch.clamp(mask.sum(1),min=1e-9)).numpy()[0]
 encode('warm up query');oe=tiktoken.get_encoding('o200k_base');gold=read(E/'car/multihop_data/MultiHopRAG.json')
 for j,qid in enumerate(ids):
  if qid in done:continue
  stop();q=d['qs'][qid];epoch=time.time();active=time.perf_counter();t=time.perf_counter()
  cand=[d['sentences'][sid] for c in q['top40'] for sid in d['rc'][c['chunk_id']]['sentence_ids']];assembly=time.perf_counter()-t
  t=time.perf_counter();v=encode(q['query']);encoding=time.perf_counter()-t
  t=time.perf_counter();raw=d['vectors'][[s['text_id'] for s in cand]]@v;order=np.argsort(-raw,kind='stable');scoring=time.perf_counter()-t
  assert [cand[i]['sid'] for i in order]==ranks[qid]['sids'],'Ranking differs from frozen original'
  t=time.perf_counter();seen=set();ranked=[]
  for i in order:
   c=cand[i];key=(c['doc_id'],c['text'])
   if key not in seen:seen.add(key);ranked.append(c)
  chosen=prefix(ranked,5746,lambda ss:len(oe.encode(base.prompt(q['query'],[(x['title'],x['text']) for x in ss]))));selection=time.perf_counter()-t
  assert [x['sid'] for x in chosen]==prior[qid]['methods']['dedup_budget5746']['sids'],'Selection differs from unchanged historical setting'
  elapsed=time.time()-epoch;running=time.perf_counter()-active
  metrics=base.evidence(gold[qid]['evidence_list'],chosen,d['rc'])
  append(path,dict(query_id=qid,sids=[x['sid'] for x in chosen],sentence_count=len(chosen),
   preprocessing_seconds=assembly+encoding+scoring+selection,selector_seconds=scoring+selection,
   timing=dict(assembly_seconds=assembly,query_encoding_seconds=encoding,scoring_seconds=scoring,selection_seconds=selection),
   sleep_suspected=abs(elapsed-running)>2,epoch_seconds=elapsed,active_seconds=running,**metrics))
  save(O/'preparation_progress.json',dict(stage='recomp',split=split,completed=len(done)+j+1 if not done else len(lines(path)),total=len(ids),query_id=qid,updated_at=now()))
  print('RECOMP',split,j+1,len(ids),qid,flush=True)
 save(O/f'{split}_recomp_manifest.json',dict(model_load_seconds=load_s,device='cpu',threads=4,blas_threads=1,offline_sentence_vectors=True,retrieval_seconds=None,offline_sentence_split_seconds=None,offline_sentence_embedding_seconds=None,score_and_selection_parity=True))

if __name__=='__main__':main(sys.argv[1])
