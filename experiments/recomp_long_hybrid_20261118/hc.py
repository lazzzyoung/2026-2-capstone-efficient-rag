"""Small standard-library helpers, compatible with both experiment environments."""
from pathlib import Path
import json,hashlib,datetime,time,urllib.request,os
H=Path(__file__).resolve().parent;R=H.parents[1];E=R/'experiments';O=H/'results';FIRST=E/'recomp_aspects_20261118'
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',TIKTOKEN_CACHE_DIR=str(E/'car/.cache/tiktoken'))
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).open()] if Path(p).exists() else []
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def save(p,v):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(v,ensure_ascii=False,indent=2));tmp.replace(p)
def append(p,v):
 with Path(p).open('a') as f:f.write(json.dumps(v,ensure_ascii=False)+'\n');f.flush()
def now():return datetime.datetime.now().astimezone().isoformat()
def stopcheck():
 if (H/'STOP').exists():raise SystemExit(75)
def api(path,body=None):
 req=urllib.request.Request('http://127.0.0.1:11434'+path,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=900) as f:return json.load(f)
