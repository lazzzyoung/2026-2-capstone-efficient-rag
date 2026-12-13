from core import *
from html import escape
DEST=R/'output/2026-11-28/입력구성과답변형식검증'
LABELS={'top10':'고정 Top-10','long_limit10':'Top-10, 출력 한도만 640','numbered10':'문장 번호만 추가','json10':'답만 JSON으로 출력','numbered_json10':'문장 번호와 JSON','task_json10':'질문 조건 지시와 JSON','citation10':'답변 후 근거 번호','citation_meta10':'근거 번호와 기사 정보','citation_rrf10':'키워드 결합 재정렬','facts_first10':'근거 정리 후 답변'}
def label(m):return LABELS.get(m,'고정 Top-'+m[3:] if m.startswith('top') else m)
def esc(x):return escape(str(x))
def fmt(x,n=2):return '측정 없음' if x is None else f'{x:,.{n}f}'
def table(headers,rows):
 return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(v)+'</th>' for v in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in r)+'</tr>' for r in rows)+'</tbody></table></div>'
def chart(summary,filename):
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 ms=list(summary['methods']);vs=summary['methods'];fig,ax=plt.subplots(figsize=(10,5));fig.patch.set_facecolor('#172227');ax.set_facecolor('#172227')
 for m in ms:
  d=vs[m]
  if d['total_seconds'] is None:continue
  ax.scatter(d['total_seconds'],100*d['em'],color='#60d9c2' if m.startswith('top') else '#ffad76',s=50)
  ax.annotate(m,(d['total_seconds'],100*d['em']),xytext=(4,5),textcoords='offset points',color='white',fontsize=8)
 ax.set_xlabel('Mean measured preparation + generation (s)',color='white');ax.set_ylabel('Answer EM (%)',color='white');ax.tick_params(colors='white');ax.grid(alpha=.2);fig.tight_layout();fig.savefig(DEST/filename,dpi=150);plt.close(fig)
def comparisons(rows,pairs):
 results={f'{a} / {b}':paired(rows,a,b) for a,b in pairs};results={k:v for k,v in results.items() if v}
 # Family adjustment for precisely these prespecified primary comparisons.
 keys=sorted(results,key=lambda k:results[k]['mcnemar_exact_p']);last=0.
 for j,k in enumerate(keys):
  v=results[k];last=max(last,min(1.,(len(keys)-j)*v['mcnemar_exact_p']));v['holm_p']=last
 return results
def block(rows,title,name,pairs=None,complete=False):
 if not rows:return '<h2>'+title+'</h2><p>실행 대기.</p>',None
 # Partial displays compare only common completed questions, not unequal denominators.
 expected=protocol()['development_methods'] if name=='development' else read(O/'evaluation_plan.json')['methods']
 ids_by={m:{r['query_id'] for r in rows if r['method']==m} for m in expected};common=set.intersection(*ids_by.values())
 rr=[r for r in rows if r['query_id'] in common and r['method'] in expected]
 h='<h2>'+title+'</h2>'+f'<p>모든 비교 방식이 완료된 공통 {len(common)}질문. '+('계획된 표본의 집계.' if complete else '중간 집계로, 최종 결론에 사용하지 않는다.')+'</p>'
 if not rr:return h,None
 s=aggregate(rr);ms=s['methods'];h+=table(['방법','정답 수 / 질문 수','EM (%)','F1 (%)','입력 토큰','출력 토큰','평균 / p95 초'],[[label(m),f'{int(d["correct"])}/{d["n"]}',fmt(d['em']*100),fmt(d['f1']*100),fmt(d['input_tokens'],1),fmt(d['output_tokens'],1),fmt(d['total_seconds'])+' / '+fmt(d['total_seconds_p95'])] for m,d in ms.items()])
 h+=f'<p>시간 비교 제외 질문: {esc(s["excluded_timing_ids"])}. 답변 평가는 제외하지 않는다. 시간은 선택, 입력 구성, 출력 해석, 모델 로딩과 생성 요청을 포함한다. 최초 검색과 기존 문장 분할은 측정하지 않았다.</p>'
 h+=table(['방법','모든 근거 보존 (%)','평균 근거 보존 (%)','전처리 평균 / p95 초','선택 평균 / p95 초','잘린 출력 또는 형식 실패'],[[label(m),fmt(d['all_evidence']*100),fmt(d['fact_recall']*100),fmt(d['prep_seconds'],5)+' / '+fmt(d['prep_seconds_p95'],5),fmt(d['selector_seconds'],6)+' / '+fmt(d['selector_seconds_p95'],6),d['invalid']] for m,d in ms.items()])
 h+=table(['방법','비교 질문','추론 질문','시간 질문'],[[label(m)]+[f'{int(d["by_type"].get(t,{}).get("correct",0))}/{d["by_type"].get(t,{}).get("n",0)}' for t in ['comparison_query','inference_query','temporal_query']] for m,d in ms.items()])
 chart(s,name+'.png');h+=f'<img src="{name}.png" alt="정답률과 전체 처리 시간 비교">'
 if pairs:
  c=comparisons(rr,pairs);s['paired']=c
  h+=table(['비교','EM 차이 (%p)','대응 95% 구간','개선 / 악화 질문','McNemar p / Holm p'],[[key,fmt(v['delta_pp']),f'{v["ci95_pp"][0]:+.2f} ~ {v["ci95_pp"][1]:+.2f}',f'{len(v["wins"])} / {len(v["losses"])}',f'{v["mcnemar_exact_p"]:.4f} / {v["holm_p"]:.4f}'] for key,v in c.items()])
  h+='<p>질문 유형별 대응 bootstrap 4,000회. 개발 표본의 검정은 탐색용이며 최종 효과를 입증하지 않는다. 최종 200질문의 세 가지 사전 지정 비교에는 Holm 보정을 적용한다. 같은 기사나 주제를 공유하는 질문의 의존성은 반영하지 못한다.</p>'
  by={(r['query_id'],r['method']):r for r in rr}
  for key,v in c.items():
   a,b=key.split(' / ')
   for direction in ['wins','losses']:
    for qid in v[direction][:3]:
     x=by[qid,a];y=by[qid,b]
     h+=f'<details><summary>Q{qid}: {esc(label(b))} → {esc(label(a))} ({"개선" if direction=="wins" else "악화"})</summary><p>{esc(x["question"])}</p><p>정답: {esc(x["gold_answer"])}<br>기존 답변: {esc(y["prediction"])}<br>비교 답변: {esc(x["prediction"])}</p>'
     if x['citation']:
      ev=[dict(condition=e['condition'],sentences=[dict(id=i,text=x['valid_ids'].get(i,'존재하지 않는 번호')) for i in e['sentence_ids']]) for e in x['citation']['evidence']]
      h+='<pre>'+esc(json.dumps(ev,ensure_ascii=False,indent=2))+'</pre><p>위 문장은 모델이 제시한 근거이다. 문장 번호 존재 여부와 실제 조건을 뒷받침하는지는 구분해야 한다.</p>'
     h+='</details>'
 if 'top40' in ms:
  ref=ms['top40'];h+='<h3>Top-40 대비 입력 절감과 근거 손실</h3>'+table(['방법','입력 토큰 절감 (%)','모든 근거 보존 차이 (%p)'],[[label(m),fmt(100*(1-d['input_tokens']/ref['input_tokens'])),fmt(100*(d['all_evidence']-ref['all_evidence']))] for m,d in ms.items()])
 return h,s
def main():
 DEST.mkdir(parents=True,exist_ok=True);p=protocol();status=read(O/'pipeline_status.json') if (O/'pipeline_status.json').exists() else {'stage':'prepared'}
 h='''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>입력 구성과 답변 형식 검증</title><style>body{margin:0;background:#172227;color:#edf4f5;font:16px/1.7 system-ui}main{max-width:1220px;margin:auto;padding:36px 24px}h1,h2{line-height:1.4}h2{border-top:1px solid #40545b;margin-top:42px;padding-top:26px}th,b,a{color:#60d9c2}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:12px;border-bottom:1px solid #40545b;white-space:nowrap}.scroll{overflow:auto}details{background:#22353d;margin:12px 0;padding:16px}pre{white-space:pre-wrap;overflow-wrap:anywhere}img{max-width:100%}.note{border-left:4px solid #ffad76;padding:12px 18px;background:#22353d}small{color:#b4c6cc}</style></head><body><main><small>연구 진행 보고</small><h1>문서의 양을 늘리지 않고 답변 정확도를 높일 수 있는가?</h1>'''
 h+=f'<p>진행 상태: {esc(status["stage"])} / 집계 시각: {esc(now())}</p>'
 h+='<p class="note">과거 30질문에서 직접 답변은 13개, 답변과 근거 번호를 함께 출력한 방식은 23개를 맞혔다. 여러 조건이 동시에 바뀐 탐색 결과이므로 개선 원인과 별도 질문에서의 재현 여부를 확인한다.</p>'
 h+='<h2>실험 가설과 비교 방법</h2>'+table(['비교','변경하는 내용','확인할 가설'],[
 ['출력 한도','같은 입력과 지시에서 64 → 640 토큰','기존 출력 잘림이 차이를 만들었는가'],['문장 번호','원문을 유지하고 번호만 추가','문장 경계 표시가 답변에 영향을 주는가'],['JSON 형식','짧은 답을 answer 필드로 제한','형식 준수만으로 EM이 달라지는가'],['질문 조건 지시','답해야 할 대상과 관계를 명시','질문 해석 오류를 줄일 수 있는가'],['기사 정보','원자료의 출처와 발행 시각 제공','매체와 시점 혼동을 줄일 수 있는가'],['키워드 결합','Top-40 내부에서 BM25 순위와 기존 순위 결합 후 10개 선택','질문의 고유명사와 조건에 맞는 자료를 찾는가'],['근거 먼저 출력','같은 한 호출에서 근거, 누락, 답변 순서','최종 답변 전에 사실을 확인하면 달라지는가']])
 h+='<p>기존 30질문은 개발 전용이다. 단순 변경군과 신규 후보군에서 EM, F1, 출력 토큰 순으로 각 하나를 고른다. 선택은 평가 전에 고정한다. 기존 근거 번호 방식은 성적과 무관하게 유지한다. 이전 평가 564질문과 ID가 겹치지 않는 새 200질문을 두 블록으로 평가하며, 첫 100질문의 결과로 설정을 바꾸지 않는다.</p>'
 h+='<p>동일 Llama3.2 3B Q4_K_M과 고정 검색 Top-40을 사용한다. 정답과 지정 근거는 입력 구성이나 문서 선택에 사용하지 않는다. 신규 규칙은 자체 구현이며 ALCE나 Contextual Retrieval 전체 시스템의 재현이 아니다. 기사 메타데이터는 원래 corpus.json에서 가져오고, 발행 시각을 사건 발생 시각과 구분한다. 키워드 재정렬은 새로운 검색을 수행하지 않는다.</p>'
 h+='<p>모든 후보는 한 번의 LLM 호출을 사용한다. BM25 색인 구성은 오프라인 시작 비용으로 별도 기록하며, 질의별 재정렬 비용은 전처리에 포함한다. 고정 Top-5, 10, 20, 40 및 실제 평균 입력 토큰을 양쪽에서 감싸는 고정 k를 비교한다. 문장 번호와 JSON의 비용도 실제 토큰에 포함한다.</p>'
 summaries={};dev=lines(O/'development_calls.jsonl')
 pairs=[('numbered10','top10'),('json10','top10'),('numbered_json10','json10'),('long_limit10','top10'),('task_json10','json10'),('citation10','numbered_json10'),('citation_meta10','citation10'),('citation_rrf10','citation10'),('facts_first10','citation10')]
 body,s=block(dev,'개발 30질문: 변경 요소 분리','development',pairs,len(dev)==30*len(DEV));h+=body;summaries['development']=s
 if (O/'selected.json').exists():
  sel=read(O/'selected.json');h+=f'<p>평가 전에 고정한 단순 변경: <b>{esc(label(sel["simple"]))}</b>. 신규 후보: <b>{esc(label(sel["new"]))}</b>.</p>'
  pairs=[('citation10','top10'),(sel['simple'],'top10'),(sel['new'],'citation10')]
  allrows=[]
  for j in [1,2]:
   rr=lines(O/f'block{j}_calls.jsonl');allrows+=rr
   body,s=block(rr,f'독립 평가 블록 {j}: 100질문',f'block{j}',None,False);h+=body;summaries[f'block{j}']=s
  body,s=block(allrows,'독립 평가 전체: 200질문','evaluation',pairs,status['stage']=='complete');h+=body;summaries['evaluation']=s
 if (O/'evaluation_controls.json').exists():
  c=read(O/'evaluation_controls.json');h+='<details><summary>같은 입력량의 고정 기준선</summary><pre>'+esc(json.dumps(c,ensure_ascii=False,indent=2))+'</pre></details>'
  trend=read(O/'evaluation_trend.json');h+='<details><summary>고정 Top-1~40 토큰과 근거 보존 전체 추세</summary>'+table(['k','평균 토큰','모든 근거 (%)','평균 근거 (%)'],[[k,fmt(float(np.mean([r['rows'][k-1]['input_tokens'] for r in trend])),1),fmt(100*float(np.mean([r['rows'][k-1]['all_evidence'] for r in trend]))),fmt(100*float(np.mean([r['rows'][k-1]['fact_recall'] for r in trend])))] for k in range(1,41)])+'</details>'
 h+='<h2>해석 범위</h2><p>EM 상승만으로 근거를 올바르게 연결했다고 단정하지 않는다. unknown 감소, Yes/No 편향, 답변 형식 개선을 구분하고 실제 근거 문장과 답변을 대조한다. 문장 번호가 유효하다는 사실은 의미상 지지를 보장하지 않는다. 동일한 정답 수라도 개선된 질문과 악화된 질문을 따로 기록한다. 이번 실험은 한 모델과 한 데이터셋에서의 결과이며, 새 200질문도 기존 질문과 기사나 주제를 공유할 수 있다.</p>'
 if (O/'startup.json').exists():h+='<p>오프라인 시작 비용: '+esc(json.dumps(read(O/'startup.json'),ensure_ascii=False))+'</p>'
 h+='<h2>관련 연구</h2><ul>'+''.join(f'<li><a href="{esc(x["url"])}">{esc(x["url"])}</a></li>' for x in p['bibliography'])+'</ul></main></body></html>'
 (DEST/'index.html').write_text(h);save(O/'summary.json',summaries)
if __name__=='__main__':main()
