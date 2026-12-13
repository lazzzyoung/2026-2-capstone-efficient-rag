from common import *
from html import escape as esc
from collections import Counter
DEST=R/'output/2026-11-25/답변후확대_근거번호'
NAMES={'u1040':'unknown이면 10→40','u102040':'unknown이면 10→20→40','citation10':'근거 번호 답변 · Top-10','citation_unknown40':'근거 번호 답변 · unknown이면 40','citation_gap40':'근거 번호 답변 · 근거 누락도 40'}
def label(m):return NAMES.get(m,m.replace('top','고정 Top-'))
def table(headers,rows):return '<div class="scroll"><table><tr>'+''.join('<th>'+esc(str(x))+'</th>' for x in headers)+'</tr>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in r)+'</tr>' for r in rows)+'</table></div>'
def aggregate(rows,clean):
 out={}
 for m in sorted({r['method'] for r in rows},key=lambda m:(m.startswith('top'),int(m[3:]) if m.startswith('top') else m)):
  rr=[r for r in rows if r['method']==m];tt=[r for r in rr if r['query_id'] in clean];s=dict(n=len(rr),correct=sum(r['em'] for r in rr),timing_n=len(tt))
  for k in ['em','f1','chosen_k','final_prompt_tokens','cumulative_input_tokens','cumulative_output_tokens','all_evidence','fact_recall','calls']:s[k]=float(np.mean([r[k] for r in rr]))
  for k in ['total_seconds','selector_seconds','packing_selection_seconds','intermediate_generation_seconds','final_generation_seconds']:
   s[k]=float(np.mean([r[k] for r in tt])) if tt else None;s[k+'_p95']=float(np.percentile([r[k] for r in tt],95)) if tt else None
  s['truncated']=sum(r['output_truncated'] for r in rr);out[m]=s
 return out
def paired(rows,a,b):
 aa={r['query_id']:r for r in rows if r['method']==a};bb={r['query_id']:r for r in rows if r['method']==b};ids=sorted(aa);assert set(aa)==set(bb)
 d=np.array([aa[i]['em']-bb[i]['em'] for i in ids]);rng=np.random.default_rng(20261125);draw=np.zeros(5000)
 for typ in sorted({aa[i]['question_type'] for i in ids}):
  ix=[j for j,i in enumerate(ids) if aa[i]['question_type']==typ];draw+=d[rng.choice(ix,size=(5000,len(ix)),replace=True)].sum(axis=1)
 return dict(diff_pp=float(d.mean()*100),ci95_pp=(np.percentile(draw/len(ids),[2.5,97.5])*100).tolist(),wins=[i for i,v in zip(ids,d) if v>0],losses=[i for i,v in zip(ids,d) if v<0],prediction_changes=sum(aa[i]['prediction']!=bb[i]['prediction'] for i in ids))
def fmt(x,d=2):return '미측정' if x is None else f'{x:,.{d}f}'
def block(split):
 if not (O/f'{split}_logical.json').exists():return '<p>평가 진행 중. 완료 전 개선 여부를 판정하지 않는다.</p>',None
 rows=read(O/f'{split}_logical.json');calls=lines(O/f'{split}_calls.jsonl');bad={int(r['key'].split(':')[0]) for r in calls if r['sleep_suspected']};ids={r['query_id'] for r in rows};s=aggregate(rows,ids-bad);policy=[m for m in s if not m.startswith('top')];pairs={}
 h=f'<p>답변 품질 {len(ids)}질문. 모든 방식의 공통 시간 비교 {len(ids-bad)}질문. 절전 의심으로 제외한 질문 ID: {esc(str(sorted(bad)))}.</p>'
 h+=table(['방법','정답 / 질문','EM / F1 (%)','평균 최종 조각 수','최종 입력 토큰','누적 입력 / 출력 토큰','호출 수'],[[label(m),f'{int(v["correct"])}/{v["n"]}',f'{v["em"]*100:.2f} / {v["f1"]*100:.2f}',fmt(v['chosen_k']),fmt(v['final_prompt_tokens'],1),f'{v["cumulative_input_tokens"]:,.1f} / {v["cumulative_output_tokens"]:.1f}',fmt(v['calls'])] for m,v in s.items()])
 h+=table(['방법','모든 근거 / 평균 근거 (%)','선택·입력 구성 평균 (초)','확대 전 답변 평균 (초)','최종 답변 평균 (초)','전체 합산 평균 / p95 (초)'],[[label(m),f'{v["all_evidence"]*100:.2f} / {v["fact_recall"]*100:.2f}',fmt(v['packing_selection_seconds'],5),fmt(v['intermediate_generation_seconds']),fmt(v['final_generation_seconds']),f'{fmt(v["total_seconds"])} / {fmt(v["total_seconds_p95"])}'] for m,v in s.items()])
 h+='<p>선택 시간은 규칙 계산·문장 번호 검사 등 로컬 처리를 뜻한다. 확대 전 답변 생성 비용은 별도 열에 포함하며, 전처리만 작다는 이유로 전체 비용이 작다고 해석하지 않는다.</p>'
 h+=table(['방법','순수 선택 평균 / p95 (초)','출력 길이 제한에 도달한 최종 답변'],[[label(m),f'{fmt(v["selector_seconds"],6)} / {fmt(v["selector_seconds_p95"],6)}',v['truncated']] for m,v in s.items()])
 for m in policy:
  rr=[r for r in rows if r['method']==m];counts=Counter(r['chosen_k'] for r in rr);h+=f'<p><b>{esc(label(m))}</b> 최종 범위: {esc(str(dict(sorted(counts.items()))))}.</p>'
  baselines=['top10','top20','top40'] if m in ['u1040','u102040'] else ['u1040','citation10','citation_unknown40']
  for base in baselines:
   if base==m:continue
   p=paired(rows,m,base);pairs[f'{m}-{base}']=p;h+=f'<p>{esc(label(m))} − {esc(label(base))}: EM {p["diff_pp"]:+.2f}%p, 대응 bootstrap 95% 구간 [{p["ci95_pp"][0]:+.2f}, {p["ci95_pp"][1]:+.2f}]%p. 개선 {len(p["wins"])}질문 · 악화 {len(p["losses"])}질문.</p>'
 b=s['top40'];h+='<h3>Top-40 대비 입력 절감과 근거 손실</h3>'+table(['방법','최종 입력 절감','누적 입력 절감','모든 근거 보존 차이 (%p)'],[[label(m),f'{100*(1-s[m]["final_prompt_tokens"]/b["final_prompt_tokens"]):.2f}%',f'{100*(1-s[m]["cumulative_input_tokens"]/b["cumulative_input_tokens"]):.2f}%',f'{100*(s[m]["all_evidence"]-b["all_evidence"]):+.2f}'] for m in policy])
 c=read(O/f'{split}_controls.json');h+='<details><summary>비슷한 선택량·입력 토큰의 고정 기준선</summary><pre>'+esc(json.dumps(c,ensure_ascii=False,indent=2))+'</pre><p>누적 입력이 고정 Top-40의 범위를 넘으면 동일 비용의 기준선이 없는 것으로 표시한다. 최종 조각 수와 반복 호출의 누적 입력은 다른 단위이다.</p></details>'
 h+='<h3>질문 유형별 EM</h3>'+table(['방법','비교','추론','시간'],[[label(m)]+[f'{sum(r["em"] for r in rows if r["method"]==m and r["question_type"]==t):.0f}/{sum(r["method"]==m and r["question_type"]==t for r in rows)}' for t in ['comparison_query','inference_query','temporal_query']] for m in s])
 h+='<h3>개선·악화 사례</h3>';by={(r['query_id'],r['method']):r for r in rows}
 for pair,p in pairs.items():
  method,base=pair.split('-')
  for qid in p['wins'][:1]+p['losses'][:1]:
   a=by[qid,method];b=by[qid,base];h+=f'<details><summary>Q{qid} · {esc(label(method))} / {esc(label(base))}</summary><p>{esc(a["question"])}</p><p>정답: {esc(a["gold_answer"])} · 비교 답변: {esc(b["prediction"])} → {esc(a["prediction"])} · 방문 범위: {a["visited_k"]}</p>'
   if 'citation_record' in a:
    cc=a['citation_record'];ev=[dict(condition=x['condition'],sentences=[dict(id=i,text=cc['valid_sentence_ids'].get(i,'유효하지 않은 번호')) for i in x['sentence_ids']]) for x in cc['evidence']];h+='<pre>'+esc(json.dumps(dict(evidence=ev,missing=cc['missing'],ready=cc['ready']),ensure_ascii=False,indent=2))+'</pre>'
   h+='</details>'
 trend=lines(O/f'{split}_trend.jsonl');h+='<details><summary>고정 Top-1~40 전체 근거·토큰 추세</summary>'+table(['k','평균 입력 토큰','모든 근거 보존 (%)','평균 근거 보존 (%)'],[[k,fmt(float(np.mean([r['rows'][k-1]['prompt_tokens'] for r in trend]))),fmt(float(np.mean([r['rows'][k-1]['all_evidence'] for r in trend]))*100),fmt(float(np.mean([r['rows'][k-1]['fact_recall'] for r in trend]))*100)] for k in range(1,41)])+'</details>'
 return h,dict(methods=s,paired=pairs,excluded_timing_ids=sorted(bad),controls=c)
def main():
 DEST.mkdir(parents=True,exist_ok=True);state=read(O/'pipeline_status.json') if (O/'pipeline_status.json').exists() else {'state':'prepared'}
 h='''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>답변 후 문서 확대와 근거 번호 실험</title><style>body{background:#172227;color:#eef5f5;font:16px/1.7 system-ui;margin:0}main{max-width:1200px;margin:auto;padding:40px 24px}h2{border-top:1px solid #40545b;padding-top:24px;margin-top:44px}b,th{color:#60d9c2}td,th{padding:12px;text-align:left;border-bottom:1px solid #40545b}table{border-collapse:collapse;width:100%}.scroll{overflow:auto}details{background:#22353d;padding:18px;margin:12px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere}small{color:#b6c8cb}</style><main><small>사전 고정한 새 질문 평가 · 2026-11-25</small><h1>먼저 답변하고 필요한 경우에만 확대하면<br>정확도와 처리 부담의 균형이 개선되는가?</h1>'''
 h+=f'<p>실행 상태: {esc(state["state"])} · 생성 시각 {esc(now())}</p>'
 h+='<h2>1. 가설과 실험 범위</h2><p>1차 실험은 Top-10 답변이 unknown인 경우에만 Top-40 또는 Top-20→40으로 확대한다. 별도 질문 분해와 충분성 판단 호출은 없다. 2차 탐색 실험은 Top-10에서 답변·조건별 근거 문장 번호·누락 정보를 한 번에 출력한다. 답변 형식 변경 효과와 확대 규칙 효과를 분리하기 위해 근거 번호 답변만 사용한 경우, unknown만 확대하는 경우, 근거 누락도 확대하는 경우를 비교한다.</p><p>새 100질문(비교34·추론33·시간33)과 별도 새 30질문(유형별10)을 사전 고정했다. 이전 답변 평가와 질문 ID를 분리했지만 기사와 주제는 공유될 수 있다. 30질문 결과는 탐색용이며 독립 검증이 필요하다. 공식 Adaptive-RAG 재현이나 새로운 검색은 수행하지 않는 자체 규칙 실험이다.</p><p>검색 Top-40, Llama3.2 3B Q4_K_M, temperature0, seed20261029, context16384를 고정했다. 직접 답변 프롬프트는 기존과 같다. 근거 번호 방식은 원문을 제거하지 않고 기존 문장 경계에 번호를 넣는다. 정답·지정 근거는 모델 입력이나 경로 결정에 사용하지 않는다. 유효한 문장 번호가 올바른 의미의 근거라는 보장은 없다.</p>'
 h+='<h2>2. 품질·비용 집계 기준</h2><p>이번 표본의 답변은 새로 생성한다. 동일 질문·동일 직접 답변 프롬프트는 정책과 고정 기준선이 한 호출을 공유하고, 각 정책에서 방문한 모든 호출의 비용을 합산한다. 이는 사전 고정 정책의 구성 요소 합산이며 독립적인 연속 서비스 실행 지연시간과는 구분한다. 확대 전 답변의 입력·출력 토큰도 누적 비용에 포함한다.</p><p>모델 로딩은 호출 시간에 포함하고 캐시 초기화 관리 비용은 별도로 기록한다. 최초 검색, 오프라인 인덱싱·문장 분할은 기존 결과를 사용하여 측정하지 않았다. 절전이 의심되는 호출을 포함한 질문은 모든 방식의 시간 비교에서 함께 제외하며, 답변 품질은 전체 질문으로 평가한다.</p>'
 summaries={}
 for split,title in [('test','3. 새 100질문 · unknown 기반 확대'),('pilot','4. 별도 30질문 · 근거 번호 탐색')]:
  body,s=block(split);h+='<h2>'+title+'</h2>'+body
  if s:summaries[split]=s
 h+='<p>정답 수가 같아도 성공 질문 집합은 다를 수 있다. 근거 보존은 답변 정답률과 구분한다. 입력 절감 자체와 같은 입력·누적 비용에서의 선택 이점을 나누어 평가한다.</p></main></html>'
 (DEST/'index.html').write_text(h);save(O/'summary.json',summaries)
if __name__=='__main__':main()
