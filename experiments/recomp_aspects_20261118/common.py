"""Shared local-only data/API utilities; never sends gold to a selector/model."""
from pathlib import Path
import os, sys, json, hashlib, time, urllib.request, datetime
H = Path(__file__).resolve().parent
R = H.parents[1]
E = R / 'experiments'
O = H / 'results'
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false',
                  TIKTOKEN_CACHE_DIR=str(E/'car/.cache/tiktoken'), MPLCONFIGDIR='/tmp/grade-project-matplotlib')
sys.path[:0] = [str(E/'car'), str(E/'answer_pilot_20261029')]
from run import prompt
from tokenizer_local import load, render
from generate import answer_metrics
import numpy as np
MODEL = E/'car/.cache/huggingface/hub/models--fangyuan--hotpotqa_extractive_compressor/snapshots/25d11ad98ac802590c903af50d8735049679e8ef'

def read(p): return json.loads(Path(p).read_text())
def lines(p): return [json.loads(l) for l in Path(p).open()] if Path(p).exists() else []
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def save(p, value):
    p=Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    temp=p.with_suffix(p.suffix+'.tmp');temp.write_text(json.dumps(value, ensure_ascii=False, indent=2));temp.replace(p)
def append(p, row):
    with Path(p).open('a') as f: f.write(json.dumps(row, ensure_ascii=False)+'\n');f.flush()
def now(): return datetime.datetime.now().astimezone().isoformat()
def api(path, body=None):
    req=urllib.request.Request('http://127.0.0.1:11434'+path,
        data=None if body is None else json.dumps(body).encode(), headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=900) as r: return json.load(r)
def stopcheck():
    if (H/'STOP').exists(): raise SystemExit(75)
def cfg(): return read(H/'protocol.json')
def generate(text, limit=64, json_output=False):
    c=cfg(); options=dict(num_ctx=16384,num_predict=limit,temperature=0,seed=20261029)
    t=time.perf_counter();api('/api/generate',dict(model=c['model'],keep_alive=0));reset=time.perf_counter()-t
    payload=dict(model=c['model'],prompt=text,raw=True,stream=False,keep_alive='5m',options=options)
    if json_output: payload['format']={'type':'object','properties':{'requirements':{'type':'array','minItems':2,'maxItems':4,'items':{'type':'string'}}},'required':['requirements'],'additionalProperties':False}
    t=time.perf_counter(); data=api('/api/generate',payload);wall=time.perf_counter()-t
    data.pop('context',None)
    assert data.get('done') is True, data
    return dict(server=data,client_seconds=wall,cache_reset_seconds=reset,request_sha256=digest(json.dumps(payload,sort_keys=True)))
def tokenizer():
    enc,blob=load();assert blob==cfg()['model_blob_digest'];return enc
def tokens(enc, p):return 1+len(enc.encode(p,allowed_special='all'))
def data():
    return dict(qs={q['query_id']:q for q in lines(E/'car/results/multihop_top40/retrievals.jsonl')},
      chunks={c['chunk_id']:c for c in lines(E/'car/multihop_data/cache/chunks.jsonl')},
      sentences=lines(E/'recomp/cache/sentences.jsonl'),
      rc={int(k):v for k,v in read(E/'recomp/cache/chunks.json').items()},
      vectors=np.load(E/'recomp/cache/sentence_embeddings.npy',mmap_mode='r'))
def percentiles(a):
    # Average ranks for equal scores; no artificial distinction between exact ties.
    order=np.argsort(a,kind='stable');out=np.empty(len(a),float);start=0
    while start<len(a):
        end=start+1
        while end<len(a) and a[order[end]]==a[order[start]]:end+=1
        out[order[start:end]]=(start+end-1)/2/max(1,len(a)-1);start=end
    return out
def evidence(evidence_list, selected, chunks):
    import re
    norm=lambda s: re.sub(r'[^\w]+','',s).lower()
    groups={}
    for s in selected:groups.setdefault(s['chunk_id'],[]).append(s)
    texts={}
    for cid,ss in groups.items():
        body=chunks[cid]['body'];runs=[]
        for s in sorted(ss,key=lambda s:s['start']):
            if runs and not body[runs[-1][1]:s['start']].strip():runs[-1]=(runs[-1][0],s['end'])
            else:runs.append((s['start'],s['end']))
        texts.setdefault(chunks[cid]['title'],[]).extend(norm(body[a:b]) for a,b in runs)
    hit=[any(norm(e['fact']) in t for t in texts.get(e['title'],[])) for e in evidence_list]
    return dict(all_evidence=int(all(hit)),fact_recall=sum(hit)/len(hit),evidence_kept=hit)
