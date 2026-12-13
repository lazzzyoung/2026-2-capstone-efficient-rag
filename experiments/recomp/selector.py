"""Official RECOMP extractive scores with optional, explicitly experimental budgets."""
import time
import numpy as np
import torch
from common import mean_pooling

def encode(texts,model,tokenizer,batch_size=32):
 result=[]
 with torch.inference_mode():
  for i in range(0,len(texts),batch_size):
   inputs=tokenizer(texts[i:i+batch_size],padding=True,truncation=True,return_tensors='pt')
   result.append(mean_pooling(model(**inputs)[0],inputs['attention_mask']).numpy())
 return np.concatenate(result)

def rank(query_vector,candidates,sentence_vectors):
 scores=sentence_vectors[[s['text_id'] for s in candidates]] @ query_vector
 indices=np.argsort(-scores,kind='stable')
 return [candidates[i] for i in indices],scores[indices]

def budget_prefix(ranked,budget,count_tokens):
 # Contiguous prefix: never skip a costly sentence to fit a later one.
 lo=0;hi=len(ranked)
 while lo<hi:
  mid=(lo+hi+1)//2
  if count_tokens(ranked[:mid])<=budget:lo=mid
  else:hi=mid-1
 assert count_tokens(ranked[:lo])<=budget
 assert lo==len(ranked) or count_tokens(ranked[:lo+1])>budget
 return ranked[:lo]
