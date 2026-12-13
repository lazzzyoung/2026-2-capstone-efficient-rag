from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/2026-10-07'
class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[];self.text=[]
 def handle_starttag(self,t,a):
  for k,v in a:
   if k in ['href','src']:self.links.append(v)
 def handle_data(self,d):self.text.append(d)
missing=[];checks=[]
for f in OUT.rglob('*.html'):
 parser=Links();parser.feed(f.read_text())
 for link in parser.links:
  u=urlsplit(link)
  if u.scheme or not u.path:continue
  target=(f.parent/unquote(u.path)).resolve()
  if not target.exists():missing.append([str(f.relative_to(OUT)),link])
 if f.name=='index.html':
  text=' '.join(parser.text);assert '지지됨' not in text and '지지되지' not in text
  assert 'NaN' not in text and 'undefined' not in text
  assert not any(x in text for x in ['교수님께는 이렇게','교수님께 설명할 흐름','교수님께는 ~~','발표 대본']),str(f)
  checks.append(str(f.relative_to(OUT)))
car=(OUT/'CAR/index.html').read_text();assert car.index('1. CAR는 무엇')<car.index('2. 논문에서는')<car.index('3. 우리는')<car.index('4. 그러면 논문')<car.index('5. 왜 늘')
taak=(OUT/'TAA-k/index.html').read_text()
if '수정 결과' in taak:
 assert taak.index('1. TAA-k는')<taak.index('2. 논문은')<taak.index('3. 우리 원래')<taak.index('5. 무엇이')<taak.index('6. 바꿔')<taak.index('9. 우리 프로젝트')
 assert '수정 실험 대기' not in taak
assert len(checks)==9
assert not missing,missing
result={'status':'passed','pages':checks,'all_local_links_exist':True,'CAR_reading_order':'technology → paper → our experiment → comparison → modification → meaning','check_scope':'report structure and links; does not execute experiments'}
(OUT/'표시검증.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps(result,ensure_ascii=False,indent=2))
