"""Only classify route labels; answers are never generated here."""
import os
os.environ['HF_HUB_OFFLINE']='1';os.environ['TOKENIZERS_PARALLELISM']='false'
import json,time,hashlib,platform
from pathlib import Path
import numpy as np,torch
from transformers import AutoTokenizer,AutoModelForSeq2SeqLM
P=Path(__file__).resolve().parent;ROOT=P.parents[1];R=P/'results'
assert (R/'training_complete.json').exists()
torch.set_num_threads(4)
tok=AutoTokenizer.from_pretrained(P/'models/router-best',local_files_only=True);model=AutoModelForSeq2SeqLM.from_pretrained(P/'models/router-best',local_files_only=True).eval()
ids=[tok(x,add_special_tokens=False)['input_ids'][0] for x in 'ABC']
@torch.inference_mode()
def predict(texts):
 enc=tok(texts,padding=True,truncation=True,max_length=384,return_tensors='pt')
 out=model(**enc,decoder_input_ids=torch.zeros((len(texts),1),dtype=torch.long)).logits[:,0]
 return out[:,ids].softmax(-1).numpy(),out.argmax(-1).numpy(),enc['attention_mask'].sum(-1).numpy()
for name,qs in [('official',json.load(open(R/'test_questions.json'))),('multihop',[{'id':x['query_id'],'question':x['query']} for x in map(json.loads,(ROOT/'experiments/car/results/multihop_top40/retrievals.jsonl').read_text().splitlines())])]:
 rows=[]
 for j in range(0,len(qs),32):
  sub=qs[j:j+32];probs,greedy,length=predict([q['question'] for q in sub])
  for q,p,g,l in zip(sub,probs,greedy,length):
   k=int(p.argmax());wide=2 if k!=2 and float(p.max())<.6 else k
   rows.append({'id':q['id'],'question':q['question'],'dataset':q.get('dataset_name','MultiHop-RAG'),'probabilities':p.tolist(),'max_probability':float(p.max()),'baseline':'ABC'[k],'fallback':'ABC'[wide],'greedy_token':int(g),'greedy_is_ABC':bool(g in ids),'question_tokens':int(l)})
 (R/f'{name}_routes.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2));print(name,len(rows),flush=True)
# Warm query-by-query measurements, model and tokenizer loaded; exclude model loading.
torch.set_num_threads(1);rng=np.random.default_rng(20261007);qs=json.load(open(R/'test_questions.json'));indices=np.sort(rng.choice(len(qs),32,replace=False));predict([qs[0]['question']]);raw=[]
for i in indices:
 times=[];rules=[]
 for repeat in range(3):
  start=time.perf_counter_ns();p,_,_=predict([qs[i]['question']]);end=time.perf_counter_ns()
  a=int(p.argmax());b=2 if a!=2 and float(p.max())<.6 else a
  times.append((end-start)/1e6);rules.append((time.perf_counter_ns()-end)/1e6)
 raw.append({'index':int(i),'id':qs[i]['id'],'repeats_ms':times,'median_ms':float(np.median(times)),'decision_rule_ms':rules})
result={'n':32,'repeats':3,'threads':1,'mean_ms':float(np.mean([x['median_ms'] for x in raw])),'p95_ms':float(np.percentile([x['median_ms'] for x in raw],95)),'confidence_rule_mean_ms':float(np.mean([t for x in raw for t in x['decision_rule_ms']])),'raw':raw,'scope':'tokenization + encoder/one decoder step; no retrieval or answer generation; rule overhead separate','platform':platform.platform()}
(R/'timing.json').write_text(json.dumps(result,indent=2));print('timing',result['mean_ms'],flush=True)
