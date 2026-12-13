from hc import *
import sys
sys.path.insert(0,str(FIRST))
from report import table,stats
from html import escape as esc
import numpy as np
DEST=R/'output/2026-11-18/RECOMP_LongLLMLingua결합'
NAMES={'A':'RECOMP 단독','L':'LongLLMLingua 단독','H':'핵심 후보 보존 + 보조 압축'}
def name(m):return NAMES.get(m,m.replace('top','고정 Top-'))
def pair(rows,left,right):
 a={r['query_id']:r for r in rows if r['method']==left};b={r['query_id']:r for r in rows if r['method']==right};ids=sorted(a);assert set(ids)==set(b)
 dif=np.array([a[i]['em']-b[i]['em'] for i in ids]);rng=np.random.default_rng(20261118);draws=np.zeros(10000)
 for typ in sorted({a[i]['question_type'] for i in ids}):
  ii=np.array([j for j,i in enumerate(ids) if a[i]['question_type']==typ]);draws+=dif[rng.choice(ii,(10000,len(ii)),replace=True)].sum(axis=1)
 return dict(diff_pp=float(dif.mean()*100),ci95_pp=(np.percentile(draws/len(ids),[2.5,97.5])*100).tolist(),wins=[ids[j] for j,d in enumerate(dif) if d>0],losses=[ids[j] for j,d in enumerate(dif) if d<0])
def main():
 DEST.mkdir(parents=True,exist_ok=True);state=read(O/'pipeline_status.json') if (O/'pipeline_status.json').exists() else dict(state='queued')
 html='''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RECOMP·LongLLMLingua 결합 실험</title><style>body{background:#172227;color:#eff5f5;font:16px/1.7 system-ui}main{max-width:1100px;margin:auto;padding:36px 20px}h1,h2{line-height:1.4}h2{margin-top:40px}th{color:#60d9c2;text-align:left}td,th{padding:12px;border-bottom:1px solid #40545b}table{width:100%;border-collapse:collapse}.scroll{overflow:auto}.box{background:#22353d;padding:20px}p{overflow-wrap:anywhere}a{color:#60d9c2}</style><main><h1>핵심 후보 문장 보존과 보조 자료 압축</h1>'''
 html+=f'<p class="box">실행 상태: {esc(state["state"])} · {esc(state.get("stage","waiting_for_first"))}</p>'
 html+='<h2>1. 가설</h2><p>RECOMP가 높게 평가한 문장을 원문 그대로 보존하고 나머지 자료를 LongLLMLingua로 압축하면, 같은 입력량에서 중요한 정보 손실을 줄이면서 보조 정보를 담을 수 있는지 검토한다. 보호 대상은 질문 관련성으로 추정한 후보이며 정답 근거를 미리 알고 선택한 것이 아니다.</p><p>기존 개발용 30질문(비교·추론·시간 각10개)을 사용한 탐색 실험이다. 핵심 후보 예산은 질문별 RECOMP 실제 입력량의20% 범위로 고정했다. 정보별 질문 분해 수정은 결합하지 않고, 기존 RECOMP 점수를 사용한다.</p><p>단독 압축과 결합 모두 질문별 RECOMP 실제 Llama 입력 토큰 수를 넘지 않는다. GPT-2 목표 토큰으로 변환한 뒤 초과하면 보조 압축 결과의 뒷부분만 토큰 경계에서 제외한다. 보호 문장은 자르지 않는다. 이 예산 조정은 원 논문 설정과 구분한다.</p>'
 summary={}
 if (O/'logical.json').exists():
  rows=read(O/'logical.json');s=stats(rows);summary['methods']=s;summary['paired']={f'H_vs_{m}':pair(rows,'H',m) for m in ['A','L']}
  html+='<h2>2. 답변·근거·입력량</h2>'+table(['방법','정답 수','EM / F1 (%)','평균 입력 토큰','모든 근거 / 평균 근거 보존 (%)'],[[esc(name(m)),f'{int(v["correct"])}/{v["n"]}',f'{v["em"]*100:.2f} / {v["f1"]*100:.2f}',f'{v["tokens"]:.2f}',f'{v["all_gold"]*100:.2f} / {v["fact_recall"]*100:.2f}'] for m,v in s.items()])
  html+='<h2>3. 시간</h2>'+table(['방법','전처리 평균 / p95 (초)','선택·압축 평균 / p95 (초)','전처리+생성 평균 / p95 (초)'],[[esc(name(m)),f'{v["preprocess_mean"]:.3f} / {v["preprocess_p95"]:.3f}',f'{v["selector_mean"]:.3f} / {v["selector_p95"]:.3f}',f'{v["sum_mean"]:.3f} / {v["sum_p95"]:.3f}'] for m,v in s.items()])
  for k,p in summary['paired'].items():html+=f'<p>{esc(k)}: EM {p["diff_pp"]:+.2f}%p, 유형별 대응 bootstrap95% 구간 [{p["ci95_pp"][0]:+.2f}, {p["ci95_pp"][1]:+.2f}]%p. 개선 {len(p["wins"])}개, 악화 {len(p["losses"])}개.</p>'
  types=sorted({r['question_type'] for r in rows})
  html+='<h2>4. 유형별 EM</h2>'+table(['방법']+types,[[esc(name(m))]+[f'{sum(r["em"] for r in rows if r["method"]==m and r["question_type"]==t):.0f}/{sum(r["method"]==m and r["question_type"]==t for r in rows)}' for t in types] for m in s])
  top=s['top40'];html+='<h2>5. 절감과 손실</h2>'+table(['방법','Top-40 대비 토큰 절감','전체 근거 보존 차이 (%p)','A 예산 미사용 토큰'],[[esc(name(m)),f'{100*(1-v["tokens"]/top["tokens"]):.2f}%',f'{100*(v["all_gold"]-top["all_gold"]):+.2f}',f'{v["underfill"]:.2f}'] for m,v in s.items()])
  comp=lines(O/'compressed.jsonl');html+=table(['방법','예산 초과로 보조 출력 일부 제외','평균 보호 문장 수'],[[name(m),sum(x['cap_trimmed_tokens']>0 for x in comp if x['method']==m),f'{np.mean([x["protected_sentence_count"] for x in comp if x["method"]==m]):.2f}'] for m in ['L','H']])
  # Existing full trend is preserved as a visible table, without implying answer EM was measured for all k.
  trend=read(O/'fixed_trend.json');html+='<details><summary>고정 Top-1~40 전체 입력량·근거 보존</summary>'+table(['k','평균 입력 토큰','모든 근거 보존 (%)'],[[k,f'{np.mean([x["expected_prompt_tokens"] for x in trend if x["method"]==f"top{k}"]):.2f}',f'{100*np.mean([x["all_evidence"] for x in trend if x["method"]==f"top{k}"]):.2f}'] for k in range(1,41)])+'</details>'
  by={(r['query_id'],r['method']):r for r in rows};html+='<h2>6. 개선·악화 사례</h2>'
  for compare,p in summary['paired'].items():
   ref=compare.split('_vs_')[1]
   for qid in p['wins'][:2]+p['losses'][:2]:
    a=by[qid,ref];b=by[qid,'H'];html+=f'<details><summary>Q{qid}: {esc(name(ref))} {esc(a["prediction"])} → 결합 {esc(b["prediction"])}</summary><p>{esc(a["question"])}</p><p>정답: {esc(a["gold_answer"])}. 문장 보존·보조 후보·배치가 함께 바뀐 결과이므로 보호 효과만 분리된 것은 아니다.</p></details>'
 else:html+='<h2>결과</h2><p>실행 완료 전이며 성능 개선을 판단하지 않는다.</p>'
 html+='<h2>해석 범위</h2><p>공식 LongLLMLingua 알고리즘에 GPT-2 CPU 모델을 사용하는 적용 실험이다. 원 논문의 압축 모델 재현이 아니다. 보호 비율20%는 사전 고정한 후보이며 최적값이 아니다. 전체 결과와 유형별 결과를 함께 보고, 이전에 사용한 개발30이므로 독립 검증으로 해석하지 않는다.</p><p>정답 근거는 생성·압축 입력에 사용하지 않는다. 근거 보존은 원문 문자 위치와 삭제 토큰 추적으로 계산하며, 답변 정확도와 구분한다. 추적용 재실행은 원본 출력과 일치하는지 확인하는 진단 비용으로 별도 기록하고 온라인 압축 시간에는 원본 실행 시간을 사용한다. 최초 검색·문장 벡터화는 재사용했으며 전처리+생성 합계는 전체 RAG 실측 지연이 아니다.</p><p>입력량이 비슷한 고정 기준선과 비교하며 절감 효과만으로 우위를 주장하지 않는다. 신뢰구간은 주제 의존성이나 생성 반복 변동을 포함하지 않는다. <a href="https://github.com/microsoft/LLMLingua">공식 LongLLMLingua 코드</a> · <a href="https://github.com/carriex/recomp">공식 RECOMP 코드</a></p></main></html>'
 (DEST/'index.html').write_text(html);save(O/'summary.json',summary);print(DEST/'index.html')
if __name__=='__main__':main()
