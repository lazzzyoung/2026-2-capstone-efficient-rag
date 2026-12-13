from common import *
from html import escape as esc
from collections import Counter
DEST=R/'output/2026-11-24/단계적문서확대'
def label(m):return '조건부 10→20→40' if m=='adaptive' else m.replace('top','고정 Top-')
def table(head,rows):
 return '<div class="scroll"><table><tr>'+''.join('<th>'+esc(str(x))+'</th>' for x in head)+'</tr>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in r)+'</tr>' for r in rows)+'</table></div>'
def aggregate(rows):
 out={}
 for m in sorted({r['method'] for r in rows},key=lambda m:0 if m=='adaptive' else int(m[3:])):
  rs=[r for r in rows if r['method']==m];s=dict(n=len(rs),correct=sum(r['em'] for r in rs))
  for key in ['em','f1','chosen_k','final_prompt_tokens','cumulative_input_tokens','cumulative_output_tokens','all_evidence','fact_recall','preprocess_seconds','selector_seconds','generation_seconds','total_seconds','cache_reset_seconds','calls']:
   s[key]=float(np.mean([r[key] for r in rs]))
  for key in ['preprocess_seconds','selector_seconds','total_seconds']:s[key+'_p95']=float(np.percentile([r[key] for r in rs],95))
  s['truncated']=sum(r['final_answer_truncated'] for r in rs);out[m]=s
 return out
def paired(rows,base):
 a={r['query_id']:r for r in rows if r['method']=='adaptive'};b={r['query_id']:r for r in rows if r['method']==base};ids=sorted(a);assert set(a)==set(b)
 diff=np.array([a[i]['em']-b[i]['em'] for i in ids]);rng=np.random.default_rng(20261124);draw=np.zeros(5000)
 for typ in sorted({a[i]['question_type'] for i in ids}):
  ix=[j for j,i in enumerate(ids) if a[i]['question_type']==typ];draw+=diff[rng.choice(ix,size=(5000,len(ix)),replace=True)].sum(axis=1)
 return dict(diff_pp=100*float(diff.mean()),ci95_pp=(np.percentile(draw/len(ids),[2.5,97.5])*100).tolist(),wins=[i for i,d in zip(ids,diff) if d>0],losses=[i for i,d in zip(ids,diff) if d<0])
def figure(s):
 # Inline SVG keeps the audience report self-contained.
 pts=[(m,v['total_seconds'],v['em']*100) for m,v in s.items()];xmax=max(x for m,x,y in pts)*1.12
 xy=lambda x,y:(65+x/xmax*670,290-y/100*250)
 svg='<svg viewBox="0 0 800 355" role="img" aria-label="판단과 답변 생성 비용을 포함한 시간과 EM"><path d="M65 30V290H750" fill="none" stroke="#92a8b0"/>'
 for y in [0,25,50,75,100]:
  xx,yy=xy(0,y);svg+=f'<path d="M65 {yy}H750" stroke="#32464e"/><text x="28" y="{yy+4}" fill="#bdcdd2">{y}</text>'
 for x in np.linspace(0,xmax,5):
  xx,yy=xy(x,0);svg+=f'<text x="{xx-8}" y="310" fill="#bdcdd2">{x:.0f}</text>'
 for m,x,y in pts:
  xx,yy=xy(x,y);color='#ffb074' if m=='adaptive' else '#60d9c2'
  svg+=f'<circle cx="{xx}" cy="{yy}" r="5" fill="{color}"/><text x="{xx+7}" y="{yy-8 if m=="adaptive" else yy+16}" fill="{color}" font-size="12">{esc(label(m))}</text>'
 return svg+'<text x="260" y="344" fill="#fff">평균 판단·입력 준비·답변 생성 시간 (초)</text><text x="25" y="18" fill="#fff">EM (%)</text></svg>'
def block(split):
 if not (O/f'{split}_logical.json').exists():return '<p>평가 진행 중. 완료 전 품질 개선 여부는 판정하지 않는다.</p>',None
 rows=read(O/f'{split}_logical.json');s=aggregate(rows);routes=lines(O/f'{split}_routes.jsonl');controls=read(O/f'{split}_controls.json');by={(r['query_id'],r['method']):r for r in rows}
 pairs={m:paired(rows,m) for m in ['top10','top20','top40']};cnt=Counter(r['chosen_k'] for r in routes)
 visits=[v for r in routes for v in r['visits']]
 h=f'<p>종료 범위: Top-10 {cnt[10]}질문 · Top-20 {cnt[20]}질문 · Top-40 {cnt[40]}질문. 평균 {controls["mean_k"]:.2f}조각.</p>'
 h+=f'<p>정보 요구 생성 형식 실패 {sum(bool(r["requirements_fallback"]) for r in routes)}질문. 근거 확인 형식 실패 {sum(not v["parse_valid"] for v in visits)}/{len(visits)}호출. 형식 성공률은 의미적 정확도가 아니다.</p>'
 h+=table(['방법','EM 정답 / 질문','EM / F1 (%)','최종 입력 토큰','누적 입력 / 출력 토큰','평균 호출 수'],[
 [label(m),f'{int(v["correct"])}/{v["n"]}',f'{v["em"]*100:.2f} / {v["f1"]*100:.2f}',f'{v["final_prompt_tokens"]:,.1f}',f'{v["cumulative_input_tokens"]:,.1f} / {v["cumulative_output_tokens"]:,.1f}',f'{v["calls"]:.2f}'] for m,v in s.items()])
 h+=table(['방법','모든 지정 근거 / 평균 근거 (%)','전처리 평균 / p95 (초)','판단·선택만 평균 / p95 (초)','전처리+생성 평균 / p95 (초)'],[
 [label(m),f'{100*v["all_evidence"]:.2f} / {100*v["fact_recall"]:.2f}',f'{v["preprocess_seconds"]:.3f} / {v["preprocess_seconds_p95"]:.3f}',f'{v["selector_seconds"]:.3f} / {v["selector_seconds_p95"]:.3f}',f'{v["total_seconds"]:.3f} / {v["total_seconds_p95"]:.3f}'] for m,v in s.items()])
 h+=figure(s)
 for m,p in pairs.items():
  h+=f'<p>조건부 확대 − {label(m)}: EM <b>{p["diff_pp"]:+.2f}%p</b>, 유형별 대응 bootstrap 95% 구간 [{p["ci95_pp"][0]:+.2f}, {p["ci95_pp"][1]:+.2f}]%p. 개선 {len(p["wins"])}질문, 악화 {len(p["losses"])}질문.</p>'
 a=s['adaptive'];b=s['top40'];h+=f'<p>Top-40 대비 최종 입력 절감 {100*(1-a["final_prompt_tokens"]/b["final_prompt_tokens"]):.2f}%, 판단 호출까지 포함한 누적 입력 절감 {100*(1-a["cumulative_input_tokens"]/b["cumulative_input_tokens"]):.2f}%. 모든 지정 근거 보존 차이 {100*(a["all_evidence"]-b["all_evidence"]):+.2f}%p. 음수 절감은 사용량 증가를 뜻한다.</p>'
 h+=f'<p>최종 토큰 기준 비교 구간: {esc(str(controls["brackets"]["final_tokens"]))}. 누적 입력 기준 비교 구간: {esc(str(controls["brackets"]["cumulative_tokens"]))}. 누적 입력이 Top-40 범위를 넘으면 같은 비용의 고정 기준선으로 간주하지 않는다.</p>'
 h+='<h3>질문 유형별 결과</h3>'+table(['방법','비교','추론','시간'],[[label(m)]+[f'{sum(r["em"] for r in rows if r["method"]==m and r["question_type"]==t):.0f}/{sum(r["method"]==m and r["question_type"]==t for r in rows)}' for t in ['comparison_query','inference_query','temporal_query']] for m in s])
 early=[r for r in routes if r['chosen_k']<40];miss=[r['query_id'] for r in early if not by[r['query_id'],'adaptive']['em'] and by[r['query_id'],'top40']['em']]
 h+=f'<p>조기 종료 {len(early)}질문 중 선택 범위에서는 오답이고 Top-40에서는 정답인 질문: {len(miss)}개. 이는 조기 종료의 실패 후보이며, 근거 부족만을 원인으로 확정하지 않는다.</p>'
 h+='<h3>판단 기록과 개선·악화 사례</h3>'
 example_ids=list(dict.fromkeys(pairs['top20']['wins'][:2]+pairs['top20']['losses'][:2]+miss[:2]));rmap={r['query_id']:r for r in routes}
 for qid in example_ids:
  x=by[qid,'adaptive'];route=rmap[qid]
  h+=f'<details><summary>Q{qid} · Top-{route["chosen_k"]} 종료 · 답변 {esc(x["prediction"])}</summary><p>{esc(x["question"])}</p><p>정답 {esc(x["gold_answer"])} · Top-20 {esc(by[qid,"top20"]["prediction"])} · Top-40 {esc(by[qid,"top40"]["prediction"])}</p><pre>{esc(json.dumps(route,ensure_ascii=False,indent=2))}</pre></details>'
 trend=lines(O/f'{split}_trend.jsonl');h+='<details><summary>고정 Top-1~40 전체 입력·근거 추세</summary>'+table(['k','입력 토큰','모든 근거 (%)','평균 근거 (%)'],[[k,f'{np.mean([r["rows"][k-1]["final_prompt_tokens"] for r in trend]):.2f}',f'{np.mean([r["rows"][k-1]["all_evidence"] for r in trend])*100:.2f}',f'{np.mean([r["rows"][k-1]["fact_recall"] for r in trend])*100:.2f}'] for k in range(1,41)])+'</details>'
 return h,dict(methods=s,paired=pairs,exit_counts=dict(cnt),early_stop_wrong_but_top40_correct=miss,controls=controls)
def main():
 DEST.mkdir(parents=True,exist_ok=True);c=cfg();state=read(O/'pipeline_status.json') if (O/'pipeline_status.json').exists() else {'state':'prepared'}
 h='''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>필요한 경우에만 문서 범위를 늘리는 RAG</title><style>body{background:#172227;color:#eff5f5;font:16px/1.7 system-ui;margin:0}main{max-width:1150px;margin:auto;padding:40px 24px}h2{margin-top:48px;border-top:1px solid #40545b;padding-top:24px}b,th{color:#60d9c2}td,th{padding:12px;text-align:left;border-bottom:1px solid #40545b}table{border-collapse:collapse;width:100%}.scroll{overflow:auto}details{background:#22353d;padding:18px;margin:14px 0;border-radius:8px}pre{white-space:pre-wrap;overflow-wrap:anywhere}svg{width:100%;max-width:850px}small{color:#b6c8cb}</style><main><small>조건부 문서 확대 실험 · 2026-11-24</small><h1>Top-10으로 시작해 필요한 경우에만<br>Top-20·40으로 확대하면 효율적인가?</h1>'''
 h+=f'<p>실행 상태: {esc(state["state"])}. 기록 시각: {esc(now())}.</p>'
 h+='<h2>가설과 방법</h2><p>질문만 보고 필요한 정보 2~4개를 정리한다. Top-10에서 각 정보의 출처와 인용문을 찾고, 모든 항목이 지원되며 질문 전체에 답할 수 있다고 판단한 경우 종료한다. 인용문이 해당 입력 문서에 있는지 프로그램으로 검사한다. 부족하거나 출력 형식이 잘못되면 Top-20, 이어서 Top-40으로 확대한다. Top-40은 최대 범위이며, 충분한 근거를 보장하지 않는다.</p><p>기존 검색 Top-40의 앞부분을 늘리는 자체 규칙이다. 새 검색, 학습, RECOMP 압축, 공식 Adaptive-RAG 재현은 수행하지 않는다. 정답과 지정 근거는 경로 결정에 사용하지 않고 평가에만 사용한다. 문서의 의미적 관련성과 질문 조건의 완전성은 인용문 존재 검사만으로 보장되지 않는다.</p>'
 h+='<h2>평가 조건</h2><p>기존 개발용 30질문으로 실행을 점검하고, 이전 답변 평가 질문을 제외한 새 100질문(비교34·추론33·시간33)에서 규칙을 고정하여 평가한다. 기사·주제는 공유될 수 있으며 완전히 새로운 도메인의 검증은 아니다. 답변 모델은 Llama3.2 3B Q4_K_M, temperature 0, seed 20261029, context 16,384이며 기존 답변 프롬프트를 유지한다.</p><p>인용 검사 결과를 최종 답변 프롬프트에 추가하지 않는다. 동일 질문·동일 범위의 최종 답변 호출은 고정 방식과 공유하여 문서 범위 결정만 비교한다. 시간은 각 단계에서 측정한 값을 합산한 것으로, 실제 서비스 전체를 한 번에 실행한 지연시간과는 구분한다.</p><p>전처리에는 정보 요구 생성, 방문한 범위의 확인 호출, 인용 검증, 입력 구성을 포함한다. 각 모델 호출의 로딩 시간도 포함하며 캐시 초기화 관리 시간은 별도 기록한다. 최초 검색과 오프라인 인덱싱은 기존 결과를 재사용해 측정하지 않았다. 누적 토큰은 중간 판단 호출과 최종 답변을 모두 합산한다.</p>'
 result={}
 for split,title in [('dev','개발용 30질문'),('test','별도 평가용 100질문')]:
  part,data=block(split);h+='<h2>'+title+'</h2>'+part
  if data:result[split]=data
 h+='<p>단일 실행·소규모 표본 결과이며, 입력 절감만으로 개선이라고 판정하지 않는다. 비슷한 입력량의 고정 방식, 누적 처리 부담, 답변 EM/F1 및 근거 보존을 함께 비교한다.</p></main></html>'
 (DEST/'index.html').write_text(h);save(O/'summary.json',result)
if __name__=='__main__':main()
