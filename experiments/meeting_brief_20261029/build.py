"""Build professor-facing self-contained HTML and separate private preparation notes."""
from pathlib import Path
import json,base64,html
from enrich_examples import examples_html,pipeline_html,failure_html
R=Path(__file__).resolve().parents[2];D=R/'output/2026-10-29';O=D/'발표요약';O.mkdir(exist_ok=True)
S=json.loads((R/'experiments/answer_eval_20261029/results/summary.json').read_text());M=S['methods'];T=S['timing_common'];C=json.loads((R/'experiments/recomp_duplicate_audit_20261029/cases.json').read_text())
L={'car_raw':'CAR 기본 구현','taak_wide':'TAA-k 검사 범위 확장','recomp_dedup5746':'RECOMP 동일 기사 중복 제거','long_reduced50':'LongLLMLingua 수정 · GPT-2'}
def label(m):return L.get(m,m.replace('top','고정 Top-'))
def esc(s):return html.escape(str(s),quote=True)
def image(name,alt):
 p=D/'공통24질문답변평가'/f'{name}.png';return f'<img alt="{alt}" src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}">'
def section(n,title,body):return f'<section id="s{n}"><div class="eyebrow">{n:02d} / 연구 진행 보고</div><h2>{title}</h2>{body}</section>'
def table(headers,rows):return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+x+'</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table></div>'
def quality(methods):
 return table(['방법','입력 토큰','정답 / 24','답변 F1','모든 근거 / 24','평균 근거 보존'],[[label(m),f'{M[m]["input_tokens"]["mean"]:,.2f}',f'{M[m]["exact_answers"]:.0f}',f'{M[m]["f1"]["mean"]*100:.2f}',str(M[m]['all_gold_questions']),f'{M[m]["fact_recall"]["mean"]:.2%}'] for m in methods])
main=['top5','top10','top20','top40']+list(L)
b='''<header id="top"><p class="eyebrow">2026.10.30 미팅 · 2026.10.29 실험 기준</p><h1>RAG 선택·압축의<br>답변 품질과 전처리 비용</h1><p class="lead">RECOMP 실제 중복 사례와 공통 24질문 답변 평가</p><p>입력을 줄이는 효과, 필요한 정보를 남기는 효과,<br>답변 품질과 처리 비용을 구분해 평가했습니다.</p></header><nav aria-label="발표 목차"><a href="#s1">진행 범위</a><a href="#s3">중복 사례</a><a href="#s5">답변 평가</a><a href="#s8">시간</a><a href="#s10">다음 실험</a><a href="#appendix">전체 비교표</a></nav>'''
b+=section(1,'요청 사항과 이번 진행 범위',table(['요청·계획','이번에 확인한 내용','현재 상태'],[['중복 정보의 구체적인 예시','같은 문장 반복·마침표 차이·여러 기사의 안내문','실제 사례 3개 대조 완료'],['소규모 LLM 답변 평가','같은 24질문·검색 후보·생성 모델에서 12설정 비교','288개 설정별 결과 · 실제 생성 262회'],['LLM 입력 준비 비용','선택·압축·입력 구성과 LLM 호출을 분리 측정','시간의 주 비교는 공통 22질문'],['RECOMP 문장 선택 개선','기존 중복 제거 결과와 남아 있는 문제 확인','새 규칙의 효과 검증은 후속 과제']])+ '<p class="take">이번 단계: 기존 기법의 실제 답변·비용 평가와 수정 대상 확인</p>')
b+=section(2,'RAG에서 평가한 위치', '<p class="flow">질문 → 검색 → <strong>선택·압축 → 입력 구성 → LLM 답변</strong></p>'+table(['방법','역할','이번 평가 설정'],[['CAR','군집 경계에서 남길 검색 조각 수 결정','논문 기반 독립 구현 · 순위 원값'],['TAA-k','검색 점수 분포로 절단점 선택','공식 선택 함수 · 검사 범위 1~35로 확장'],['RECOMP','질문과 관련 있는 문장 선택','공식 HotpotQA 모델 · 동일 기사 동일 문장 제거'],['LongLLMLingua','문서 선택과 토큰 단위 삭제로 압축','공식 알고리즘 · GPT-2 대체 모델 · 50% 목표']])+ '<p>검색 결과는 질문마다 Top-40으로 고정했습니다. Adaptive-RAG의 무검색·단일검색·반복검색 경로는 이번 고정 후보 비교에 포함하지 않았습니다.</p><p class="small">논문 전체 재현과 구분한 공통 환경 적용 실험입니다. 대표 설정은 답변 생성 전에 정했으며, 모든 원래 설정과 수정안을 다시 평가한 것은 아닙니다.</p>')
b+=pipeline_html(table)
b+=section(3,'같은 문장을 두 번 골라 다른 근거가 빠진 사례','<p class="question">질문 #2508: 두 Sporting News 기사 모두 정보·부상·선수단 변경에 따라 베팅 배당을 조정한다고 설명하는가?</p><p>각 기사의 내용을 하나씩 확인해야 하는 질문입니다. 아래 문장은 실제 영어 문장의 한국어 의역입니다.</p>'+table(['문장 점수 순위','기사','내용'],[['1위','기사 A','부상이나 선수단 변경 등 정당한 이유로 배당이 바뀌면 스포츠북들이 이를 따른다.'],['2위','기사 A','<span class="orange">1위와 완전히 같은 문장</span>'],['3위','기사 B','스포츠북들도 정보를 모으고 이에 맞춰 NBA 신인왕 배당을 조정한다.']])+ '<div class="split"><div><h3>중복 허용 · 2문장</h3><p class="big">A + A</p><p>지정 근거 <strong>1 / 2</strong></p></div><div><h3>기존 중복 제거 · 2문장</h3><p class="big">A + B</p><p>지정 근거 <strong>2 / 2</strong></p></div></div><p>동일 문장이 검색 조각 724·725에 각각 들어 있었습니다. 번호는 저장 자료의 식별 번호이며 검색 순위가 아닙니다.</p><p class="small">저장된 2문장 선택 결과를 대조한 사례입니다. 같은 문장 수이지만 토큰 수까지 같지는 않습니다. 이 사례의 LLM 답변 개선을 측정한 것은 아닙니다.</p>')
b+=section(4,'기존 중복 제거가 놓친 두 유형','<h3>사례 #1266 · 마침표만 다른 문장</h3><blockquote>슈퍼 마리오 오디세이는 스위치에서 추천할 만한 선택이다<span class="orange">.</span><br>슈퍼 마리오 오디세이는 스위치에서 추천할 만한 선택이다</blockquote><p>같은 기사의 두 문장이 4위·10위에 있었습니다. 문자열이 완전히 같아야 제거하는 규칙이라, 16문장 설정에서 둘 다 남았습니다. <strong>두 방식 모두 근거 2/2를 보존</strong>해 이 사례에서 근거 손실을 확인한 것은 아닙니다.</p><h3>사례 #454 · 다른 기사에 반복된 뉴스레터 안내</h3><blockquote>Verge Deals에 가입하면 제품 할인 정보를 매일 이메일로 받을 수 있습니다.</blockquote><p>다른 두 기사에서 같은 안내문이 1위·2위로 선택됐습니다. 기사 ID가 달라 기존 규칙에서 제거되지 않았고, 2문장 설정의 지정 근거는 <strong>0/2</strong>였습니다. 처음 Top-40에도 근거가 1/2만 있어 선택 규칙만으로 모든 근거를 복구할 수는 없습니다.</p><p class="take">반복 문구는 확인됐지만, 중복 제거의 효과는 선택량과 질문에 따라 다릅니다.</p><p class="small">세 사례는 원인 설명을 위해 선택한 사례이며 전체 효과의 대표 표본은 아닙니다. 여러 기사의 동일한 사실 자체가 필요한 질문도 있으므로 기사 간 같은 문장을 일괄 제거할 근거는 없습니다.</p>')
b+=section(5,'공통 24질문의 답변 평가 조건',table(['항목','조건'],[['데이터','MultiHop-RAG 2,189질문 중 미리 정한 24질문 · 비교·추론·시간 질문 각 8개'],['입력','각 질문의 기존 검색 Top-40과 순위 고정'],['생성 모델','Llama 3.2 Instruct 3B · Q4_K_M · 로컬 Ollama'],['생성 조건','동일 지시문 · 문맥 16,384토큰 · 출력 최대 64토큰 · temperature 0'],['비교','고정 Top-5·10·20·40 + 평균 개수·실제 토큰을 맞춘 Top-18·19·22·23 + 대표 기법 4개'],['지표','답변 EM/F1 · 실제 입력·출력 토큰 · 지정 근거 보존 · 전처리·생성 시간']])+ '<p>같은 질문의 입력이 글자 단위로 같을 때만 한 번 생성해 공유했습니다. <strong>24 × 12 = 288개 비교 결과, 서로 다른 입력의 생성은 262회</strong>입니다.</p><p class="small">선택·압축 결과를 이미 검토한 탐색 표본이며 새로운 미관측 시험셋은 아닙니다. 출력 한도에 도달한 9회도 실제 출력 그대로 채점했습니다. 입력 토큰 불일치는 없었습니다. 실제 Llama 토큰과 이전 o200k 토큰 추정치는 서로 다른 단위입니다.</p>')
b+=examples_html(table)
b+=section(6,'입력량·근거·실제 답변의 변화',quality(main)+'<p>답변 EM은 정규화 후 완전히 같은 답의 비율, F1은 정답과 생성 답변의 단어 겹침 점수입니다. 근거 보존은 출처가 맞는 지정 근거 문구의 잔존 여부이며 답변 정확도와 다릅니다.</p><p class="take">Top-40은 근거를 더 많이 남겼지만 정답 수가 가장 많지는 않았습니다.</p><p>24질문의 단일 생성 모델 결과입니다. 이 집계만으로 불필요한 문서가 오답의 원인이라고 확정하거나, 특정 기법의 일반적인 우위를 주장할 수는 없습니다.</p>')
b+=failure_html(table)
b+=section(7,'비슷한 입력량에서 답변이 어떻게 달라졌나?',image('paired_changes','가까운 고정 입력량 대비 정답을 얻거나 잃은 질문 수')+table(['비교','질문별 변화','해석'],[['CAR vs Top-20','획득 0 · 손실 0','23/24질문의 입력이 같고 정답 질문 집합도 동일'],['TAA-k 확장 vs Top-22','획득 2 · 손실 1','정답 합계 +1 · 더 작은 Top-10도 7개 정답'],['RECOMP vs Top-20','획득 2 · 손실 1','정답 합계 +1 · 원인 분석할 사례 확보'],['LongLLMLingua vs Top-18','획득 2 · 손실 3','정답 합계 −1 · 추가 압축 비용 발생']])+ '<p class="take">RECOMP의 결과는 고정 방식과의 비교이며, 중복 제거 자체의 답변 개선을 입증한 결과는 아닙니다.</p><p class="small">가장 가까운 입력 토큰의 고정 방식을 기준으로 한 비교입니다. 네 비교 모두 EM 차이의 대응 bootstrap 95% 범위가 0을 포함합니다. 개수 내림·올림 및 토큰 양쪽 비교는 부록에 보존했습니다.</p>')
time_rows=[]
for m in main:
 t=T[m];pre=t['preprocess_seconds'];time_rows.append([label(m),f'{pre["mean"]:.6f}',f'{pre["p95"]:.6f}',f'{t["client_generation_seconds"]["mean"]:.2f}',f'{t["measured_sum_seconds"]["mean"]:.2f}'])
b+=section(8,'전처리까지 포함한 시간 비교',image('time_components','동일한 22질문의 전처리와 모델 로딩, 입력 처리, 답변 생성 시간')+table(['방법','전처리 평균(초)','전처리 p95(초)','LLM 호출 평균(초)','두 구간 합(초)'],time_rows)+ '<p class="take">LongLLMLingua는 CPU 압축에 평균 45.6초가 걸려 입력 절감에 비해 시간상 이점이 작았습니다.</p><p>시간 기록이 불일치한 #1343·#1461은 모든 방법에서 함께 제외했습니다. <strong>답변·토큰 평가는 24질문, 시간 비교는 공통 22질문</strong>입니다.</p><p class="small">전처리와 생성은 다른 시점에 측정한 구간의 합입니다. 최초 검색·오프라인 분할·벡터화·RECOMP 초기 모델 로딩을 포함한 실제 전체 RAG 시간은 아닙니다. RECOMP는 저장된 문장 벡터를 재사용했습니다. 생성은 매 호출 모델 재로딩 조건이며, 작업 중인 Mac에서의 1회 측정이므로 작은 시간 차이는 확정적으로 해석하지 않습니다.</p>')
b+=section(9,'이번에 확인한 결과와 남은 문제',table(['확인한 결과','아직 판단하지 않은 부분'],[['실제 중복 3유형과 기존 제거 규칙의 빈틈','새 제거 규칙이 전체 근거·답변을 개선하는지'],['24질문에서 RECOMP 9개, Top-20 8개 정답','다른 표본·생성 모델에서도 차이가 유지되는지'],['CAR는 Top-20과 정답 집합이 같음','다른 질문 분포에서 적응형 선택의 이점이 있는지'],['LongLLMLingua CPU 압축의 전처리 부담','원 논문 모델·다른 실행 장치에서도 같은 비용인지']])+ '<p>RECOMP는 다음 원인 분석의 출발점입니다. 선택이 같은 기사에 몰렸다는 이유만으로 점수를 낮추기보다, 반복 문구와 필요한 같은 기사 내부 근거를 먼저 구분할 필요가 있습니다.</p>')
b+=section(10,'다음 실험: 답변 차이의 원인 확인 후 한 가지 변경','<ol><li><strong>RECOMP가 Top-20과 다르게 답한 3질문 분석</strong><p>추가 정답 #328·#1516, 잃은 정답 #582에서 선택 문장·지정 근거·실제 답변을 대조합니다. 중복 문제와 관련이 없으면 중복 제거의 효과로 설명하지 않습니다.</p></li><li><strong>원인이 확인된 한 가지 규칙만 시험</strong><p>마침표 차이 처리, 반복 안내문 처리, 기사별 선택 집중 완화 중 관찰된 원인에 맞는 변경 하나를 선택합니다. 개발 질문에서 규칙을 정하고 별도 평가 질문에 고정 적용합니다.</p></li></ol><p>기존 방식과 동일 토큰 예산에서 비교하고, 근거를 얻은 질문뿐 아니라 잃은 질문·전처리 증가도 함께 측정합니다. 선택 단계에서 효과를 확인한 뒤 대응 질문의 답변 평가로 이어갑니다.</p><p class="take">목표: 제한된 입력 안에 필요한 정보를 더 담되, 답변 품질과 추가 처리 비용을 함께 검증</p>')
b+='<section id="appendix"><div class="eyebrow">부록 · 전체 비교</div><h2>12설정 전체 결과와 비교 범위</h2>'+quality(list(M))
rr=[]
for m in L:
 for base,p in S['paired_comparisons'][m].items():
  if base=='top40':continue
  rr.append([label(m)+' / '+label(base),f'{p["input_tokens"]["mean_difference"]:+.2f}',f'{p["em"]["mean_difference"]*100:+.2f}',f'{p["em"]["ci95"][0]*100:+.2f} ~ {p["em"]["ci95"][1]*100:+.2f}',f'{len(p["em_wins"])} / {len(p["em_losses"])}'])
b+=table(['기법 / 비교','입력 토큰 차이','EM 차이(%p)','차이의 95% 범위','획득 / 손실'],rr)
b+='<h3>Top-40 대비 입력 절감과 근거 손실</h3>'+table(['기법','입력 절감','모든 근거 보존 질문 차이','평균 근거 보존 차이'],[[label(m),f'{1-M[m]["input_tokens"]["mean"]/M["top40"]["input_tokens"]["mean"]:.2%}',str(M[m]['all_gold_questions']-M['top40']['all_gold_questions']),f'{(M[m]["fact_recall"]["mean"]-M["top40"]["fact_recall"]["mean"])*100:+.2f}%p'] for m in L])
b+=image('tokens_answers','입력 토큰과 답변 정답률')+image('tokens_evidence','고정 Top1부터40까지의 근거 보존 경향')
b+='<p class="small">고정 Top-1~40의 근거·토큰 경향은 전부 계산했으나, 답변은 표의 8개 고정 k만 생성했습니다. 문장 수와 조각 수를 같은 단위로 비교하지 않았습니다. CAR 평균 19.958조각은 Top-19·20, TAA-k 평균 22조각은 Top-22와 토큰 상한 Top-23으로 비교했습니다. RECOMP는 Top-19·20, LongLLMLingua는 Top-18·19가 실제 토큰 비교 범위입니다.</p><h3>선택·압축 계산 시간</h3>'
b+=table(['방법','순수 선택·압축 평균(초)','p95(초)'],[[label(m),f'{T[m]["selector_seconds"]["mean"]:.6f}',f'{T[m]["selector_seconds"]["p95"]:.6f}'] for m in M])
b+='<p class="small">공통 22질문. RECOMP의 문장 점수 계산과 질문 인코딩은 전처리 전체에 포함되고 위 순수 선택 시간에서는 분리됩니다. 과거 고유 문장 53,972개의 벡터화는 415.036초로 기록됐으며 이번 온라인 측정에 합산하지 않았습니다.</p></section>'
b+='<section id="sources"><h2>원문과 측정 근거</h2><p>중복 사례는 저장된 검색 조각·RECOMP 문장 순위·기존 선택 결과를 대조했습니다. 아래는 실제 문장 원문과 기사 출처입니다.</p>'
for c in C:
 b+=f'<details><summary>질문 #{c["query_id"]} · 실제 문장과 출처</summary><p>{esc(c["question"])}</p>'
 for a in c['sentences']:
  b+=f'<p><a href="{esc(a["url"])}">{esc(a["title"])}</a> · 문장 점수 {a["sentence_rank"]}위</p><blockquote>{esc(a["text"])}</blockquote>'
 b+='</details>'
for name,obj in [('집계와 대응 비교',S),('중복 사례 원본',C)]:
 data=base64.b64encode(json.dumps(obj,ensure_ascii=False,indent=2).encode()).decode();b+=f'<p><a download="{name}.json" href="data:application/json;base64,{data}">{name} JSON</a></p>'
b+='<p class="small">출력 한도 9회 포함 · 입력 토큰 일치 262/262 · 저장 선택·압축 결과 일치. 대응 bootstrap 10,000회는 질문 유형별 표본 수를 유지했습니다. 반복 생성·주제 의존성·다중 비교의 불확실성은 남아 있습니다. 시간 불일치는 단계별 합과 클라이언트 타이머의 차이가 1초 또는 5% 중 큰 값을 초과한 6회이며, 두 질문을 모든 방법의 시간 비교에서 제외했습니다.</p><div class="local-links"><a href="../공통기준/index.html">공통 기준</a> · <a href="../공통24질문답변평가/index.html">질문별 답변·전체 실험</a> · <a href="../RECOMP/index.html">중복 사례 상세</a> · <a href="../index.html">전체 목록</a></div></section>'
css='''*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#172126;color:#f5f7f4;font-family:Pretendard,"Apple SD Gothic Neo",Arial,sans-serif;line-height:1.75}main{max-width:1180px;margin:auto;padding:48px 36px 100px}header{padding:8vh 0 6vh}h1{font-size:48px;line-height:1.3}h2{font-size:32px;line-height:1.4;margin:14px 0 26px}h3{font-size:23px;color:#65dbc4;margin:26px 0 12px}p,li{font-size:19px;color:#ced9dc}strong{color:#fff}a{color:#65dbc4}nav{display:flex;gap:20px;flex-wrap:wrap;padding:20px 0;font-size:17px;border-top:1px solid #40535c}section{padding:48px 0;border-top:1px solid #40535c;margin-top:20px;scroll-margin-top:20px}.eyebrow{font-size:15px;color:#65dbc4;letter-spacing:.04em}.lead{font-size:26px}.take{border-left:4px solid #65dbc4;padding:12px 20px;font-size:22px;color:#fff}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;font-size:17px;line-height:1.6}th,td{padding:13px 11px;border-bottom:1px solid #40535c;text-align:left;vertical-align:top;font-variant-numeric:tabular-nums}th{color:#65dbc4;white-space:nowrap}td{word-break:keep-all}td:first-child{min-width:145px}.small{font-size:15px;color:#aabec5}.split{display:grid;grid-template-columns:1fr 1fr;gap:40px}.big{font-size:40px;margin:8px 0;color:#65dbc4}.orange{color:#ffad77}blockquote{border-left:3px solid #ffad77;margin:20px 0;padding:8px 20px;font-size:21px;color:#e4edef;overflow-wrap:anywhere}img{display:block;width:100%;height:auto;margin:26px 0}summary{cursor:pointer;font-size:19px;color:#65dbc4}details{padding:15px 0}.question{font-size:21px;color:#fff}.flow{font-size:25px;border-bottom:1px solid #40535c;padding-bottom:24px}li p{margin-top:6px}code{overflow-wrap:anywhere}@media(max-width:650px){main{padding:24px 18px}h1{font-size:34px}h2{font-size:27px}.split{grid-template-columns:1fr;gap:0}table{min-width:700px}p,li{font-size:18px}}@media print{nav,.local-links{display:none}body{background:#fff;color:#172126}p,li,strong,blockquote{color:#172126}section{break-before:page}h1{font-size:38px}img{max-height:600px;object-fit:contain}.scroll{overflow:visible}table{font-size:12px}main{padding:0}.small{font-size:12px}}'''
def doc(body):return '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RAG 답변 평가와 RECOMP 중복 사례 · 연구 진행 보고</title><style>'+css+'</style></head><body><main>'+body+'</main></body></html>'
(O/'index.html').write_text(doc(b));portable=b[:b.index('<div class="local-links">')]+ '</section>'
(O/'연구진행보고_단일파일.html').write_text(doc(portable))
notes='''발표 준비용 개인 메모 — 교수님 전달 자료와 분리

발표 범위: 이번 교수님 피드백 대응과 소규모 답변 평가. 새 규칙의 개선 입증 단계는 아님.
권장 길이: 본문 8~10분. 부록은 질문을 받았을 때 사용.

추가 설명: 질문은 유형별로 한 번만 추출한 같은 24개를 모든 방법에 적용했다. 방법마다 다시 추출한 것이 아니다. 본문 질문 예시는 유형마다 하나만 설명하고 나머지는 필요할 때 펼쳐본다. 개발용 질문은 설정 점검에 사용할 수 있으므로 평가와 분리했다. 새 모델을 학습한 것은 아니다.

01. 요청과 진행 범위 (40초)
지난번에는 토큰과 근거 보존을 비교했고, 이번에는 실제 중복 예시와 LLM 답변, 전처리 비용을 확인했다.
세 사례 확인·답변 평가·전처리 측정은 완료. 새 개선 규칙의 검증은 다음 단계임을 먼저 구분한다.

02. 기법의 위치 (40초)
검색 후보는 동일하다. CAR와 TAA-k는 남길 조각 수, RECOMP는 남길 문장, LongLLMLingua는 토큰 삭제까지 결정한다.
Adaptive-RAG는 검색 경로를 바꾸므로 이번 고정 Top-40 평가에서 제외했다.

03~04. 중복 사례 (2분)
가장 중요한 사례는 A+A가 A+B로 바뀌면서 두 기사의 근거가 남은 #2508이다.
기사 두 개가 같은 주장을 하는지 묻는 질문이므로 각 기사의 근거가 필요하다.
같은 문장이 두 조각에 들어 있던 것이지 기사 두 개가 같은 것으로 처리된 것이 아니다.
마침표 사례는 기존 규칙의 빈틈이지만 두 조건 모두 근거가 남았다. 손해를 입증한 사례라고 말하지 않는다.
뉴스레터 사례는 기사 수를 늘리는 것만으로 정보가 늘지 않을 수 있음을 보여준다.
세 사례는 기존 기록의 점검이다. 이번 24질문 답변 평가와 다른 질문이며, 새 변경 실험도 아니다.

05. 실험 조건 (50초)
MultiHop-RAG 2,189질문 중 기존에 정한 24질문이다. 비교·추론·시간 각 8개다.
문서와 순위, 지시문, 생성 모델을 고정했다. 12설정으로 288개 결과가 나온다.
같은 질문에서 입력까지 동일한 경우는 답변을 공유하여 실제 생성은 262회다.
3B 소형 모델·기존에 검토한 표본이므로 일반적 우위의 결론은 내리지 않는다.

06~07. 답변 결과 (2분)
RECOMP 9개, Top-20과 CAR 8개, TAA-k와 LongLLMLingua 7개다.
합계 순위만 읽지 말고 비슷한 입력량 비교를 설명한다.
RECOMP는 Top-20보다 2개를 새로 맞히고 1개를 놓쳤다. 순증 1개이며 아직 안정적인 우위는 아니다.
중복 제거 전후의 답변 실험이 아니므로, 중복 제거 덕분에 9개를 맞혔다고 말하면 안 된다.
CAR는 Top-20과 23개 입력이 같고 정답 집합도 같다.
Top-40이 더 많은 근거를 남겨도 답변은 더 좋지 않았다. 잡음이 원인이라는 가설과 확인된 결과를 구분한다.

08. 시간 (1분 30초)
LongLLMLingua는 압축에 평균 45.6초가 걸려, 전처리와 호출의 합이 약 75.2초였다. Top-40은 약 78.3초다.
RECOMP는 약 0.066초의 온라인 전처리지만 저장 문장 벡터를 사용한 값이다. 최초 벡터화까지 포함한 값이 아니다.
6회에서 서버 단계별 시간과 타이머가 불일치했다. 해당 2질문을 모든 방법에서 제외해 같은 22질문으로 시간을 비교했다.
답변·토큰은 24질문, 시간은 22질문이다. 별도 시점 측정 합계이며 최초 검색을 포함한 전체 서비스 지연이 아니다.
작은 시간 차이는 반복 실험 전에는 확정적으로 주장하지 않는다.

09~10. 결론과 다음 단계 (1분)
RECOMP에서 후속 분석할 사례를 확보했다. 추가 정답 #328·#1516, 잃은 정답 #582를 비교한다.
어떤 정보가 들어오고 빠졌는지 확인하고, 중복 문제인지 다른 선택 문제인지 구분한다.
그 뒤 확인한 원인 하나를 겨냥한 규칙을 개발 질문에서 정해 별도 평가 질문에 적용한다.
모든 규칙을 한 번에 결합하지 않는다. 같은 입력 예산에서 근거·답변·전처리 비용을 비교한다.

예상 질문과 답변 요점
Q. RECOMP가 가장 좋다는 결론인가?
A. 이번 24질문에서는 9개로 많았지만 Top-20과 차이는 1개다. 해당 대응 비교의 95% 범위가 0을 포함해 안정적인 우위로 결론내리지 않았다.
Q. 중복 제거로 답변이 개선됐나?
A. 기존 두 문장 실험에서 근거가 늘어난 실제 사례는 확인했다. 이번 답변 평가는 제거 전후 비교가 아니어서 그 인과 효과는 아직 측정하지 않았다.
Q. 왜 24개인가?
A. CPU 압축 등 기존 기법의 공통 실행과 품질 비교를 위해 미리 정했던 소규모 묶음이다. 유형별 8개로 균형을 맞췄으나 전체 데이터의 자연 분포는 아니다. 후속 별도 표본 검증이 필요하다.
Q. 24개를 골라서 결과를 좋게 만든 건가?
A. 이번 생성 전에 질문과 설정을 고정했다. 다만 이전 선택·압축 분석에서 이미 검토한 표본이므로 완전히 새로운 시험셋이라고 부르지는 않는다.
Q. 전처리 비용을 다 포함했나?
A. 온라인 입력 준비를 측정했다. 최초 검색, 오프라인 문장 분할·벡터화, RECOMP 초기 모델 로딩은 이번 합계에서 제외했고 미측정을 0으로 간주하지 않았다.
Q. LongLLMLingua 논문도 이렇게 느린가?
A. 이번은 CPU·GPT-2 대체 모델 조건이다. 원 논문의 모델·장치 결과로 일반화할 수 없다.
Q. 같은 기사 점수를 낮추는 계획은 어떻게 됐나?
A. 같은 기사에 중요한 여러 근거가 있을 수 있다. 먼저 실패 사례의 원인이 실제 선택 집중인지, 반복 안내문인지 확인한 뒤 그 원인에 맞는 한 가지 변경을 고른다.

확인 문제
1. 왜 기사 A의 동일 문장 2개보다 A와 B 각 1개가 필요한가?
2. 마침표 사례에서 실제 근거 손실까지 확인됐는가?
3. RECOMP의 정답 9개가 중복 제거 효과를 증명하지 않는 이유는 무엇인가?
4. 답변은 24질문, 시간은 22질문인 이유는 무엇인가?
5. 입력 토큰이 줄어도 처리 시간이 줄지 않을 수 있는 이유는 무엇인가?
6. 다음 실험에서 고정할 것과 바꿀 것 한 가지는 무엇인가?

답안 요점: 1 두 기사의 주장 모두 확인 필요. 2 아니며 두 조건 모두 2/2 근거 보존. 3 제거 전후 답변 비교가 아님. 4 시간 불일치 두 질문을 모든 방법에서 함께 제외. 5 입력 준비 비용이 추가됨. 6 질문·후보·모델·예산을 고정하고 관찰 원인에 맞는 선택 규칙 하나만 변경.
'''
(O/'발표준비_개인메모.txt').write_text(notes)
(O/'예상질문과_다음스텝_개인용.txt').write_text((Path(__file__).parent/'qa_next_steps.txt').read_text())
print(json.dumps({'pages':['index.html','연구진행보고_단일파일.html'],'notes':'발표준비_개인메모.txt','main_sections':10,'quality_questions':S['questions'],'timing_questions':T['top40']['n']},ensure_ascii=False))
