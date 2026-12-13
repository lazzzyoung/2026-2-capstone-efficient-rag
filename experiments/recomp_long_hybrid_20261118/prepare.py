"""Fresh RECOMP scoring and protection; all decisions before gold evaluation."""
from hc import *
import sys
sys.path.insert(0,str(FIRST))
import common as base
from study import prefix,unique_indices
import numpy as np,torch,tiktoken
from transformers import AutoTokenizer,AutoModel
from threadpoolctl import threadpool_limits

def main():
 c=read(H/'protocol.json');d=base.data();enc=base.tokenizer();oe=tiktoken.get_encoding('o200k_base')
 torch.set_num_threads(4);torch.set_num_interop_threads(1);threadpool_limits(1,user_api='blas')
 t=time.perf_counter();tok=AutoTokenizer.from_pretrained(str(base.MODEL),local_files_only=True);model=AutoModel.from_pretrained(str(base.MODEL),local_files_only=True).eval();load_s=time.perf_counter()-t
 def encode(text):
  with torch.inference_mode():
   b=tok([text],padding=True,truncation=True,return_tensors='pt');hidden=model(**b)[0];mask=b['attention_mask'].unsqueeze(-1).expand(hidden.size()).float()
   return (torch.sum(hidden*mask,1)/torch.clamp(mask.sum(1),min=1e-9)).numpy()[0]
 encode('warm up query');done={r['query_id'] for r in lines(O/'prepared.jsonl')}
 old={r['query_id']:r for r in lines(E/'recomp_study/results/details.jsonl')}
 for qi,qid in enumerate(c['query_ids']):
  if qid in done:continue
  stopcheck();q=d['qs'][qid];t=time.perf_counter()
  cand=[d['sentences'][sid] for x in q['top40'] for sid in d['rc'][x['chunk_id']]['sentence_ids']];assembly=time.perf_counter()-t
  t=time.perf_counter();v=encode(q['query']);encoding=time.perf_counter()-t
  t=time.perf_counter();raw=d['vectors'][[s['text_id'] for s in cand]]@v;idx=unique_indices(cand,raw);ranked=[cand[i] for i in idx];scoring=time.perf_counter()-t
  plain=lambda ss:base.prompt(q['query'],[(s['title'],s['text']) for s in ss])
  pack=lambda ss:base.render(plain(ss))
  t=time.perf_counter();selected=prefix(ranked,5746,lambda ss:len(oe.encode(plain(ss))));a_selection=time.perf_counter()-t
  assert [s['sid'] for s in selected]==old[qid]['methods']['dedup_budget5746']['sids']
  t=time.perf_counter();ap=pack(selected);cap=base.tokens(enc,ap);a_packing=time.perf_counter()-t
  t=time.perf_counter();pcap=max(base.tokens(enc,pack([])),int(cap*c['protected_fraction']))
  protected=prefix(ranked,pcap,lambda ss:base.tokens(enc,pack(ss)));h_selection=time.perf_counter()-t
  t=time.perf_counter();protected_block='\n\n'.join(f'Document {i+1}: {s["title"]}\n{s["text"]}' for i,s in enumerate(protected));h_packing=time.perf_counter()-t
  # Car prompt includes text exactly in this Document format; assert serialization.
  # Exact block compatibility is checked in compression.py against make_prompt.
  timing=dict(assembly_seconds=assembly,query_encoding_seconds=encoding,scoring_seconds=scoring,
      selection_seconds=a_selection,packing_seconds=a_packing,online_seconds=assembly+encoding+scoring+a_selection+a_packing)
  hybrid_pre=assembly+encoding+scoring+h_selection+h_packing
  append(O/'prepared.jsonl',dict(query_id=qid,question=q['query'],question_type=q['question_type'],token_cap=cap,
    baseline=dict(method='A',prompt=ap,prompt_sha256=digest(ap),expected_prompt_tokens=cap,sids=[s['sid'] for s in selected],preprocessing=timing),
    protected_sids=[s['sid'] for s in protected],protected_block=protected_block,protected_token_cap=pcap,
    hybrid_base_seconds=hybrid_pre,hybrid_base_components=dict(assembly_seconds=assembly,query_encoding_seconds=encoding,scoring_seconds=scoring,selection_seconds=h_selection,packing_seconds=h_packing)))
  save(O/'progress.json',dict(stage='recomp_preparation',completed=qi+1,total=30,updated_at=now()))
 save(O/'recomp_manifest.json',dict(model_load_seconds=load_s,threads=4,blas_threads=1,retrieval_seconds=None,offline_sentence_embedding_seconds=None))
if __name__=='__main__':main()
