from pathlib import Path
import sys,os,json,time,statistics,math
HERE=Path(__file__).parent;EXP=HERE.parent;sys.path[:0]=[str(EXP/'recomp'),str(EXP/'car')]
import numpy as np,torch,tiktoken
from threadpoolctl import threadpool_limits
from transformers import AutoModel,AutoTokenizer
from common import MODEL,readlines
from selector import encode,rank,budget_prefix
from variant import unique_source_sentences
from run import prompt
OUT=HERE/'results';s=json.loads((OUT/'summary.json').read_text());torch.set_num_threads(1);torch.set_num_interop_threads(1);threadpool_limits(1)
qs=readlines(EXP/'car/results/multihop_top40/retrievals.jsonl');sentences=readlines(EXP/'recomp/cache/sentences.jsonl');chunks={int(k):v for k,v in json.loads((EXP/'recomp/cache/chunks.json').read_text()).items()};vectors=np.load(EXP/'recomp/cache/sentence_embeddings.npy',mmap_mode='r');old={d['query_id']:d for d in readlines(OUT/'details.jsonl')};tokenizer=AutoTokenizer.from_pretrained(str(MODEL),local_files_only=True);model=AutoModel.from_pretrained(str(MODEL),local_files_only=True).eval();enc=tiktoken.get_encoding('o200k_base');indices=json.loads((EXP/'tradeoff/results/timing.json').read_text())['sample_indices']
methods=['recomp_s2','dedup_s2','recomp_budget2905','dedup_budget2905','recomp_budget5746','dedup_budget5746']+[x for x in s['methods'] if x.startswith('fixed_s')];fixedks=sorted({5,10,20,40}|{s['references'][x]['source_chunk_k'] for x in methods});rows=[];encode(['warm up'],model,tokenizer)
for j,ix in enumerate(indices):
 q=qs[ix];qid=q['query_id'];candidates=[sentences[sid] for c in q['top40'] for sid in chunks[c['chunk_id']]['sentence_ids']]
 def tokens(ss):return len(enc.encode(prompt(q['query'],[(x['title'],x['text']) for x in ss])))
 row={'query_id':qid}
 for name in methods[j%len(methods):]+methods[:j%len(methods)]:
  vals=[]
  for _ in range(3):
   start=time.perf_counter_ns();qv=encode([q['query']],model,tokenizer)[0];ranked,_=rank(qv,candidates,vectors)
   if name.startswith('dedup'):ranked=unique_source_sentences(ranked)
   if 'budget' in name:selected=budget_prefix(ranked,int(name.split('budget')[1]),tokens)
   else:selected=ranked[:int(name.rsplit('s',1)[1])]
   vals.append((time.perf_counter_ns()-start)/1e6)
   if not name.startswith('fixed_s'):assert [x['sid'] for x in selected]==old[qid]['methods'][name]['sids'],(qid,name)
  row[name]=vals
 for k in fixedks:
  vals=[]
  for _ in range(3):
   start=time.perf_counter_ns()
   for repeat in range(1000):chosen=q['top40'][:k]
   vals.append((time.perf_counter_ns()-start)/1e6/1000)
  row[f'top{k}']=vals
 rows.append(row);print(f'RECOMP timing {j+1}/{len(indices)}',flush=True)
result={'n':len(rows),'sample_indices':indices,'repeats':3,'torch_threads':1,'numeric_threads':1,'cached_sentence_vectors':True,'rows':rows,'summary':{}}
for name in methods+[f'top{k}' for k in fixedks]:
 vals=[statistics.median(r[name]) for r in rows];result['summary'][name]={'mean_ms':statistics.mean(vals),'p95_ms':float(np.percentile(vals,95))}
(OUT/'timing.json').write_text(json.dumps(result,indent=2));print(json.dumps(result['summary'],indent=2),flush=True)
