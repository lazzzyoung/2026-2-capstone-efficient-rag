from pathlib import Path
import os,re,hashlib,json,ast
ROOT=Path(__file__).resolve().parent;CAR=ROOT.parent/'car';SOURCE=ROOT.parent/'recomp-source'
os.environ['HF_HUB_OFFLINE']='1';os.environ['TOKENIZERS_PARALLELISM']='false'
os.environ['TIKTOKEN_CACHE_DIR']=str(CAR/'.cache/tiktoken')
MODEL=CAR/'.cache/huggingface/hub/models--fangyuan--hotpotqa_extractive_compressor/snapshots/25d11ad98ac802590c903af50d8735049679e8ef'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(t):return re.sub(r'[^\w]+','',t).lower()
def readlines(p):return [json.loads(x) for x in p.read_text().splitlines()]
def source_function(name):
 tree=ast.parse((SOURCE/'run_extractive_compressor.py').read_text())
 node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
 ns={};exec(compile(ast.Module(body=[node],type_ignores=[]),str(SOURCE/'run_extractive_compressor.py'),'exec'),ns)
 return ns[name]
mean_pooling=source_function('mean_pooling')

def evidence_metrics(evidence, selected, chunks):
 # Reassemble only adjacent selected spans of each original chunk, never gaps.
 grouped={}
 for s in selected:grouped.setdefault(s['chunk_id'],[]).append(s)
 texts={}
 for cid,ss in grouped.items():
  body=chunks[cid]['body'];ss=sorted(ss,key=lambda s:s['start']);runs=[]
  for s in ss:
   if runs and not body[runs[-1][1]:s['start']].strip():runs[-1]=(runs[-1][0],s['end'])
   else:runs.append((s['start'],s['end']))
  texts.setdefault(chunks[cid]['title'],[]).extend(norm(body[a:b]) for a,b in runs)
 hit=[any(norm(e['fact']) in t for t in texts.get(e['title'],[])) for e in evidence]
 return dict(fact_recall=sum(hit)/len(hit),all_evidence=int(all(hit)),kept=hit)
