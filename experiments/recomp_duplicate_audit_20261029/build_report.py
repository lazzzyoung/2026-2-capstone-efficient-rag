"""Build an evidence-backed case audit from frozen records, without model calls."""
from pathlib import Path
import json, hashlib, html, re
R=Path(__file__).resolve().parents[2]; HERE=Path(__file__).parent
OUT=R/'output/2026-10-29/RECOMP'; OUT.mkdir(parents=True,exist_ok=True)
inputs=['experiments/recomp/cache/sentences.jsonl','experiments/recomp/cache/chunks.json','experiments/car/multihop_data/corpus.json','experiments/recomp/results/rankings.jsonl','experiments/recomp/results/details.jsonl','experiments/recomp_study/results/details.jsonl','experiments/recomp_study/variant.py']
def lines(p): return [json.loads(l) for l in (R/p).open()]
s=lines(inputs[0]); chunks=json.loads((R/inputs[1]).read_text()); corpus=json.loads((R/inputs[2]).read_text())
rank={r['query_id']:r for r in lines(inputs[3])}; qs={r['query_id']:r for r in lines(inputs[4])}; old={r['query_id']:r for r in lines(inputs[5])}
esc=lambda v:html.escape(str(v),quote=True)
def unique(ids):
 seen=set(); out=[]
 for sid in ids:
  key=(s[sid]['doc_id'],s[sid]['text'])
  if key not in seen: seen.add(key);out.append(sid)
 return out
cases=[]; checks=[]
for qid,ids,n in [(2508,[7595,7597,7905],2),(1266,[31691,31688],16),(454,[25881,56951],2)]:
 q=qs[qid]; r=rank[qid]['sids']; ded=unique(r)
 for method,actual in [(f'recomp_s{n}',r[:n]),(f'dedup_s{n}',ded[:n])]:
  assert actual==old[qid]['methods'][method]['sids'],(qid,method)
 assert old[qid]['methods'][f'recomp_s{n}']['sids']==q['methods'][f'recomp_s{n}']['sids']
 records=[]
 for sid in ids:
  a=s[sid]; article=corpus[a['doc_id']]
  assert a['sid']==sid and article['title']==a['title']
  assert chunks[str(a['chunk_id'])]['doc_id']==a['doc_id']
  # Cached sentence boundary offsets can include whitespace normalization.
  compact=lambda t:re.sub(r'\s+',' ',t).strip()
  assert compact(a['text']) in compact(chunks[str(a['chunk_id'])]['body'])
  records.append({**a,'sentence_rank':r.index(sid)+1,'url':article['url'],'source':article['source']})
 cases.append({'query_id':qid,'question':q['question'],'answer':q['answer'],'top40_kept':q['top40_kept'],'gold_evidence':q['evidence'],'sentences':records,'selection_count':n,'baseline':old[qid]['methods'][f'recomp_s{n}'],'existing_exact_dedup':old[qid]['methods'][f'dedup_s{n}']})
 checks.append({'query_id':qid,'saved_selection_parity':True,'sentence_chunk_membership':True,'article_title_match':True})
assert s[7595]['text']==s[7597]['text'] and s[7595]['doc_id']==s[7597]['doc_id']
assert s[31691]['text'].rstrip('.')==s[31688]['text'].rstrip('.') and s[31691]['text']!=s[31688]['text']
assert s[25881]['text']==s[56951]['text'] and s[25881]['doc_id']!=s[56951]['doc_id']
assert cases[0]['baseline']['kept']==[False,True] and cases[0]['existing_exact_dedup']['kept']==[True,True]
assert cases[1]['baseline']['kept']==cases[1]['existing_exact_dedup']['kept']==[True,True]
assert cases[2]['baseline']['kept']==cases[2]['existing_exact_dedup']['kept']==[False,False]
summary=json.loads((HERE/'scan_summary.json').read_text())
manifest={'scope':'Frozen RECOMP sentence-ranking audit. No new inference, answer generation, or modification evaluation.','inputs':[{'path':p,'sha256':hashlib.sha256((R/p).read_bytes()).hexdigest()} for p in inputs],'case_checks':checks,'scan_summary':summary,'limitations':['Three deliberately chosen explanatory cases are not representative estimates of benefit.','Cross-article exact text is not always harmful; corroborating evidence can be necessary.','Lexical candidate search does not establish semantic duplication.']}
for name,obj in [('cases.json',cases),('validation.json',manifest)]:
 text=json.dumps(obj,ensure_ascii=False,indent=2);(HERE/name).write_text(text);(OUT/name).write_text(text)
css='''*{box-sizing:border-box}body{margin:0;background:#172126;color:#f5f7f4;font-family:Arial,"Apple SD Gothic Neo",sans-serif;line-height:1.8}main{max-width:1120px;margin:auto;padding:52px 28px 80px}h1{font-size:38px;line-height:1.3}h2{font-size:27px;margin:0 0 22px}h3{color:#65dbc4;margin-top:0}p{color:#c5d0d4}a{color:#65dbc4}section{padding:36px 0;border-top:1px solid #40535c;margin-top:30px}.kicker,.tag{color:#65dbc4;font-weight:700}.lead{font-size:21px}.box{background:#22343d;border-radius:14px;padding:24px;margin:18px 0}.grid{display:grid;grid-template-columns:1fr 1fr;gap:20px}.grid>.box{margin:0}blockquote{margin:15px 0;border-left:4px solid #65dbc4;padding:10px 16px;color:#f5f7f4;overflow-wrap:anywhere}.orange{color:#ffad77}.small{font-size:14px;color:#acbdc4}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:16px 12px;border-bottom:1px solid #40535c;vertical-align:top}th{color:#65dbc4}summary{cursor:pointer;font-weight:bold}details{margin:18px 0}nav{display:flex;gap:22px;flex-wrap:wrap}.metric{font-size:32px;font-weight:bold;color:#65dbc4}.arrow{font-size:24px;font-weight:bold;color:#65dbc4}.en{font-family:Arial,sans-serif;font-size:16px}code{overflow-wrap:anywhere}.scroll{overflow-x:auto}@media(max-width:700px){.grid{grid-template-columns:1fr}h1{font-size:29px}main{padding:28px 18px}td,th{padding:12px 8px}}@media print{body{background:white;color:#15242b}p,.small{color:#34444b}.box{background:#eff5f5}blockquote{color:#15242b}section{break-inside:avoid}a{color:#167967}}'''
def original(c):
 return f'<details><summary>질문 원문과 지정 근거</summary><p class="en">{esc(c["question"])}</p>'+''.join(f'<div class="box"><a href="{esc(e["url"])}">{esc(e["title"])}</a><blockquote class="en">{esc(e["fact"])}</blockquote></div>' for e in c['gold_evidence'])+'</details>'
def sentence(c,i,label,ko):
 a=c['sentences'][i]
 return f'<div class="box"><h3>{label}</h3><p>{ko}</p><blockquote class="en">{esc(a["text"])}</blockquote><p class="small"><a href="{esc(a["url"])}">{esc(a["title"])}</a><br>문장 점수 순위 {a["sentence_rank"]}위 · {esc(a["source"])}</p></div>'
c1,c2,c3=cases
body='''<nav><a href="../index.html">분석 목록</a><a href="../../2026-10-07/RECOMP/index.html">RECOMP 전체 실험</a><a href="../../2026-10-23/공통기준/index.html">공통 기준</a></nav><p class="kicker">RECOMP · 기존 선택 기록 점검 · 2026.10.29</p><h1>중복 문장은 어떤 자리를 차지했나?</h1><p class="lead">실제 질문 세 개에서 중복의 형태와 근거 보존 결과를 확인했습니다.</p><div class="box"><b>확인 범위</b><p>MultiHop-RAG의 고정 검색 Top-40과 저장된 RECOMP 문장 점수·선택 결과를 사용했습니다. 기존 방식은 공식 공개 모델로 문장 점수를 계산한 로컬 구현이며, 비교 대상은 같은 기사에서 글자가 완전히 같은 문장만 제거한 기존 수정 방식입니다. 이번 점검에서는 모델을 다시 실행하거나 새로운 제거 규칙을 시험하지 않았습니다.</p><p class="small">‘출처’는 기사 단위를 뜻합니다. 같은 언론사의 서로 다른 기사도 별도 출처입니다. 아래 순위는 검색 문서 순위가 아니라 RECOMP가 매긴 문장 점수 순위입니다.</p></div>'''
body+='''<section><h2>1. 같은 문장을 두 번 골라, 다른 기사의 근거가 빠진 사례</h2><p class="tag">질문 #2508 · 2문장 선택 · 기존 수정 효과 확인</p><p>Sporting News의 두 기사는 수집한 정보나 부상·선수단 변경 등에 따라 스포츠 베팅 기준을 조정한다고 공통으로 설명하는가?</p><p>상위 1·2위는 같은 기사에 있는 동일 문장이었습니다. 기사를 검색용 조각으로 나누는 과정에서 이 문장이 두 조각에 들어갔고, 각각 선택 후보가 됐습니다.</p><div class="grid">'''+sentence(c1,0,'A · 1위, 기사 ①','부상이나 선수단 변경 등 정당한 이유가 있으면 스포츠북들이 배당·기준 변화를 따른다는 내용입니다.')+sentence(c1,1,'같은 A · 2위, 기사 ①','글자가 완전히 같은 문장입니다. 두 번째 선택 자리에서도 기사 ①의 정보가 반복됩니다.')+'</div>'+sentence(c1,2,'B · 3위, 기사 ②','스포츠북들이 정보를 모으고 그에 맞춰 NBA 신인왕 베팅 기준을 조정한다는 내용입니다.')+'''<div class="grid"><div class="box"><h3>기존 선택</h3><div class="arrow">A + A</div><p>기사 ①의 근거만 남음</p><div class="metric">지정 근거 1 / 2</div></div><div class="box"><h3>기존 중복 제거 적용</h3><div class="arrow">A + B</div><p>다음 순위 문장이 들어와 기사 ②의 근거도 남음</p><div class="metric">지정 근거 2 / 2</div></div></div><p>이 변화는 저장된 2문장 실험에서 확인됐습니다. 16문장 설정에서는 두 방식 모두 근거를 전부 보존했습니다. 두 문장을 골랐다는 조건은 같지만 문장 길이는 다를 수 있으므로 동일 토큰 비용의 개선으로 해석하지 않습니다. LLM의 답변 정답 여부는 측정하지 않았습니다.</p>'''+original(c1)+'</section>'
body+='''<section><h2>2. 마침표 하나 때문에 중복으로 처리되지 않은 사례</h2><p class="tag">질문 #1266 · 16문장 선택 · 남아 있는 중복 확인</p><p>Polygon의 닌텐도 스위치 게임 추천 기사가 The Verge의 GameStop 기프트카드 선물 추천 기사보다 먼저 게시됐는가?</p><p>같은 기사의 다음 두 문장은 마지막 마침표 유무만 다릅니다. 모두 ‘스위치 게임으로 슈퍼 마리오 오디세이가 돋보인다’는 같은 정보를 담습니다.</p><div class="grid">'''+sentence(c2,0,'4위 · 마침표 있음','문장 끝: the Switch.')+sentence(c2,1,'10위 · 마침표 없음','문장 끝: the Switch')+'''</div><div class="box"><h3>기존 제거 규칙의 빈틈</h3><p>기존 규칙은 <b>기사 ID와 문장 전체 글자가 모두 같은 경우</b>만 제거합니다. 따라서 끝의 마침표가 다른 이 두 문장은 기존 방식과 중복 제거 방식의 16문장 안에 모두 남았습니다.</p><p><b>지정 근거는 두 방식 모두 2 / 2 보존.</b> 이 사례에서 근거 손실이 발생한 것은 아닙니다. 마침표 차이를 없애면 선택 자리를 확보할 가능성은 있지만, 실제 근거 보존이 개선되는지는 별도 실험이 필요합니다.</p></div>'''+original(c2)+'</section>'
body+='''<section><h2>3. 서로 다른 기사의 뉴스레터 안내가 1·2위인 사례</h2><p class="tag">질문 #454 · 2문장 선택 · 여러 기사에 걸친 반복 안내문</p><p>The Verge의 Prime Big Deal Days 기사는 Polygon이 다루는 플랫폼들(PS5·PS4·Xbox·Switch·PC)에 해당하는 게임 할인이 없다고 설명하는가?</p><p>두 기사는 다르지만, 상위 두 문장 모두 질문에 답하는 할인 정보가 아닌 뉴스레터 구독 안내였습니다.</p><div class="grid">'''+sentence(c3,0,'1위 · 기사 ①','검토한 제품의 할인 정보를 매일 이메일로 받으려면 Verge Deals를 구독하라는 안내입니다.')+sentence(c3,1,'2위 · 기사 ②','다른 기사에도 동일한 뉴스레터 안내문이 포함됐습니다.')+'''</div><div class="box"><h3>기사 수가 늘어도 정보가 늘지 않는 경우</h3><p>두 문장은 같은 언론사인 The Verge의 <b>서로 다른 기사</b>에서 나왔습니다. 기존 규칙은 기사 ID가 다르면 제거하지 않으므로 두 문장이 그대로 남았습니다. 2문장 설정에서 두 방식 모두 지정 근거를 0 / 2 보존했습니다.</p><p>Top-40 자체에도 지정 근거는 1 / 2만 있었습니다. 안내문을 제외해도 처음 검색에 없던 근거까지 복구할 수는 없습니다. 16문장 설정에서는 두 방식 모두 검색에 있던 근거 1개를 보존했습니다.</p></div><p>이 사례는 다른 기사를 더 고르는 것만으로는 충분하지 않음을 보여줍니다. 반복 안내문과 질문에 필요한 공통 사실을 구분해야 합니다. 여러 기사의 일치 여부를 묻는 질문에서는 동일한 사실이 각 기사에 있다는 정보 자체가 근거이므로, 기사 간 동일 문장을 일괄 삭제하는 방식은 아직 정당화되지 않습니다.</p>'''+original(c3)+'</section>'
body+='''<section><h2>전체 기록에서 확인한 범위</h2><p>2,189질문에서 문장 점수 순으로 108문장을 골랐을 때의 점검입니다. 위 세 사례의 2·16문장 설정과는 구분합니다.</p><div class="grid"><div class="box"><h3>같은 기사의 동일 문장이 반복된 질문</h3><div class="metric">1,705 / 2,189</div><p>중복 허용 108문장 기준. 첫 문장을 제외한 반복 복사본은 전체 3,874개였습니다.</p></div><div class="box"><h3>다른 기사에 동일 문장이 남은 질문</h3><div class="metric">1,123 / 2,189</div><p>같은 기사 내 동일 문장을 제거한 뒤 108문장을 선택한 기준입니다. 동일 사실의 확인과 안내문 반복을 모두 포함하므로, 전부 불필요한 중복이라는 뜻은 아닙니다.</p></div></div><p class="small">세 사례는 원인을 설명하기 위해 선택했습니다. 대표 표본이나 전체 개선율의 추정치가 아닙니다. 같은 기사에서 표현만 다르게 쓴 문장들이 정보를 반복하는 현상의 규모와, 그것이 다른 기사 근거 누락을 유발하는지는 아직 확인되지 않았습니다.</p></section>'''
body+='''<section><h2>후속 실험에서 구분할 문제</h2><div class="scroll"><table><tr><th>관찰</th><th>검토할 변경</th><th>확인할 결과</th></tr><tr><td>같은 기사·같은 글자가 선택 자리를 차지함</td><td>기존 동일 문장 제거 유지</td><td>엄격한 선택량 제한에서 다른 근거가 들어오는지</td></tr><tr><td>마침표 유무만 달라도 중복이 남음</td><td>문장 끝 구두점 처리 규칙</td><td>잘못 합쳐지는 문장과 근거 손실 여부</td></tr><tr><td>여러 기사의 반복 안내문이 상위에 선택됨</td><td>확인된 안내문을 구별하는 전처리</td><td>같은 입력량에서 근거 보존과 처리 시간 변화</td></tr></table></div><p>새 규칙의 효과는 아직 측정하지 않았습니다. 규칙은 개발용 질문에서 정한 뒤 별도 평가 질문에 고정 적용하며, 문장 정리·점수 계산·선택·입력 구성 시간을 구분해 측정할 수 있습니다. 기사별 선택 비중 조절은 반복 문구 문제와 분리해서 검토할 대상입니다.</p></section>'''
body+='''<section><h2>기록과 출처</h2><p><a href="cases.json">사례 원문·기사 링크·선택 문장 ID·기존 결과</a> · <a href="validation.json">입력 파일 해시와 대조 결과</a></p><details><summary>문장·조각 번호의 의미</summary><p>문장 ID와 조각 ID는 저장 자료에서 위치를 찾는 식별 번호입니다. 질문의 검색 순위나 선택 개수가 아닙니다. 사례 1의 같은 문장은 조각 724·725에, 사례 2의 문장은 조각 3368·3367에 각각 들어 있습니다. 원문과 기사 주소는 사례 자료에 보존했습니다.</p></details><p class="small">재실행: experiments/recomp_duplicate_audit_20261029/scan.py → build_report.py. 모델 재호출 없음. 지정 근거 보존은 기존 실험의 문장·출처 기반 판정이며 답변 정확도가 아닙니다.</p></section>'''
(OUT/'index.html').write_text('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RECOMP 중복 선택 실제 사례</title><style>'+css+'</style><main>'+body+'</main></html>')
over='''<p class="kicker">2026.10.29 · 실험 기록 분석</p><h1>RECOMP 중복 선택 점검</h1><p class="lead">저장된 문장 선택 결과에서 실제 중복의 형태와 근거 보존 영향을 확인했습니다.</p><div class="box"><h2><a href="RECOMP/index.html">RECOMP 중복 선택 실제 사례</a></h2><p>같은 문장의 반복 선택, 마침표 차이로 남은 중복, 여러 기사에 반복된 뉴스레터 안내문.</p></div><nav><a href="../2026-10-23/공통기준/index.html">공통 기준</a><a href="../2026-10-07/RECOMP/index.html">RECOMP 기존 전체 결과</a></nav>'''
if (OUT.parent/'LLM예비평가/index.html').exists():
 over=over.replace('RECOMP 중복 선택 점검</h1>', '실험 기록과 후속 평가</h1>')
 over += '<section><h2><a href="LLM예비평가/index.html">LLM 예비평가와 전처리 비용</a></h2><p>개발용 2질문·14회 답변 생성. 실제 입력·출력 토큰과 전처리·모델 로딩·입력 처리·답변 생성 시간.</p></section>'
if (OUT.parent/'공통24질문답변평가/index.html').exists():
 over += '<section><h2><a href="공통24질문답변평가/index.html">공통 24질문 답변 평가</a></h2><p>고정 Top-k와 CAR·TAA-k·RECOMP·LongLLMLingua의 답변 품질·토큰·처리 비용 비교.</p></section>'
if (OUT.parent/'발표요약/index.html').exists():
 over=over.replace('<nav>', '<section><h2><a href="발표요약/index.html">연구 진행 보고 · 발표 요약</a></h2><p>RECOMP 중복 사례, 실제 답변 품질·전처리 비용, 다음 실험 계획.</p><p><a href="발표요약/연구진행보고_단일파일.html">전달용 단일 HTML</a></p></section><nav>',1)
if (OUT.parent/'공통기준/index.html').exists():
 over=over.replace('../2026-10-23/공통기준/index.html','공통기준/index.html')
(OUT.parent/'index.html').write_text('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RECOMP 중복 선택 점검</title><style>'+css+'</style><main>'+over+'</main></html>')
print(json.dumps({'cases':len(cases),'checks':checks,'report':str(OUT/'index.html')},ensure_ascii=False))
