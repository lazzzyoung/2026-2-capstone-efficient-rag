"""Self-contained viewer of authentic saved inputs/outputs; never generates answers."""
import base64,hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/2026-12-13/최종발표'
BUILD=Path(__file__).parent/'build'
files={
 'A':ROOT/'experiments/citation_ablation_20261128/results/block2_calls.jsonl',
 'C':ROOT/'experiments/generation_transfer_20261204/results/test_calls.jsonl'
}
requested={
 'A':{290:['top10','task_json10']},
 'C':{228:['recomp:direct','recomp:short'],1311:['top10:direct','top10:evidence']}
}
records={}
for cohort,path in files.items():
 for line in path.open():
  r=json.loads(line)
  if r['query_id'] in requested[cohort] and r['method'] in requested[cohort][r['query_id']]:
   records[(cohort,r['query_id'],r['method'])]=r
def body(r):
 p=r['prompt'];start=p.index('Document 1:');end=p.rindex('\n\nQuestion:')
 return re.sub(r'\[D\d+S\d+\] ','',p[start:end])
def pack(r):
 return {k:r.get(k) for k in ['method','prompt','prediction','gold_answer','em','input_tokens','output_tokens','total_seconds','prep_seconds','client_seconds','valid_ids','citation','selection_detail','started_at','spec_sha256','prompt_sha256']}|{'raw_output':r['server']['response']}
cases=[]
definitions=[
 ('A',290,'질문에서 요구한 인물 확인','Fortune, The Verge, TechCrunch 보도에서 고객 자금을 인수 거래에 사용했다는 혐의를 받고 여러 사기 및 공모 혐의로 기소된 FTX 관련 인물은 누구인가?',
  ['기존 Top-10','조건 확인 JSON'], '같은 검색 본문과 순서를 유지했습니다. 요구한 대상과 관계를 확인하는 지시와 출력 형식을 바꿨습니다.',
  '실제 출력이 Gary Wang에서 Sam Bankman-Fried로 달라졌습니다. 인물 관계 확인 지시의 영향은 가능한 해석이며 내부 추론을 직접 관찰한 것은 아닙니다.'),
 ('C',228,'RECOMP 자료의 부정 조건 확인','두 Sporting News 기사는 스포츠북이 새 정보, 부상 또는 선수 이동에도 배당을 절대로 조정하지 않는다는 데 동의하는가?',
  ['기존 RECOMP 답변','조건 확인 JSON'], '선택한 145문장과 순서를 유지했습니다. 수정 설정에는 실제 전달 문장의 번호도 포함됩니다.',
  '부상이나 선수 이동에 따라 배당이 바뀐다는 문장이 입력에 있습니다. 기존 출력은 Unknown, 수정 출력은 No였습니다.'),
 ('C',1311,'정답과 근거 정확성의 차이','Fortune은 소송이 Rogers의 주가에 부정적 영향을 줬다고 보도하고, The Guardian은 Ed Ternan이 Snapchat 소송을 역효과라고 본다고 전하는가?',
  ['기존 Top-10','답변과 근거 번호'], '두 설정 모두 같은 Top-10 본문을 사용했습니다. 근거 설정은 문장 번호와 구조화된 근거 출력을 추가했습니다.',
  '근거 설정의 최종 답변 Yes는 정답이지만 D11S1과 D11S2는 실제 Top-10 입력에 존재하지 않습니다. 정답률과 근거 정확성을 구분해야 합니다.')
]
for cohort,qid,title,ko,labels,change,interpretation in definitions:
 rr=[records[(cohort,qid,m)] for m in requested[cohort][qid]]
 assert body(rr[0])==body(rr[1]),(qid,'body mismatch')
 detail=[]
 if qid==228:
  for k in ['D1S1','D2S1']:
   detail.append({'id':k,'text':rr[1]['valid_ids'][k],'present':True})
 elif qid==1311:
  for k in ['D6S2','D6S4','D11S1','D11S2']:
   detail.append({'id':k,'text':rr[1]['valid_ids'].get(k,'この番号は入力に存在しません。').replace('この番号は入力に存在しません。','이 번호는 입력에 존재하지 않습니다.'),'present':k in rr[1]['valid_ids']})
 cases.append(dict(cohort=cohort,id=qid,title=title,question_ko=ko,question=rr[0]['question'],gold=rr[0]['gold_answer'],labels=labels,change=change,interpretation=interpretation,records=[pack(r) for r in rr],body=body(rr[0]),body_sha256=hashlib.sha256(body(rr[0]).encode()).hexdigest(),detail=detail,source=str(files[cohort].relative_to(ROOT))))
(BUILD/'demo_cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
font=Path('/Users/kangtaeyeong/.codex/skills/ai-lecture-motion/assets/starter/vendor/PretendardVariable.woff2')
fontdata=base64.b64encode(font.read_bytes()).decode()
payload=json.dumps(cases,ensure_ascii=False).replace('</','<\\/')
html='''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RAG 실제 실행 기록 비교</title>
<style>
@font-face{font-family:Pretendard;src:url(data:font/woff2;base64,FONTDATA)}
:root{color-scheme:dark;--bg:#172226;--text:#f2f6f5;--muted:#bac9ce;--mint:#65dac2;--orange:#ffae79;--line:#41565d}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:19px/1.55 Pretendard,sans-serif}main{max-width:1320px;margin:auto;padding:32px 44px 60px}header{border-bottom:1px solid var(--line);padding-bottom:20px}.eyebrow{color:var(--mint);font-size:17px}h1{font-size:34px;margin:8px 0}h2{font-size:29px;margin:18px 0 10px}h3{font-size:20px;margin:0 0 12px;color:var(--mint)}p{margin:10px 0}.muted,small{color:var(--muted)}nav{display:flex;gap:12px;flex-wrap:wrap;margin:25px 0}button{font:inherit;color:var(--text);border:1px solid var(--line);background:transparent;padding:10px 16px;border-radius:3px;cursor:pointer}button:hover,button:focus-visible{border-color:var(--mint);outline:2px solid transparent}button[aria-pressed=true],#reveal{background:var(--mint);color:#10201d;border-color:var(--mint)}.question{font-size:25px;max-width:1150px}.meta{display:flex;gap:24px;flex-wrap:wrap;font-size:16px;color:var(--muted)}.cols{display:grid;grid-template-columns:1fr 1fr;gap:40px;border-block:1px solid var(--line);padding:24px 0;margin:22px 0}.answer{font-size:38px;font-weight:700;overflow-wrap:anywhere}.good{color:var(--mint)}.bad{color:var(--orange)}.metric{font-size:16px;color:var(--muted);margin:12px 0}pre{white-space:pre-wrap;word-break:break-word;max-height:420px;overflow:auto;background:#203238;padding:18px;font:16px/1.6 ui-monospace,monospace}details{margin:15px 0}summary{cursor:pointer;color:var(--mint)}#interpretation{border-left:4px solid var(--mint);padding:8px 20px;font-size:21px}.evidence{border-bottom:1px solid var(--line);padding:15px 0}.evidence strong{display:block}.foot{font-size:14px;overflow-wrap:anywhere;margin-top:32px}.hidden{display:none!important}a{color:var(--mint)}.actions{display:flex;gap:14px;align-items:center;flex-wrap:wrap}.counter{color:var(--muted);font-size:17px}footer{margin-top:30px;color:var(--muted);font-size:14px}@media(max-width:700px){main{padding:20px}h1{font-size:28px}.cols{grid-template-columns:1fr;gap:25px}.question{font-size:21px}.answer{font-size:30px}nav button{font-size:16px}.meta{gap:10px}}
</style><main>
<header><div class="eyebrow">졸업프로젝트 / 실제 실행 기록</div><h1>같은 자료, 다른 답변 방식</h1><p class="muted">저장된 실험 입력과 출력의 비교입니다. 이 화면에서 LLM을 새로 호출하거나 답변을 재생성하지 않습니다.</p></header>
<nav aria-label="실제 사례 선택" id="cases"></nav><div class="meta" id="meta"></div><h2 id="title"></h2><p class="question" id="question"></p><details><summary>평가에 사용한 영어 질문</summary><p id="english"></p></details><p id="change"></p>
<div class="actions"><button id="reveal">저장된 답변 보기</button><button id="next">다음 사례</button><span class="counter" id="counter"></span></div>
<section id="results" class="hidden" aria-live="polite"><div class="cols" id="answers"></div><p id="gold"></p><p id="interpretation"></p><section id="evidence"></section></section>
<details id="context"><summary>동일한 입력 본문 확인</summary><p class="muted">문장 번호를 제외한 본문과 문서 순서를 대조해 일치함을 확인했습니다.</p><pre id="body"></pre><small id="hash"></small></details>
<details><summary>변경한 지시문과 실제 요청 전체</summary><div class="cols" id="prompts"></div></details>
<p class="foot" id="source"></p><footer>정답 여부는 저장된 EM 평가 기준입니다. 개별 시간은 해당 실행의 관측값으로 전체 평균이나 재현 실행 시간을 뜻하지 않습니다. 원자료의 질문과 문장은 영어이며 한국어 질문은 요약입니다.</footer>
</main><script id="data" type="application/json">PAYLOAD</script><script>
const DATA=JSON.parse(document.getElementById('data').textContent);let current=0;const $=x=>document.getElementById(x);const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e};
function render(){const c=DATA[current];$('cases').replaceChildren(...DATA.map((x,i)=>{const b=el('button',`${i+1}. ${x.title}`);b.setAttribute('aria-pressed',String(i===current));b.onclick=()=>{current=i;render()};return b}));$('meta').textContent=`평가 ${c.cohort} / 질문 ${c.id} / 동일 본문 대조 완료`;$('title').textContent=c.title;$('question').textContent=c.question_ko;$('english').textContent=c.question;$('change').textContent=c.change;$('counter').textContent=`${current+1} / ${DATA.length}`;$('results').classList.add('hidden');$('reveal').textContent='저장된 답변 보기';$('reveal').setAttribute('aria-expanded','false');$('body').textContent=c.body;$('hash').textContent='본문 SHA-256: '+c.body_sha256;$('context').open=false;
 $('answers').replaceChildren(...c.records.map((r,i)=>{const a=el('article');a.append(el('h3',c.labels[i]),el('div',r.prediction,'answer '+(r.em===1?'good':'bad')),el('p',r.em===1?'EM 정답':'EM 오답'));a.append(el('p',`입력 ${r.input_tokens.toLocaleString()}토큰 / 출력 ${r.output_tokens}토큰 / 관측 ${r.total_seconds.toFixed(2)}초`,'metric'));const d=el('details');d.append(el('summary','가공 전 모델 출력'),el('pre',r.raw_output));a.append(d);return a}));
 $('gold').textContent='데이터셋 정답: '+c.gold;$('interpretation').textContent=c.interpretation;$('evidence').replaceChildren();if(c.detail.length){$('evidence').append(el('h3','실제 전달 문장과 번호 확인'));for(const d of c.detail){const row=el('div',undefined,'evidence');row.append(el('strong',d.id+' / '+(d.present?'입력에 존재':'입력에 없음'),d.present?'good':'bad'),el('p',d.text));$('evidence').append(row)}}
 $('prompts').replaceChildren(...c.records.map((r,i)=>{const a=el('article');a.append(el('h3',c.labels[i]),el('pre',r.prompt));return a}));$('source').textContent='실험 기록 출처: '+c.source+' / 저장 방법: '+c.records.map(r=>r.method).join(', ');}
$('reveal').onclick=()=>{const hide=!$('results').classList.contains('hidden');$('results').classList.toggle('hidden',hide);$('reveal').textContent=hide?'저장된 답변 보기':'답변 숨기기';$('reveal').setAttribute('aria-expanded',String(!hide))};$('next').onclick=()=>{current=(current+1)%DATA.length;render()};render();
</script></html>'''.replace('FONTDATA',fontdata).replace('PAYLOAD',payload)
license=Path('/Users/kangtaeyeong/.codex/skills/ai-lecture-motion/assets/starter/vendor/Pretendard-LICENSE').read_text()
html+='\n<!-- Embedded Pretendard font license:\n'+license.replace('--','—')+'\n-->'
(OUT/'시연.html').write_text(html)
(OUT/'시연_진행안.txt').write_text('''실행 기록 비교 시연 진행안

시연.html을 브라우저에서 엽니다. 인터넷이나 Ollama 서버 연결이 필요하지 않습니다.
저장된 결과를 실제 실험 실행 화면처럼 소개하지 않습니다. “실험 당시 저장한 입력과 출력을 비교하겠습니다”라고 설명합니다.

1. 질문 대상 확인 (평가 A, 질문290)
한국어 질문을 설명한 뒤 “저장된 답변 보기”를 누릅니다.
기존 Gary Wang, 수정 Sam Bankman-Fried와 EM 결과를 비교합니다.
“동일한 입력 본문 확인”과 “변경한 지시문과 실제 요청 전체”를 펼쳐 입력 내용은 같고 지시 및 출력 형식이 다름을 보여줍니다.
모델이 내부적으로 어떤 추론을 했는지 확인한 것처럼 설명하지 않습니다.

2. RECOMP 자료 활용 (평가 C, 질문228)
“다음 사례”를 누르고 질문의 ‘절대로 조정하지 않는다’는 조건을 짚습니다.
답변을 펼치고 Unknown과 No를 비교합니다. D1S1과 D2S1의 실제 영어 문장을 보여줍니다.
부상과 선수 이동, 수집한 정보에 따라 배당을 조정한다는 자료가 이미 선택된 문장에 있음을 설명합니다.
이 질문의 RECOMP 선택량은 145문장입니다. 다른 사례의 116문장과 혼동하지 않습니다.

3. 근거 번호 오류 (평가 C, 질문1311)
최종 Yes가 정답이어도, Top-10 입력에 없는 D11S1과 D11S2를 인용한 점을 보여줍니다.
정답과 근거 정확성은 별도 평가가 필요하다는 한계로 마무리합니다.

예상 시연 분량: 2~3분. 이는 발표 진행 예상치이며 프로그램 실행 시간 측정값이 아닙니다.
실시간 생성 시연을 하려면 기존 실험 실행기와 Ollama를 연결하는 별도 실행 화면이 필요합니다. 현재 파일은 저장 기록 비교용입니다.
''')
print('Verified 3 cases; each pair has identical document text/order after removing sentence labels.')
