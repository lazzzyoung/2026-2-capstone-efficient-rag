from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import json,sys
ROOT=Path(__file__).resolve().parents[1]
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.refs=[];self.ids=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if a.get('id'):self.ids.append(a['id'])
  for key in ['href','src']:
   if a.get(key):self.refs.append(a[key])
files=[ROOT/'output/2026-10-23'/x for x in ['index.html','발표/index.html','공통기준/index.html']]
errors=[]
for p in files:
 s=Scan();s.feed(p.read_text())
 if len(s.ids)!=len(set(s.ids)):errors.append((str(p),'duplicate ID'))
 for ref in s.refs:
  u=urlsplit(ref)
  if u.scheme or ref.startswith('//'):continue
  target=(p.parent/unquote(u.path)).resolve() if u.path else p
  if not target.exists():errors.append((str(p),ref,'missing file'));continue
  if u.fragment and target.suffix=='.html':
   t=Scan();t.feed(target.read_text())
   if unquote(u.fragment) not in t.ids:errors.append((str(p),ref,'missing anchor'))
 text=p.read_text()
 for phrase in ['교수님께는','교수님한테는','추가했습니다','반영했습니다','이렇게 설명']:
  if phrase in text:errors.append((str(p),phrase,'private prose'))
result={'status':'passed' if not errors else 'failed','pages':len(files),'errors':errors}
(ROOT/'output/2026-10-23/link_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps(result,ensure_ascii=False));sys.exit(bool(errors))
