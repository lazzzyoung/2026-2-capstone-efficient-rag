"""Build failure analysis and a self-contained Korean HTML research report."""
import json,csv,html,statistics,sys
from pathlib import Path
from collections import Counter
import numpy as np
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results'/('pilot' if '--pilot' in sys.argv else 'full');CAR=ROOT.parent/'car'
esc=html.escape
rows=list(csv.DictReader((OUT/'per_query.csv').open()))
for r in rows:
 for k in ['query_id','chunks','all_evidence','selection_failure','top40_all_evidence']:r[k]=int(r[k])
 for k in ['prompt_tokens','selection_ms','fact_recall']:r[k]=float(r[k])
summary=json.loads((OUT/'summary.json').read_text());M=summary['methods'];n=summary['n']
# Extend legacy audit to the separately saved Top-20 run.
old20={int(r['query_id']):r for r in csv.DictReader((CAR/'results/multihop_top40/top20_per_query.csv').open())}
for r in rows:
 if r['method']=='top20':
  for key in ['chunks','prompt_tokens','all_evidence','fact_recall']:
   if abs(float(old20[r['query_id']][key])-r[key])>1e-8:
    summary['legacy_audit_differences'].append([r['query_id'],'top20',key,old20[r['query_id']][key],r[key]])
(OUT/'summary.json').write_text(json.dumps(summary,indent=2))
by={(r['query_id'],r['method']):r for r in rows}
qs={r['query_id']:r for r in map(json.loads,(CAR/'results/multihop_top40/retrievals.jsonl').read_text().splitlines())}
ds={r['query_id']:r for r in map(json.loads,(OUT/'details.jsonl').read_text().splitlines())}
rawqueries=json.loads((CAR/'multihop_data/MultiHopRAG.json').read_text())
taa=[r for r in rows if r['method']=='taak_official'];searchok=sum(r['top40_all_evidence'] for r in taa)
counts=Counter();cases=[]
for r in taa:
 q=qs[r['query_id']];cc=by[(r['query_id'],'car_raw')];prefix=[a['chunk_id'] for a in q['top40']]
 ranks=[min([i+1 for i,c in enumerate(prefix) if c in options],default=None) for options in q['gold_fact_chunk_options']]
 category=('retrieval_failure' if not r['top40_all_evidence'] else 'taak_selection_failure' if not r['all_evidence'] else 'all_evidence_kept')
 counts[category]+=1
 counts['taak_wins_car']+=int(r['all_evidence']>cc['all_evidence']);counts['taak_loses_car']+=int(r['all_evidence']<cc['all_evidence'])
 counts['same_cutoff_car']+=int(r['chunks']==cc['chunks'])
 cases.append(dict(query_id=r['query_id'],question=q['query'],answer=q['answer'],question_type=q['question_type'],
  category=category,taak_k=r['chunks'],car_k=cc['chunks'],taak_all=r['all_evidence'],car_all=cc['all_evidence'],
  first_gold_ranks=ranks,required_prefix=max(ranks) if None not in ranks else None,
  evidence=[dict(title=e['title'],fact=e['fact'],first_rank=rank) for e,rank in zip(rawqueries[r['query_id']]['evidence_list'],ranks)],
  knee=ds[r['query_id']]['taak']['knee']))
(OUT/'failure_cases.jsonl').write_text('\n'.join(json.dumps(c,ensure_ascii=False) for c in cases)+'\n')
analysis=dict(counts=dict(counts),cutoff_quantiles=dict(zip(['min','p25','median','p75','max'],np.percentile([r['chunks'] for r in taa],[0,25,50,75,100]).tolist())),
 knee_histogram=dict(Counter(d['taak']['knee'] for d in ds.values())),
 window_radius_histogram=dict(Counter(d['taak']['window_radius'] for d in ds.values())),
 knee_first_rank=sum(d['taak']['knee']==1 for d in ds.values()),
 cutoff_le9=sum(r['chunks']<=9 for r in taa),
 cutoff_ge30=sum(r['chunks']>=30 for r in taa),
 by_question_type={})
for t in sorted(set(r['question_type'] for r in taa)):
 rr=[r for r in taa if r['question_type']==t]
 analysis['by_question_type'][t]=dict(n=len(rr),mean_k=statistics.mean(r['chunks'] for r in rr),all_evidence=statistics.mean(r['all_evidence'] for r in rr))
(OUT/'analysis.json').write_text(json.dumps(analysis,ensure_ascii=False,indent=2))
labels={'top16':'Top-16','top20':'Top-20','top40':'Top-40','car_raw':'CAR','taak_official':'TAA-k 공식 로직'}
order=['top16','top20','top40','car_raw','taak_official']
def pct(v):return f'{v*100:.2f}%'
def table():
 s='<table><tr><th>방법</th><th>평균 선택 수</th><th>입력 토큰</th><th>근거 문장 재현율</th><th>전체 근거 보존</th><th>선택 시간 평균 / p95</th></tr>'
 for m in order:
  a=M[m];s+=f'<tr><td>{labels[m]}</td><td>{a["chunks"]:.2f}</td><td>{a["prompt_tokens"]:,.1f}</td><td>{pct(a["fact_recall"])}</td><td>{pct(a["all_evidence"])} ({a["all_evidence_count"]}/{n})</td><td>{a["selection_ms"]:.3f} / {a["selection_ms_p95"]:.3f} ms</td></tr>'
 return s+'</table>'
def hist():
 h=M['taak_official']['cutoff_histogram'];mx=max(h.values());s='<svg viewBox="0 0 880 250" role="img" aria-label="TAA-k 선택 개수별 질문 수">'
 for k in range(1,41):
  count=h.get(str(k),0);x=35+(k-1)*20;height=count/mx*180
  s+=f'<rect x="{x}" y="{205-height}" width="15" height="{height}" fill="#238577"><title>{k}개: {count}질문</title></rect>'
  if k%5==0 or k==1:s+=f'<text x="{x+5}" y="226" text-anchor="middle">{k}</text>'
 s+='<text x="440" y="249" text-anchor="middle">최종 전달 청크 수 (막대에 마우스를 올리면 질문 수 표시)</text></svg>'
 return s
# Deterministic representative examples, never cherry-pick only wins.
selected=[]
for title,pred in [('CAR는 보존했지만 TAA-k는 잘라낸 사례',lambda c:c['car_all'] and not c['taak_all']),
 ('TAA-k가 CAR보다 뒤까지 남겨 보존한 사례',lambda c:c['taak_all'] and not c['car_all']),
 ('Top-40 검색 단계에서 이미 근거를 놓친 사례',lambda c:c['category']=='retrieval_failure')]:
 c=next((c for c in cases if pred(c)),None)
 if c:selected.append((title,c))
casehtml=''
for title,c in selected:
 casehtml+=f'<article><h3>{title} · 질문 ID {c["query_id"]}</h3><p>{esc(c["question"])}</p><p>정답: {esc(str(c["answer"]))} · CAR {c["car_k"]}개 / TAA-k {c["taak_k"]}개 · 꺾임점 {c["knee"]}위</p><table><tr><th>근거 원문 제목</th><th>처음 검색된 순위</th><th>TAA-k에 남았나</th></tr>'
 for e in c['evidence']:
  rank=e['first_rank'];casehtml+=f'<tr><td>{esc(e["title"])}</td><td>{rank if rank is not None else "Top-40에 없음"}</td><td>{"보존" if rank is not None and rank<=c["taak_k"] else "누락"}</td></tr>'
 casehtml+='</table>'
 if c['required_prefix'] is not None:
  casehtml+=f'<p><b>이 질문은 최소 {c["required_prefix"]}위까지 남겨야 모든 근거가 보존됩니다.</b> TAA-k는 {c["taak_k"]}위, CAR는 {c["car_k"]}위에서 잘랐습니다. 이는 근거 보존 차이이며 생성 답변의 정오를 측정한 결과는 아닙니다.</p>'
 else:casehtml+='<p>Top-40에 없는 근거는 선택 개수를 조절해도 복구할 수 없습니다. 이 사례는 선택 실패와 구분해야 합니다.</p>'
 casehtml+='</article>'
a=M['taak_official'];car=M['car_raw'];saving=1-a['prompt_tokens']/M['top40']['prompt_tokens']
htmltext=f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>TAA-k · CAR 동일 Top-40 비교</title><style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo',sans-serif;background:#f4f6f7;color:#182d37;margin:0;line-height:1.65}}main{{max-width:1120px;margin:auto;padding:44px 28px}}h1{{font-size:36px;line-height:1.25}}h2{{margin-top:48px;border-bottom:2px solid #238577;padding-bottom:8px}}h3{{margin-top:0}}.notice{{background:#fff2d9;border-left:5px solid #c78218;padding:18px}}.cards{{display:flex;gap:16px;margin:24px 0}}.cards div,article{{background:white;padding:22px;border:1px solid #dde4e6;border-radius:10px;flex:1}}.cards b{{font-size:29px;display:block;color:#16766b}}table{{border-collapse:collapse;width:100%;background:white;font-size:14px}}th,td{{padding:11px 9px;border-bottom:1px solid #d5dfe2;text-align:left}}th{{background:#e4eeeb}}svg{{width:100%;background:white}}svg text{{font-size:12px;fill:#263d45}}code{{background:#e4eeeb;padding:2px 5px}}article{{margin:20px 0}}.muted{{color:#52666e}}a{{color:#146b91}}@media print{{main{{padding:0}}h2,article{{break-inside:avoid}}}}@media(max-width:700px){{.cards{{display:block}}table{{font-size:11px}}th,td{{padding:7px 3px}}}}
</style><main><p class="muted">2026-10-06 · MultiHop-RAG · 동일한 {n:,}개 질문과 검색 Top-40 후보</p><h1>TAA-k 구현·비교·실패 분석</h1>
<div class="notice"><b>실험의 지위: 공식 TAA-k 선택 로직을 동일 Top-40에 적용</b><br>논문에 연결된 공식 저장소에서 선택 함수 2개를 확보하여 수정 없이 실행했습니다. 데이터셋·검색기는 기존 CAR와 맞춘 적용 실험으로, 원 논문의 전체 벤치마크 재현은 아닙니다.</div>
<div class="cards"><div><b>{a['chunks']:.2f}개</b>TAA-k 평균 선택 청크</div><div><b>{pct(saving)}</b>Top-40 대비 입력 토큰 절감</div><div><b>{pct(a['all_evidence'])}</b>전체 gold 근거 보존율</div></div>
<h2>1. 논문·공식 구현 확인</h2><p>TAA-k는 검색 점수 곡선의 꺾임점으로 탐색 범위를 좁힌 뒤, 꼬리 분포의 GPD 적합도(CVM)로 절단 위치를 결정합니다. 학습이나 선택용 LLM 호출이 없는 방법입니다. 논문이 연결한 공식 익명 저장소의 웹 페이지는 오류가 났지만, 파일 API로 <code>TAA-k.py</code>와 <code>reranker.py</code>를 확보했습니다.</p><p>선택 함수 <code>_knee_detection</code>, <code>evtCvmWindowTruncation</code>의 원본을 수정 없이 로드하고, 공식 드라이버의 탐색 범위 설정을 그대로 연결했습니다. 원본 파이프라인 블록과 동일 결과가 나오는지를 포함한 6개 테스트를 통과했습니다. 원본의 임베딩 API 호출은 사용하지 않고 CAR에 저장된 점수를 입력합니다.</p>
<table><tr><th>항목</th><th>공식 코드에서 확인한 동작</th></tr><tr><td>꺾임점</td><td>x=(rank−1)/(N−1), 점수 정규화 후 argmax[y−(1−x)] + 1</td></tr><tr><td>탐색 반경</td><td>int(√(N·log10(N))). N=40이면 8. 논문 본문의 ceil(√(N log N))과 다름</td></tr><tr><td>꼬리값</td><td>0-based scores[k]−scores[k:]. 꼬리에는 0이 포함됨</td></tr><tr><td>GPD 적합</td><td>genpareto.fit(exceedances, loc=0). loc=0은 초기값이며 고정 옵션 floc=0과 다름</td></tr><tr><td>절단 위치</td><td>SciPy cramervonmises의 statistic이 최소인 k, 동률은 먼저 나온 k. 꼬리 최소 5개, step=1</td></tr></table><p>수식과 코드의 차이를 임의로 보정하지 않고 공식 코드 동작을 기준으로 했습니다. 소스 원본 및 SHA256을 함께 보관했습니다.</p>
<h2>2. 공통 실험 조건</h2><p>기존 CAR의 <code>retrievals.jsonl</code>과 <code>chunks.jsonl</code>을 그대로 재사용했습니다. MiniLM으로 검색한 40개 후보의 순서·점수·본문·gold 매핑은 동일합니다. 전체 2,556질의에서 null query 301개와 근거 매핑 불가 66개를 제외한 2,189개입니다.</p><p>토큰은 기존 CAR와 동일한 프롬프트를 o200k_base로 계산했습니다. 실제 API usage가 아닙니다. 선택 시간은 동일 프로세스·단일 스레드·워밍업 후 질문당 1회씩, 방법 실행 순서를 회전하여 측정했습니다. 검색·토큰화·답변 생성 시간은 제외했습니다. 고정 Top-k도 이번에는 작은 선택 처리 시간을 직접 측정했습니다.</p>
<h2>3. 전수 비교 결과</h2>{table()}<p>근거 문장 재현율은 질문별 gold 문장 포함 비율의 평균입니다. 전체 근거 보존율은 필요한 모든 gold 문장이 남은 질문 비율이며, <b>답변 정답률이 아닙니다.</b> 이전 CAR 및 고정 기준선 결과와 재실행의 품질·토큰 값 대조에서 차이가 난 항목은 {len(summary['legacy_audit_differences'])}개입니다. 시간은 이번 실행값을 사용합니다.</p>
<h2>4. 질문별 선택 개수와 실패</h2>{hist()}<p>선택 개수의 최솟값·중앙값·최댓값은 {analysis['cutoff_quantiles']['min']:.0f}·{analysis['cutoff_quantiles']['median']:.0f}·{analysis['cutoff_quantiles']['max']:.0f}개입니다. CAR는 약 20개로 집중되지만, 이번 TAA-k 공식 로직은 질문에 따라 개수를 바꿉니다. 개수가 달라진다는 사실만으로 품질 우위를 뜻하지는 않습니다.</p><p>공식 꺾임점이 1위인 질문은 {analysis['knee_first_rank']}/{n}개입니다. 반경이 8이므로 이 경우 후보 절단점은 1~9에 제한됩니다. 전체에서 9개 이하 선택은 {analysis['cutoff_le9']}개 질문, 30개 이상은 {analysis['cutoff_ge30']}개 질문입니다. 이런 분포는 현재 Top-40 점수 곡선과 공식 꺾임점 규칙의 상호작용으로 해석해야 합니다.</p>
<ul><li>Top-40 자체가 모든 근거를 찾은 질문: {searchok}/{n}. 나머지 {n-searchok}개는 검색 실패입니다.</li><li>Top-40 성공 질문 중 TAA-k 선택으로 근거를 잃은 질문: {counts['taak_selection_failure']}/{searchok} ({pct(counts['taak_selection_failure']/searchok)}).</li><li>전체 근거 보존 여부 기준 CAR보다 좋아진 질문 {counts['taak_wins_car']}개, 나빠진 질문 {counts['taak_loses_car']}개.</li></ul>{casehtml}
<h2>5. 해석과 프로젝트 활용</h2><p>이번 실험에서 TAA-k 공식 로직은 CAR보다 평균 {car['prompt_tokens']-a['prompt_tokens']:,.1f}토큰을 덜 전달하며, 전체 근거 보존율 차이는 {(a['all_evidence']-car['all_evidence'])*100:+.2f}%p입니다. 추가 선택 시간도 함께 비교해야 합니다. 이번 데이터·후보 수·실행 환경에서의 선택 시간이며, 다른 검색기나 후보 규모로 일반화할 수 없습니다.</p><p>프로젝트에 가져올 부분은 검색 점수 분포로 질문별 문서 예산을 정하는 구조입니다. 뒤쪽 연결 근거 누락이 남으므로 문서 다양성·최소 예산을 별도 개발 집합에서 검토할 수 있습니다. RECOMP은 선택 이후 압축으로 조합할 후보지만, 두 단계에서 근거 손실이 누적되는지 반드시 확인해야 합니다.</p>
<h2>6. 활용 시 주의점과 다음 단계</h2><p>원 논문은 WebQuestions·2WikiMultiHopQA·MuSiQue와 다른 임베딩 설정을 사용합니다. 우리는 MultiHop-RAG·MiniLM·이미 잘린 Top-40 후보를 사용하므로, 관찰된 결과는 해당 입력 조건의 성능입니다. Top-40 이후의 점수 분포는 알고리즘이 볼 수 없습니다. 원 논문의 답변 문자열 기반 관련성 라벨과 이번 gold 근거 문장 보존 채점도 달라서, 논문의 Recall/F1과 이 보고서의 근거 보존율을 직접 대조하면 안 됩니다. 꼬리 최소 5개 때문에 정상 탐색의 선택 수는 최대 35개입니다.</p><ol><li>RECOMP을 같은 후보에 적용하여 내용 압축의 품질·효율을 비교합니다.</li><li>같은 LLM에서 답변 EM/F1, 실제 API 입력 토큰, 전체 응답 시간을 측정합니다.</li><li>선택→압축 조합과 각 단독 방법을 비교하고, 근거 손실이 누적되는지 확인합니다.</li><li>개발/평가 분할을 고정한 뒤 유사 토큰 예산의 고정 기준선과 비교합니다. 이미 관찰한 평가 집합으로 임계값을 조정하지 않습니다.</li></ol>
<h2>교수님 보고용 핵심 문장</h2><article>CAR와 동일한 2,189개 질문·Top-40 후보에서 공식 TAA-k 선택 로직을 적용해 비교했습니다. 원 논문과 데이터·검색 환경이 달라 동일 조건 적용 실험으로 구분했습니다. 평균 {a['chunks']:.2f}개를 선택하고 Top-40 대비 토큰을 {saving*100:.2f}% 줄였지만, 전체 근거 보존율은 {a['all_evidence']*100:.2f}%였습니다. 질문별 문서 예산 조절 구조는 활용할 수 있으나, 다중 홉 근거 손실을 확인하면서 RECOMP 조합 및 답변 평가로 확장하겠습니다.</article>
<h2>출처·실행 자료</h2><ul><li><a href="https://arxiv.org/html/2606.11907v1">Song et al., TAA-k 원문 v1, §3 및 Algorithm 1</a></li><li><a href="https://anonymous.4open.science/r/pkdd2026taak">논문이 연결한 공식 저장소</a></li><li><a href="https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.genpareto.html">SciPy GPD 정의</a> · <a href="https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.cramervonmises.html">CVM 적분과 표본 통계량 정의</a></li><li><a href="https://arxiv.org/abs/2511.14769">CAR 논문</a> · <a href="https://github.com/yixuantt/MultiHop-RAG">MultiHop-RAG 공식 데이터</a></li><li><a href="summary.json">전수 요약</a> · <a href="per_query.csv">질문별 5개 방법 비교</a> · <a href="analysis.json">선택 분포·민감도</a> · <a href="failure_cases.jsonl">전체 사례</a> · <a href="manifest.json">버전·입력 SHA256</a> · <a href="details.jsonl">질문별 꺾임점·탐색 범위</a></li></ul></main></html>'''
if n<2189:htmltext=htmltext.replace('<h1>TAA-k 구현·비교·실패 분석</h1>',f'<h1>파일럿 {n}문항 - 전수 결과 아님</h1>')
(OUT/'TAAk_CAR_비교분석.html').write_text(htmltext)
print(json.dumps(analysis,ensure_ascii=False,indent=2))
