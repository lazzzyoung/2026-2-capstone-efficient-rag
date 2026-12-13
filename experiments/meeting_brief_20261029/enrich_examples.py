"""Verified question examples and experiment-scope explanations for the meeting report."""
from pathlib import Path
import json,html
R=Path(__file__).resolve().parents[2];E=R/'experiments'
Q={q['query_id']:q for q in [json.loads(l) for l in (E/'car/results/multihop_top40/retrievals.jsonl').open()]}
P=json.loads((E/'longllmlingua_study/protocol.json').read_text())['sampling']
rows=[json.loads(l) for l in (E/'answer_eval_20261029/results/logical_results.jsonl').open()];A={(r['query_id'],r['method']):r for r in rows}
EX=[('comparison_query','비교 질문',[
(271,'Giants의 부상은 공격·수비 전반의 문제인 반면, Reece James 기사는 한 선수의 부상 영향을 다루는가?'),
(735,'Marshall은 신입생 Cole Pennington으로 선발 쿼터백을 바꾸고, Seahawks는 Geno Smith가 뛰지 못하면 Drew Lock을 기용하는가?'),
(1178,'Gemini 출시 기사와 ChatGPT 기사는 AI 챗봇 기술의 서로 다른 발전을 설명하는가?')]),
('inference_query','추론 질문',[
(670,'The Age의 AI 성장 기사와 TechCrunch의 이사회 관련 의혹 기사가 공통으로 가리키는 인물은 누구인가?'),
(1343,'Android 앱 유통·인앱 결제, 반독점 소송, 뉴스 출판사 수익 침해 의혹이라는 단서를 연결하면 어느 기업인가?'),
(190,'조기 베팅 정산 기능과 첫 베팅 패배 시 최대 1,000달러 보너스 조건 등을 두 기사가 설명하는 스포츠 베팅 플랫폼은 무엇인가?')]),
('temporal_query','시간 질문',[
(1516,'10월 13일과 11월 7일의 Uber 기사 사이에 보도의 초점이 안전 문제에서 재무 성과로 바뀌었는가?'),
(952,'12월 7일 Najee Harris 관련 기사보다 앞서, Rivals가 Jonah Coleman의 Utah전 터치다운을 보도했는가?'),
(2537,'10월 1일 기사와 11월 5일 기사에 나타난 연준의 금리 정책 입장은 같았는가?')])]
DEV=[(0,'두 기사의 사기·공모 혐의 형사재판과 개인적 이익을 위한 사기라는 단서가 공통으로 가리키는 암호화폐 업계 인물은 누구인가?'),(922,'The Verge는 Google이 Android 앱 유통·인앱 결제 문제를 해결할 수 있다고 보는 반면, 두 TechCrunch 기사는 Google의 행동이나 제품을 부정적으로 묘사하는가?'),(179,'11월 11일과 18일의 Zee Business 기사에서 인도 크리켓 대표팀의 과거 호주전 관련 보도는 일관되는가?')]
assert len(P['evaluation_ids'])==24 and not set(P['development_ids'])&set(P['evaluation_ids'])
for typ,_,rs in EX:
 for q,_ in rs:assert q in P['evaluation_ids'] and Q[q]['question_type']==typ
for q,_ in DEV:assert q in P['development_ids']
esc=lambda s:html.escape(str(s),quote=True)
def examples_html(table):
 b='<section id="question-examples"><h2>공통 평가 질문과 개발용 질문의 실제 예시</h2><h3>24질문은 한 번 뽑고, 모든 방법에 똑같이 적용</h3><p class="flow">2,189질문 → 개발용 4개 분리 → 유형별 무작위 8개씩<br>→ <strong>24질문 목록 한 번 고정 → 모든 비교 방법에 동일하게 적용</strong></p><p>CAR용·RECOMP용 질문을 따로 뽑지 않았습니다. 예를 들어 질문 #670은 고정 Top-k·CAR·TAA-k·RECOMP·LongLLMLingua가 모두 처리했습니다. 각 방법은 그 질문에 대한 같은 검색 Top-40을 받았습니다.</p><p class="small">고정 난수 seed=20261015. 각 유형의 후보를 섞고 개발용을 분리한 뒤 8개씩 선택했습니다. 압축 결과를 보기 전에 정한 24질문을 이번 답변 평가에서도 그대로 사용했습니다. 24개는 통계적 충분성을 계산해 정한 규모가 아니라 CPU 적용 실험의 탐색 표본입니다.</p>'
 for _,name,rs in EX:
  b+=f'<h3>{name} · 실제 평가 질문 8개 중 3개</h3>'+table(['질문 ID','질문의 요지'],[[str(q),ko] for q,ko in rs])
 b+='<h3>개발용 질문 · 4개 중 3개</h3>'+table(['질문 ID','유형','질문의 요지'],[[str(q),{'comparison_query':'비교','inference_query':'추론','temporal_query':'시간'}[Q[q]['question_type']],ko] for q,ko in DEV])
 b+='<p>개발용 전체는 #0·#922·#1222·#179입니다. 실행 오류나 설정을 점검하며 참고할 질문과 평가할 질문을 분리하기 위해, 개발용 네 질문은 24질문에서 제외했습니다. 답을 보고 조건을 조정한 질문으로 다시 성능을 평가하면 결과가 유리해질 수 있기 때문입니다. 여기서 개발용은 생성 모델을 새로 학습시킨다는 뜻이 아닙니다.</p><p class="small">위 문장은 실제 영어 질문의 한국어 요약이며, 질문 속 주장 자체가 사실이라는 의미는 아닙니다. 시간 질문에는 날짜의 선후 관계뿐 아니라 시점별 보도의 일관성·초점 변화를 묻는 질문도 포함됩니다. 평가 표본 역시 앞선 선택·압축 분석에서 이미 검토했으므로 완전히 새로운 시험셋은 아닙니다.</p><details><summary>예시 12개의 영어 원문</summary>'
 for q,ko in [v for _,_,rs in EX for v in rs]+DEV:b+=f'<p><strong>#{q}</strong> · {esc(Q[q]["query"])}</p>'
 return b+'</details></section>'
def pipeline_html(table):
 return '<section id="rag-stages"><h3>일반적인 밀집 검색 RAG와 기법별 위치</h3>'+table(['단계','기본 RAG의 작업','관련 기법','이번 측정'],[['사전 자료 준비','기사를 조각·문장으로 분할하고 벡터를 계산·저장','검색 인덱스, RECOMP 문장 벡터 준비','기존 저장 자료 사용'],['질문 처리·검색','질문 임베딩 → 문서 벡터와 유사도 비교 → Top-N 추출','Adaptive-RAG는 무검색·1회·반복 검색 경로 선택','기존 Top-40 재사용'],['검색 후 입력 준비','기본 방식은 Top-k 조각을 그대로 질문·지시문과 결합','CAR·TAA-k: 조각 수 선택 / RECOMP: 문장 선택 / LongLLMLingua: 문서 선택·토큰 압축','선택·압축·입력 구성 측정'],['답변 생성','완성된 입력으로 LLM 답변 생성','이번에는 동일한 Llama 3.2 모델','호출 시간·답변·토큰 측정']])+ '<p>질문 임베딩은 검색할 때 질문을 숫자 표현으로 바꾸는 한 번의 작업입니다. 문서 임베딩은 보통 질문이 오기 전에 준비합니다. 고정 Top-k도 검색 점수에 따른 선택이며, 이번 비교에서는 그 뒤의 추가 문장 선택·압축을 하지 않는 기준선입니다.</p><p><strong>RECOMP는 Top-40 전체에 포함된 문장을 선택 후보로 삼습니다.</strong> 이번에는 미리 분할·벡터화한 문장을 불러와, 현재 질문의 벡터와 비교해 모든 후보 문장의 관련성 점수를 계산했습니다. 생성 LLM이 40개를 먼저 읽는 것은 아니며, 별도의 추출 모델과 점수 계산이 담당합니다.</p><p class="small">같은 데이터라도 검색기용 질문 표현과 RECOMP 문장 점수용 질문 표현은 각 모델에서 별도로 계산할 수 있습니다. Adaptive-RAG의 경로 선택은 이번 고정 후보 평가에서 제외했습니다. DPS는 선택 단계의 검토 대상이지만 필요한 공개 코드·모델을 확보하지 못해 재현 보류 상태입니다.</p></section>'
def failure_html(table):
 qs={582:'두 시점의 Jim Harbaugh 관련 보도가 일관되는가? (Yes/No 질문)',670:'두 기사에서 AI 성장과 이사회 관련 의혹의 단서가 가리키는 인물은 누구인가?'}
 rr=[]
 for q in [582,670]:
  a,c=A[q,'top20'],A[q,'top40'];rr.append([str(q)+' · '+qs[q],esc(a['gold_answer']),esc(a['prediction']),esc(c['prediction']),f'{a["fact_recall"]:.0%} → {c["fact_recall"]:.0%}'])
 return '<section id="answer-failures"><h3>Top-20 정답 → Top-40 오답으로 바뀐 두 질문</h3>'+table(['실제 질문','저장 정답','Top-20 답변','Top-40 답변','지정 근거 보존'],rr)+ '<p>#582는 Top-40에서 지정 근거가 모두 남았지만, 일관성 여부를 묻는 질문에 사람 이름을 답했습니다. #670은 다른 인물을 답했습니다. 두 호출 모두 출력 한도에 도달하지 않았습니다.</p><p class="take">근거를 더 주는 것과 모델이 그 근거를 사용해 질문에 맞게 답하는 것은 다릅니다.</p><p>질문·지시문·생성 설정은 같고 검색 21~40위 조각이 더해졌을 때 답이 바뀌었습니다. 입력 길이·문서 순서·내용의 방해 중 어느 요인이 주원인인지는 분리하지 않았습니다. Top-20의 정답도 모든 지정 근거를 활용한 결과라고 보장할 수는 없습니다.</p></section>'
