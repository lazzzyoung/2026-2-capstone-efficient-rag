from pathlib import Path
import json,hashlib,datetime,os,time
H=Path(__file__).resolve().parent;E=H.parent;R=E.parent;O=H/'results'
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',TIKTOKEN_CACHE_DIR=str(E/'car/.cache/tiktoken'))
def read(p):return json.loads(Path(p).read_text())
def lines(p):
 if not Path(p).exists():return []
 with Path(p).open() as f:return [json.loads(s) for s in f]
def save(p,v):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(v,ensure_ascii=False,indent=2));t.replace(p)
def append(p,v):
 with Path(p).open('a') as f:f.write(json.dumps(v,ensure_ascii=False)+'\n');f.flush()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def now():return datetime.datetime.now().astimezone().isoformat()
def stop():
 if (H/'STOP').exists():raise SystemExit(75)
def config():return read(H/'protocol.json')
def mark(stage,**extra):save(O/'pipeline_status.json',dict(stage=stage,updated_at=now(),**extra))
