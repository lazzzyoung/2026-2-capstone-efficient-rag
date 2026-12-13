from pathlib import Path
import sys,json,hashlib,os,datetime
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
PILOT=PROJECT/'experiments/longllmlingua_study'
sys.path.insert(0,str(PILOT))
from common import *
FULL=HERE
OUT=PROJECT/'output/2026-10-22'
METHODS=[('base25',.25,'*2'),('reduced25',.25,'+100'),('base50',.5,'*2'),('reduced50',.5,'+100')]
LABEL={k:('기본' if k.startswith('base') else '수정')+' · '+str(int(rate*100))+'% 목표' for k,rate,_ in METHODS}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def writejson(p,v):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(v,ensure_ascii=False,indent=2));os.replace(tmp,p)
def records(path):return readlines(path) if Path(path).exists() else []
COUNTS={}
def count_records(path):
 path=Path(path)
 if path not in COUNTS:COUNTS[path]=sum(1 for _ in path.open()) if path.exists() else 0
 return COUNTS[path]
def append(path,row):
 path=Path(path);count_records(path)
 with Path(path).open('a') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
 COUNTS[path]+=1
def recover(path):
 p=Path(path)
 if not p.exists():return
 b=p.read_bytes()
 if b and not b.endswith(b'\n'):
  tail=b.rfind(b'\n')+1;backup=p.with_name(p.name+'.interrupted-'+datetime.datetime.now().strftime('%Y%m%d%H%M%S'));backup.write_bytes(b[tail:]);p.write_bytes(b[:tail])
