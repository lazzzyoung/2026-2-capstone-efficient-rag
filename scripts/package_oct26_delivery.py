"""Bundle current audience-facing reports and figures into an offline HTML file."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import re,base64,mimetypes,json,hashlib,html
ROOT=Path(__file__).resolve().parents[1];SOURCE=ROOT/'output/2026-10-07';OUT=ROOT/'output/2026-10-26/전달용';OUT.mkdir(parents=True,exist_ok=True)
PAGES=[
 ('home','전체 현황',ROOT/'output/2026-10-23/index.html'),
 ('criteria','공통 기준',ROOT/'output/2026-10-23/공통기준/index.html'),
 ('comparison','종합 비교',SOURCE/'종합비교/index.html'),
 ('car','CAR',SOURCE/'CAR/index.html'),
 ('taak','TAA-k',SOURCE/'TAA-k/index.html'),
 ('recomp','RECOMP',SOURCE/'RECOMP/index.html'),
 ('adaptive','Adaptive-RAG',SOURCE/'Adaptive-RAG/index.html'),
 ('long','LongLLMLingua',ROOT/'output/2026-10-15/LongLLMLingua/index.html'),
 ('dps','DPS · 재현 보류',ROOT/'output/2026-10-15/DPS/index.html')]

lookup={p.resolve():key for key,_,p in PAGES};assets={};references=[]
# Historical navigation resolves to the corresponding self-contained chapter.
for date in ['2026-10-07','2026-10-15','2026-10-22']:
 lookup[(ROOT/'output'/date/'index.html').resolve()]='home'
 lookup[(ROOT/'output'/date/'공통기준/index.html').resolve()]='criteria'
for name,key in [('LongLLMLingua','long'),('DPS','dps')]:lookup[(SOURCE/name/'index.html').resolve()]=key

class Bundle(HTMLParser):
 def __init__(self,key,path):super().__init__(convert_charrefs=False);self.key=key;self.path=path;self.out=[];self.anchor_stack=[]
 def rewrite(self,tag,attrs,raw):
  d=dict(attrs)
  if 'id' in d:raw=re.sub(r'\bid\s*=\s*([\"\']).*?\1',lambda m:'id="'+self.key+'--'+html.escape(d['id'],quote=True)+'"',raw,count=1,flags=re.S)
  if tag=='img':
   src=d['src'];u=urlsplit(src);assert not u.scheme,src;p=(self.path.parent/unquote(u.path)).resolve();assert p.exists(),p
   content=p.read_bytes();assets[str(p.relative_to(ROOT))]=hashlib.sha256(content).hexdigest();mime=mimetypes.guess_type(p.name)[0] or 'application/octet-stream';uri='data:'+mime+';base64,'+base64.b64encode(content).decode();raw=re.sub(r'\bsrc\s*=\s*([\"\']).*?\1',lambda m:'src="'+uri+'"',raw,count=1,flags=re.S)
  if tag=='a':
   href=d.get('href','');u=urlsplit(href)
   if not u.scheme:
    dest=(self.path.parent/unquote(u.path)).resolve() if u.path else self.path.resolve()
    if dest in lookup:
     target=lookup[dest]+('--'+unquote(u.fragment) if u.fragment else '')
     raw=re.sub(r'\bhref\s*=\s*([\"\']).*?\1',lambda m:'href="#'+html.escape(target,quote=True)+'"',raw,count=1,flags=re.S);self.anchor_stack.append('a')
    else:
     # Archive paths are not distributable presentation navigation; keep their labels as provenance.
     references.append({'page':self.key,'reference':href});raw='<span class="archive-reference" title="实验原资料，未包含在演示文件中">'.replace('实验原资料，未包含在演示文件中','별도 실험 원자료');self.anchor_stack.append('span')
   else:
    assert u.scheme in ['http','https','mailto'],href
    raw=raw[:-1]+' target="_blank" rel="noopener noreferrer">';self.anchor_stack.append('a')
  return raw
 def handle_starttag(self,t,a):self.out.append(self.rewrite(t,a,self.get_starttag_text()))
 def handle_startendtag(self,t,a):self.out.append(self.rewrite(t,a,self.get_starttag_text()))
 def handle_endtag(self,t):
  if t=='a':t=self.anchor_stack.pop()
  self.out.append('</'+t+'>')
 def handle_data(self,d):self.out.append(d)
 def handle_entityref(self,n):self.out.append('&'+n+';')
 def handle_charref(self,n):self.out.append('&#'+n+';')
 def handle_comment(self,d):pass
articles=[];styles=[]
for key,label,path in PAGES:
 text=path.read_text();styles.extend(re.findall(r'<style[^>]*>(.*?)</style>',text,re.S));body=re.search(r'<main[^>]*>(.*?)</main>',text,re.S).group(1)
 # The delivery file contains method reports, without the dated presentation chapter.
 if key=='home':
  body=re.sub(r'<div class="box"><h2><a href="발표/index.html">.*?</div>','',body,flags=re.S)
  body=body.replace('졸업프로젝트 · 2026.10.23','졸업프로젝트').replace('RAG 기법별 연구 현황','RAG 논문별 실험 보고서')
 def remove_presentation_link(match):
  href=html.unescape(match.group(1));u=urlsplit(href)
  if not u.scheme and u.path:
   target=(path.parent/unquote(u.path)).resolve()
   if target==(ROOT/'output/2026-10-23/발표/index.html').resolve():return ''
  return match.group(0)
 body=re.sub(r'<a\b[^>]*href="([^"]+)"[^>]*>.*?</a>',remove_presentation_link,body,flags=re.S)
 body=re.sub(r'<p[^>]*>\s*</p>','',body)
 body=body.replace(' · </p>','</p>')

 # Use plain semantic chunk labels in the fictional illustration only.
 if key=='recomp':body=body.replace('A · 기사 ① / 조각 128','A · 기사 ① / 앞 조각').replace('같은 A · 기사 ① / 조각 129','같은 A · 기사 ① / 다음 조각')
 p=Bundle(key,path);p.feed(body);assert not p.anchor_stack
 articles.append('<article id="'+key+'" class="chapter" data-label="'+html.escape(label)+'">'+''.join(p.out)+'</article>')
extra='''html{scroll-behavior:smooth}body{padding-top:112px}.chapter[hidden]{display:none!important}.bundle-header{position:fixed;top:0;left:0;right:0;z-index:100;background:#172126f5;border-bottom:1px solid #42555f;padding:10px max(16px,calc((100vw - 1080px)/2));backdrop-filter:blur(8px)}.bundle-top{display:flex;align-items:center;gap:12px;justify-content:space-between}.bundle-title{font-size:14px;color:#c1cdd2}.bundle-tools{display:flex;gap:8px;flex-shrink:0}button{cursor:pointer;color:#f5f7f4;background:#22323a;border:1px solid #526570;border-radius:6px;padding:6px 10px;font:inherit;font-size:13px}.bundle-tabs{display:flex;gap:8px;overflow-x:auto;white-space:nowrap;margin:8px 0 0;padding-bottom:5px}.bundle-tabs a{text-decoration:none;padding:3px 9px;font-size:14px;border-radius:5px}.bundle-tabs a[aria-current="page"]{background:#65dcc0;color:#172126}.archive-reference{color:#b4c3ca}article{scroll-margin-top:130px}section[id]{scroll-margin-top:130px}.bundle-foot{font-size:13px;margin-top:45px;border-top:1px solid #42555f;padding-top:15px}.bundle-tools button:focus-visible,.bundle-tabs a:focus-visible{outline:2px solid #ffad76} @media(max-width:700px){body{padding-top:128px}.bundle-top{align-items:flex-start}.bundle-title{max-width:48%;font-size:12px}.bundle-tools{gap:4px}button{font-size:12px;padding:6px}}@media print{body{background:white;color:#172126;padding:0;font-size:12px}.bundle-header{display:none}main{padding:0;max-width:none}.chapter,.chapter[hidden]{display:block!important;break-before:page}.chapter:first-child{break-before:auto}h1,h2,h3,b,strong,p,li,th,td,a{color:#172126}.card,.box,details{background:#f1f4f4}.scroll{overflow:visible}table{font-size:10px}th,td{min-width:0;padding:6px}img{break-inside:avoid}a{overflow-wrap:anywhere}section{padding:18px 0}h2,h3{break-after:avoid}nav{display:none}}'''
nav=''.join('<a href="#'+key+'">'+label+'</a>' for key,label,_ in PAGES)
js='''const chapters=[...document.querySelectorAll('.chapter')],tabs=[...document.querySelectorAll('.bundle-tabs a')];let all=false;const expand=document.getElementById('show-all');function route(){const id=decodeURIComponent(location.hash.slice(1)||'home'),target=document.getElementById(id),chapter=target?.closest('.chapter')||document.getElementById('home');for(const p of chapters)p.hidden=!all&&p!==chapter;for(const a of tabs){if(a.hash==='#'+chapter.id)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')}document.title=chapter.dataset.label+' | RAG 연구 보고';if(target){for(let p=target.parentElement;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true;requestAnimationFrame(()=>target.scrollIntoView({block:'start'}))}else scrollTo(0,0)}addEventListener('hashchange',route);expand.onclick=()=>{all=!all;expand.textContent=all?'주제별 보기':'전체 펼쳐보기';route()};document.getElementById('print').onclick=()=>window.print();let opened=[];addEventListener('beforeprint',()=>{opened=[...document.querySelectorAll('details')].filter(d=>!d.open);opened.forEach(d=>d.open=true)});addEventListener('afterprint',()=>opened.forEach(d=>d.open=false));route();'''
page='<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RAG 연구 보고</title><style>'+''.join(dict.fromkeys(styles))+extra+'</style></head><body><header class="bundle-header"><div class="bundle-top"><span class="bundle-title">졸업 프로젝트 · RAG 기술 비교</span><div class="bundle-tools"><button id="show-all">전체 펼쳐보기</button><button id="print">인쇄 / PDF 저장</button></div></div><nav class="bundle-tabs" aria-label="보고서 목차">'+nav+'</nav></header><main>'+''.join(articles)+'<footer class="bundle-foot">기법별 상세 보고서·그래프 내장 · 논문 및 공식 저장소는 인터넷 연결 필요 · 실행 코드와 대용량 원자료는 별도 보관</footer></main><script>'+js+'</script></body></html>'
dest=OUT/'졸업프로젝트_진행보고.html';dest.write_text(page)
# Static portability checks.
class Check(HTMLParser):
 def __init__(self):super().__init__();self.ids=[];self.links=[];self.images=[]
 def handle_starttag(self,t,a):
  d=dict(a)
  if 'id' in d:self.ids.append(d['id'])
  if 'href' in d:self.links.append(d['href'])
  if t=='img':self.images.append(d['src'])
c=Check();c.feed(page);assert len(c.ids)==len(set(c.ids));assert all(x.startswith('data:image/') for x in c.images)
assert all(x[1:] in c.ids for x in c.links if x.startswith('#'))
assert all(x.startswith(('#','https://','http://','mailto:')) for x in c.links)
assert '/Users/' not in page and 'file://' not in page
assert '10월23일 발표 내용' not in page and 'id="meeting"' not in page and '#meeting' not in page
assert not any(x in page for x in ['2026-10-26','2026.10.26','2026. 10. 26','10월26일','10월 26일'])
manifest={'file':dest.name,'size_bytes':dest.stat().st_size,'chapters':len(PAGES),'embedded_images':len(c.images),'local_file_dependencies':0,'static_validation':'passed','original_pages':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for _,_,p in PAGES},'embedded_assets':assets,'separate_archive_references':references}
(OUT/'bundle_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));print(json.dumps({k:manifest[k] for k in ['file','size_bytes','chapters','embedded_images','local_file_dependencies','static_validation']},ensure_ascii=False))
