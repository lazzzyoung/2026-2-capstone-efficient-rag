"""Paper-based T5-small A/B/C router; no answer generation or external calls."""
import os
os.environ['HF_HUB_OFFLINE']='1';os.environ['TOKENIZERS_PARALLELISM']='false'
import json,time,random,hashlib,platform
from pathlib import Path
import numpy as np,torch
from transformers import AutoTokenizer,AutoModelForSeq2SeqLM,get_linear_schedule_with_warmup
from sklearn.model_selection import train_test_split
P=Path(__file__).resolve().parent;R=P/'results';R.mkdir(exist_ok=True)
def write(n,x): (R/n).write_text(json.dumps(x,ensure_ascii=False,indent=2))
seed=20261007;random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);torch.set_num_threads(4)
b=P/'official/classifier/data/musique_hotpot_wiki2_nq_tqa_sqd'
data=json.load(open(b/'flan_t5_xl/binary_silver/train.json'));test=json.load(open(b/'predict.json'))
def norm(q):return ' '.join(q.lower().split())
assert not ({norm(x['question']) for x in data}&{norm(x['question']) for x in test})
# Group exact normalized duplicates to avoid train/validation leakage.
groups={}
for i,x in enumerate(data): groups.setdefault(norm(x['question']),[]).append(i)
unique=[v[0] for v in groups.values()]
# Keep duplicate questions together, retaining all original training records.
tr,va=train_test_split(unique,test_size=.2,random_state=seed,stratify=[data[i]['dataset_name']+data[i]['answer'] for i in unique])
tr=np.array([i for j in tr for i in groups[norm(data[j]['question'])]])
va=np.array([i for j in va for i in groups[norm(data[j]['question'])]])
assert not ({norm(data[i]['question']) for i in tr}&{norm(data[i]['question']) for i in va})
write('split.json',{'train':[int(i) for i in tr],'validation':[int(i) for i in va],'test_count':len(test),'question_overlap':0})
tok=AutoTokenizer.from_pretrained(P/'models/t5-small',local_files_only=True)
model=AutoModelForSeq2SeqLM.from_pretrained(P/'models/t5-small',local_files_only=True)
enc=tok([x['question'].strip() for x in data],truncation=True,max_length=384)
labels=tok(text_target=[x['answer'] for x in data])['input_ids']
labelids=[tok(x,add_special_tokens=False)['input_ids'] for x in 'ABC'];assert all(len(x)==1 for x in labelids);labelids=[x[0] for x in labelids]
def batch(ix):
 e=tok.pad({k:[v[i] for i in ix] for k,v in enc.items()},return_tensors='pt')
 e['labels']=torch.tensor([labels[i] for i in ix]);return e
opt=torch.optim.AdamW(model.parameters(),lr=3e-5,weight_decay=0.)
epochs=15;steps=epochs*((len(tr)+31)//32);sched=get_linear_schedule_with_warmup(opt,0,steps)
best=float('inf');history=[];start=time.perf_counter()
for epoch in range(1,epochs+1):
 model.train();order=np.random.permutation(tr);losses=[]
 for j in range(0,len(order),32):
  opt.zero_grad(set_to_none=True);out=model(**batch(order[j:j+32]));out.loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.);opt.step();sched.step();losses.append(out.loss.item())
  if epoch==1 and j==0:print('first batch seconds',time.perf_counter()-start,flush=True)
 model.eval();vsum=0.;correct=0
 with torch.inference_mode():
  for j in range(0,len(va),32):
   ix=va[j:j+32];out=model(**batch(ix));vsum+=out.loss.item()*len(ix)
   pred=out.logits[:,0,labelids].argmax(-1).numpy();correct+=sum(int(p)=='ABC'.index(data[i]['answer']) for p,i in zip(pred,ix))
 vloss=vsum/len(va);row={'epoch':epoch,'train_loss':float(np.mean(losses)),'validation_loss':vloss,'validation_accuracy':correct/len(va),'elapsed_s':time.perf_counter()-start};history.append(row);write('training_history.json',history);print(row,flush=True)
 if vloss<best:
  best=vloss;model.save_pretrained(P/'models/router-best');tok.save_pretrained(P/'models/router-best');write('checkpoint.json',{'best_epoch':epoch,'validation_loss':vloss,'label_token_ids':labelids,'seed':seed,'train_count':len(tr),'validation_count':len(va),'architecture':'T5-small','torch':torch.__version__,'platform':platform.platform(),'threads':4})
write('training_complete.json',{'status':'complete','seconds':time.perf_counter()-start,'epochs':epochs})
