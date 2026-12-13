"""Portable LongLLMLingua report with images and research artifacts embedded."""
from pathlib import Path
import re,base64,mimetypes,html,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/2026-10-15'
def data_uri(p):
 typ=mimetypes.guess_type(str(p))[0] or 'application/octet-stream'
 return 'data:'+typ+';base64,'+base64.b64encode(p.read_bytes()).decode()
def transform(raw,folder,prefix=''):
 # Remove local navigation to the dated folder. All research content remains.
 raw=re.sub(r'<a class="small" href="\.\./index\.html">.*?</a>','',raw,count=1)
 if prefix:
  raw=re.sub(r'id="([^"]+)"',lambda m:'id="'+prefix+m[1]+'"',raw)
  raw=re.sub(r'href="#([^"]+)"',lambda m:'href="#'+prefix+m[1]+'"',raw)
 def image(m):
  value=m[1]
  if value.startswith(('http','data:')):return m[0]
  p=folder/value;assert p.is_file(),p
  return 'src="'+data_uri(p)+'"'
 raw=re.sub(r'src="([^"]+)"',image,raw)
 def link(m):
  value,body=m[1],m[2]
  if value.startswith(('http','data:','#','mailto:')):return m[0]
  if value=='../공통기준/index.html':return '<a href="#common-reference">'+body+'</a>'
  p=(folder/value).resolve()
  if p.is_file() and p.suffix!='.html':return '<a download="'+html.escape(p.name)+'" href="'+data_uri(p)+'">'+body+'</a>'
  return body+' <span class="small">(별도 자료)</span>'
 return re.sub(r'<a href="([^"]+)">(.*?)</a>',link,raw,flags=re.S)
def main():
 primary=OUT/'LongLLMLingua/index.html';raw=primary.read_text();raw=transform(raw,primary.parent)
 attachments=[]
 for name,prefix,title in [('공통기준','common-','공통 평가 기준')]:
  p=OUT/name/'index.html';body=re.search(r'<main>(.*?)</main>',p.read_text(),re.S)[1]
  body=transform(body,p.parent,prefix)
  attachments.append(f'<details id="common-reference"><summary>{title}</summary>{body}</details>')
 raw=raw.replace('</main>',''.join(attachments)+'</main>')
 target=OUT/'전달용';target.mkdir(exist_ok=True)
 dest=target/'2026-10-15_LongLLMLingua_CPU_실험보고서.html';dest.write_text(raw)
 print(json.dumps({'file':str(dest),'bytes':dest.stat().st_size,'embedded_images':raw.count('src="data:image/'),'external_local_dependencies':False},ensure_ascii=False))
if __name__=='__main__':main()
