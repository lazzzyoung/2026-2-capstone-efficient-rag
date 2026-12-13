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
taa=[r for r in rows if r['method']=='taak_interpreted'];searchok=sum(r['top40_all_evidence'] for r in taa)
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
# Explicit diagnostic only: changing CVM integral to conventional sample-scaled W2.
alt=[]
for qid,d in ds.items():
 fits=[f for f in d['taak']['fits'] if f['valid']]
 k=min(fits,key=lambda f:(f['cvm']*f['tail_size'],f['k']))['k'] if fits else 40
 q=qs[qid];ids={a['chunk_id'] for a in q['top40'][:k]}
 allgold=all(set(g)&ids for g in q['gold_fact_chunk_options'])
 alt.append(dict(query_id=qid,k=k,all_evidence=int(allgold),changed=k!=d['taak']['cutoff']))
analysis=dict(counts=dict(counts),cutoff_quantiles=dict(zip(['min','p25','median','p75','max'],np.percentile([r['chunks'] for r in taa],[0,25,50,75,100]).tolist())),
 knee_histogram=dict(Counter(d['taak']['knee'] for d in ds.values())),
 literal_knee_histogram=dict(Counter(d['literal_paper_knee'] for d in ds.values())),
 fallback_count=sum(d['taak']['reason']!='minimum_cvm_integral' for d in ds.values()),
 selected_shape_nonnegative=sum(d['taak'].get('shape',-1)>=0 for d in ds.values()),
 selected_shape_below_minus_one=sum(d['taak'].get('shape',0)<-1 for d in ds.values()),
 invalid_fits=sum(not f['valid'] for d in ds.values() for f in d['taak']['fits']),
 cvm_scaling_sensitivity=dict(changed_cutoff=sum(a['changed'] for a in alt),mean_k=statistics.mean(a['k'] for a in alt),all_evidence=statistics.mean(a['all_evidence'] for a in alt)),
 by_question_type={})
for t in sorted(set(r['question_type'] for r in taa)):
 rr=[r for r in taa if r['question_type']==t]
 analysis['by_question_type'][t]=dict(n=len(rr),mean_k=statistics.mean(r['chunks'] for r in rr),all_evidence=statistics.mean(r['all_evidence'] for r in rr))
(OUT/'analysis.json').write_text(json.dumps(analysis,ensure_ascii=False,indent=2))
labels={'top16':'Top-16','top20':'Top-20','top40':'Top-40','car_raw':'CAR','taak_interpreted':'TAA-k 해석 구현'}
order=['top16','top20','top40','car_raw','taak_interpreted']
def pct(v):return f'{v*100:.2f}%'
def table():
 s='<table><tr><th>방법</th><th>평균 선택 수</th><th>입력 토큰</th><th>근거 문장 재현율</th><th>전체 근거 보존</th><th>선택 시간 평균 / p95</th></tr>'
 for m in order:
  a=M[m];s+=f'<tr><td>{labels[m]}</td><td>{a["chunks"]:.2f}</td><td>{a["prompt_tokens"]:,.1f}</td><td>{pct(a["fact_recall"])}</td><td>{pct(a["all_evidence"])} ({a["all_evidence_count"]}/{n})</td><td>{a["selection_ms"]:.3f} / {a["selection_ms_p95"]:.3f} ms</td></tr>'
 return s+'</table>'
def hist():
 h=M['taak_interpreted']['cutoff_histogram'];mx=max(h.values());s='<svg viewBox="0 0 880 250" role="img" aria-label="TAA-k 선택 개수별 질문 수">'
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
 casehtml+='</table></article>'
a=M['taak_interpreted'];car=M['car_raw'];saving=1-a['prompt_tokens']/M['top40']['prompt_tokens']
htmltext=f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>TAA-k · CAR 동일 Top-40 비교</title><style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo',sans-serif;background:#f4f6f7;color:#182d37;margin:0;line-height:1.65}}main{{max-width:1120px;margin:auto;padding:44px 28px}}h1{{font-size:36px;line-height:1.25}}h2{{margin-top:48px;border-bottom:2px solid #238577;padding-bottom:8px}}h3{{margin-top:0}}.notice{{background:#fff2d9;border-left:5px solid #c78218;padding:18px}}.cards{{display:flex;gap:16px;margin:24px 0}}.cards div,article{{background:white;padding:22px;border:1px solid #dde4e6;border-radius:10px;flex:1}}.cards b{{font-size:29px;display:block;color:#16766b}}table{{border-collapse:collapse;width:100%;background:white;font-size:14px}}th,td{{padding:11px 9px;border-bottom:1px solid #d5dfe2;text-align:left}}th{{background:#e4eeeb}}svg{{width:100%;background:white}}svg text{{font-size:12px;fill:#263d45}}code{{background:#e4eeeb;padding:2px 5px}}article{{margin:20px 0}}.muted{{color:#52666e}}a{{color:#146b91}}@media print{{main{{padding:0}}h2,article{{break-inside:avoid}}}}@media(max-width:700px){{.cards{{display:block}}table{{font-size:11px}}th,td{{padding:7px 3px}}}}
</style><main><p class="muted">2026-10-06 · MultiHop-RAG · 동일한 2,189개 질문과 검색 Top-40 후보</p><h1>TAA-k 구현·비교·실패 분석</h1>
<div class="notice"><b>실험의 지위: 논문을 해석한 독립 구현의 적용 실험</b><br>공식 저장소 접근 실패와 원문 수식의 부호 모호성 때문에, 이 결과를 공식 TAA-k 구현의 재현값이나 논문 성능 검증으로 주장할 수 없습니다. 아래 선택·토큰·근거 수치는 실제 실행 결과입니다.</div>
<div class="cards"><div><b>{a['chunks']:.2f}개</b>TAA-k 평균 선택 청크</div><div><b>{pct(saving)}</b>Top-40 대비 입력 토큰 절감</div><div><b>{pct(a['all_evidence'])}</b>전체 gold 근거 보존율</div></div>
<h2>1. 논문·공식 구현 확인</h2><p>논문은 검색 점수 곡선의 꺾임점으로 탐색 범위를 좁힌 뒤, 꼬리 분포의 GPD 적합도(CVM)로 절단 위치를 결정합니다. 학습이나 선택용 LLM 호출이 없는 방법입니다. 공식 링크는 <a href="https://anonymous.4open.science/r/pkdd2026taak">익명 저장소</a>이며, 이번 확인에서 페이지와 API가 모두 <code>not_connected</code>를 반환했습니다.</p>
<table><tr><th>항목</th><th>원문 확인</th><th>이번 구현 결정</th></tr><tr><td>꺾임점</td><td>내림차순 y와 오름차순 x에서 argmax(y−x)는 항상 첫 순위</td><td>내림차순 대각선 기준 편차 1−x−y 사용. x=(rank−1)/(N−1)</td></tr><tr><td>꼬리 반사값</td><td>sᵢ−sₖ (i&gt;k)는 0 이하</td><td>GPD에 넣는 비음수 값 sₖ−sᵢ 사용</td></tr><tr><td>탐색 범위</td><td>Δ=ceil(√(N log N)), 최소 꼬리 5개</td><td>N=40에서 Δ=13, k는 1~35 범위에서 제한</td></tr><tr><td>분포·적합도</td><td>MLE와 CVM 적분. 최적화기 등 세부 설정 미제공</td><td>SciPy genpareto.fit, loc=0, shape 비제약; CVM=W²/꼬리 크기. 동률은 작은 k</td></tr></table>
<p>위 수정은 저자가 확인한 정오표가 아닙니다. 원문 식을 문자 그대로 적용한 꺾임점은 실제 {n}개 질문 모두 1위입니다. 전체 동작 재현을 확정하려면 공식 코드 확보 또는 저자 확인이 필요합니다.</p>
<h2>2. 공통 실험 조건</h2><p>기존 CAR의 <code>retrievals.jsonl</code>과 <code>chunks.jsonl</code>을 그대로 재사용했습니다. MiniLM으로 검색한 40개 후보의 순서·점수·본문·gold 매핑은 동일합니다. 전체 2,556질의에서 null query 301개와 근거 매핑 불가 66개를 제외한 2,189개입니다.</p><p>토큰은 기존 CAR와 동일한 프롬프트를 o200k_base로 계산했습니다. 실제 API usage가 아닙니다. 선택 시간은 동일 프로세스·단일 스레드·워밍업 후 질문당 1회씩, 방법 실행 순서를 회전하여 측정했습니다. 검색·토큰화·답변 생성 시간은 제외했습니다. 고정 Top-k도 이번에는 작은 선택 처리 시간을 직접 측정했습니다.</p>
<h2>3. 전수 비교 결과</h2>{table()}<p>근거 문장 재현율은 질문별 gold 문장 포함 비율의 평균입니다. 전체 근거 보존율은 필요한 모든 gold 문장이 남은 질문 비율이며, <b>답변 정답률이 아닙니다.</b> 이전 CAR 결과와 재실행의 품질·토큰 값 대조에서 차이가 난 항목은 {len(summary['legacy_audit_differences'])}개입니다. 시간은 이번 실행값을 사용합니다.</p>
<h2>4. 질문별 선택 개수와 실패</h2>{hist()}<p>선택 개수의 최솟값·중앙값·최댓값은 {analysis['cutoff_quantiles']['min']:.0f}·{analysis['cutoff_quantiles']['median']:.0f}·{analysis['cutoff_quantiles']['max']:.0f}개입니다. CAR는 약 20개로 집중되지만, 이번 TAA-k 해석 구현은 질문에 따라 개수를 바꿉니다. 개수가 달라진다는 사실만으로 품질 우위를 뜻하지는 않습니다.</p>
<ul><li>Top-40 자체가 모든 근거를 찾은 질문: {searchok}/{n}. 나머지 {n-searchok}개는 검색 실패입니다.</li><li>Top-40 성공 질문 중 TAA-k 선택으로 근거를 잃은 질문: {counts['taak_selection_failure']}/{searchok} ({pct(counts['taak_selection_failure']/searchok)}).</li><li>전체 근거 보존 여부 기준 CAR보다 좋아진 질문 {counts['taak_wins_car']}개, 나빠진 질문 {counts['taak_loses_car']}개.</li><li>분포 적합 실패로 전부 남긴 질문 {analysis['fallback_count']}개. 선택된 shape≥0인 질문 {analysis['selected_shape_nonnegative']}개, shape&lt;−1인 질문 {analysis['selected_shape_below_minus_one']}개. 원문의 음수 shape 가정 및 유한 표본 MLE 안정성 점검이 필요합니다.</li></ul>{casehtml}
<h2>5. 해석과 프로젝트 활용</h2><p>이번 실험에서 TAA-k 해석 구현은 CAR보다 평균 {car['prompt_tokens']-a['prompt_tokens']:,.1f}토큰을 덜 전달하며, 전체 근거 보존율 차이는 {(a['all_evidence']-car['all_evidence'])*100:+.2f}%p입니다. 추가 선택 시간도 함께 비교해야 합니다. 독립 구현의 수치 최적화 속도에서 논문이 주장한 효율을 일반화할 수 없습니다.</p><p>프로젝트에 가져올 부분은 검색 점수 분포로 질문별 문서 예산을 정하는 구조입니다. 뒤쪽 연결 근거 누락이 남으므로 문서 다양성·최소 예산을 별도 개발 집합에서 검토할 수 있습니다. RECOMP은 선택 이후 압축으로 조합할 후보지만, 두 단계에서 근거 손실이 누적되는지 반드시 확인해야 합니다.</p>
<h2>6. 수치 규약 민감도와 다음 단계</h2><p>저장된 동일 GPD 적합 결과에서 CVM 적분 대신 표본 크기가 곱해진 W²를 최소화하면 {analysis['cvm_scaling_sensitivity']['changed_cutoff']}/{n}개 질문의 선택 수가 바뀝니다. 평균 선택 수는 {analysis['cvm_scaling_sensitivity']['mean_k']:.2f}, 전체 근거 보존율은 {pct(analysis['cvm_scaling_sensitivity']['all_evidence'])}입니다. 이 값은 구현 모호성 진단용이며, 평가 결과를 보고 더 좋은 규약으로 갈아탄 주 결과가 아닙니다.</p><ol><li>공식 TAA-k 코드 또는 저자 정오표로 부호·CVM 규약·GPD 제약을 확인합니다.</li><li>RECOMP을 동일 후보에 적용하고, 독립 평가와 선택→압축 조합을 비교합니다.</li><li>동일 LLM에서 답변 EM/F1, 실제 API 입력 토큰, 전체 응답 시간을 측정합니다.</li><li>개발/평가 분할을 고정한 뒤 같은 토큰 예산의 고정 기준선과 비교합니다. 현재 전체 평가 결과로 임계값을 튜닝하지 않습니다.</li></ol>
<h2>교수님 보고용 핵심 문장</h2><article>CAR와 동일한 2,189개 질문·Top-40 후보에서 TAA-k의 핵심 흐름을 독립 구현해 비교했습니다. 공식 코드 접근과 수식 해석에 제약이 있어 원 논문 재현과는 구분했습니다. 평균 {a['chunks']:.2f}개를 선택하고 Top-40 대비 토큰을 {saving*100:.2f}% 줄였지만, 전체 근거 보존율은 {a['all_evidence']*100:.2f}%였습니다. 질문별 문서 예산 조절 구조는 활용할 수 있으나, 다중 홉 근거 손실과 수치 규약 문제를 해결한 뒤 RECOMP 조합 및 답변 평가로 확장하겠습니다.</article>
<h2>출처·실행 자료</h2><ul><li><a href="https://arxiv.org/html/2606.11907v1">Song et al., TAA-k 원문 v1, §3 및 Algorithm 1</a></li><li><a href="https://anonymous.4open.science/r/pkdd2026taak">논문이 연결한 공식 저장소 (이번 접근 실패)</a></li><li><a href="https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.genpareto.html">SciPy GPD 정의</a> · <a href="https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.cramervonmises.html">CVM 적분과 표본 통계량 정의</a></li><li><a href="https://arxiv.org/abs/2511.14769">CAR 논문</a> · <a href="https://github.com/yixuantt/MultiHop-RAG">MultiHop-RAG 공식 데이터</a></li><li><a href="summary.json">전수 요약</a> · <a href="per_query.csv">질문별 5개 방법 비교</a> · <a href="analysis.json">선택 분포·민감도</a> · <a href="failure_cases.jsonl">전체 사례</a> · <a href="manifest.json">버전·입력 SHA256</a> · <a href="details.jsonl">질문별 GPD·경계 상세</a></li></ul></main></html>'''
(OUT/'TAAk_CAR_비교분석.html').write_text(htmltext)
print(json.dumps(analysis,ensure_ascii=False,indent=2))
