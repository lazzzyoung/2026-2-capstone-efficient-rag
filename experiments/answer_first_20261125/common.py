"""Fresh prespecified answer-first study; no writes to historical experiments."""
from pathlib import Path
import os,sys,json,hashlib,time,datetime,urllib.request
H=Path(__file__).resolve().parent; R=H.parents[1]; E=R/'experiments'; O=H/'results'
os.environ.update(TIKTOKEN_CACHE_DIR=str(E/'car/.cache/tiktoken'),MPLCONFIGDIR='/tmp/grade-project-matplotlib')
sys.path[:0]=[str(E/'car'),str(E/'answer_pilot_20261029')]
from run import prompt
from tokenizer_local import load,render
from generate import answer_metrics
import numpy as np
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(s) for s in Path(p).open()] if Path(p).exists() else []
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,v):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(v,ensure_ascii=False,indent=2));t.replace(p)
def append(p,v):
 with Path(p).open('a') as f:f.write(json.dumps(v,ensure_ascii=False)+'\n');f.flush()
def now():return datetime.datetime.now().astimezone().isoformat()
def cfg():return read(H/'protocol.json')
def stopcheck():
 if (H/'STOP').exists():raise SystemExit(75)
def api(path,body=None):
 req=urllib.request.Request('http://127.0.0.1:11434'+path,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=900) as f:return json.load(f)
def tokenizer():
 enc,blob=load();assert blob==cfg()['model_blob_digest'];return enc
def tokens(enc,p):return 1+len(enc.encode(p,allowed_special='all'))
def dataset():
 return ({r['query_id']:r for r in lines(E/'car/results/multihop_top40/retrievals.jsonl')},
         {r['chunk_id']:r for r in lines(E/'car/multihop_data/cache/chunks.jsonl')})
def generate(enc,p,limit=64,schema=None):
 stopcheck();assert tokens(enc,p)+limit<16384,'Context overflow: never silently truncate'
 whole_started=now();whole_epoch=time.time();whole_perf=time.perf_counter()
 t=time.perf_counter();api('/api/generate',dict(model=cfg()['model'],keep_alive=0));reset=time.perf_counter()-t
 payload=dict(model=cfg()['model'],prompt=p,raw=True,stream=False,keep_alive='5m',options=dict(num_ctx=16384,num_predict=limit,temperature=0,seed=20261029))
 if schema is not None:payload['format']=schema
 started=now();epoch=time.time();t=time.perf_counter();out=api('/api/generate',payload);wall=time.perf_counter()-t;elapsed=time.time()-epoch;finished=now();out.pop('context',None)
 assert out.get('done') and out.get('prompt_eval_count')==tokens(enc,p),('token parity',out.get('prompt_eval_count'),tokens(enc,p))
 whole_elapsed=time.time()-whole_epoch;whole_active=time.perf_counter()-whole_perf
 return dict(server=out,client_seconds=wall,epoch_elapsed_seconds=elapsed,started_at=whole_started,request_started_at=started,finished_at=finished,
  whole_epoch_seconds=whole_elapsed,whole_active_seconds=whole_active,sleep_suspected=abs(whole_elapsed-whole_active)>2,
  cache_reset_seconds=reset,request_sha256=digest(json.dumps(payload,sort_keys=True)),prompt_sha256=digest(p))
