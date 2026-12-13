"""Summarize completed smoke calls, without inferring method superiority."""
from pathlib import Path
import json,statistics,html,sys,math
H=Path(__file__).parent;R=H.parents[1];O=H/'results';OUT=R/'output/2026-10-29/LLM예비평가';OUT.mkdir(exist_ok=True)
read=lambda p:[json.loads(l) for l in Path(p).open()]
esc=lambda x:html.escape(str(x),quote=True)
LABEL={'top5':'고정 Top-5','top10':'고정 Top-10','top19':'고정 Top-19','top20':'고정 Top-20','top40':'고정 Top-40','recomp_budget5746':'RECOMP · 중복 허용','dedup_budget5746':'RECOMP · 동일 기사 중복 제거'}
METHODS=['top5','top10','top19','top20','top40','recomp_budget5746','dedup_budget5746']
def main():
 cfg=json.loads((H/'protocol.json').read_text());rows=read(O/'answers.jsonl');pre=json.loads((O/'preprocessing.json').read_text());trend=json.loads((O/'fixed_trend.json').read_text());run=json.loads((O/'run_manifest.json').read_text())
 assert len(rows)==cfg['requests']==14 and len({r['request_sha256'] for r in rows})==14
 assert all(r['valid'] and r['token_count_match'] for r in rows)
 assert all(r['server'].get('prompt_eval_cached_count')==0 for r in rows),'Model reload did not clear prompt cache'
 result={'scope':'2 development questions, 14 execution checks; not efficacy estimates','n_questions':2,'n_requests':14,'all_token_counts_match':True,'methods':{},'run':run}
 median=statistics.median;mean=statistics.mean
 for m in METHODS:
  rs=[r for r in rows if r['method']==m];ps=[p for p in pre if p['method']==m]
  times=[median(p['online_preprocess_ms'] for p in ps if p['query_id']==qid) for qid in cfg['query_ids']]
  select=[median(p['selection_ms'] for p in ps if p['query_id']==qid) for qid in cfg['query_ids']]
  stages={k:mean(median(p[k] for p in ps if p['query_id']==qid) for qid in cfg['query_ids']) if all(p[k] is not None for p in ps) else None for k in ['candidate_assembly_ms','query_encoding_ms','scoring_sort_ms','selection_ms','final_prompt_ms']}
  server={k:mean(r['server'][k]/1e9 for r in rs) for k in ['load_duration','prompt_eval_duration','eval_duration','total_duration']}
  p95=lambda a:sorted(a)[0]*.05+sorted(a)[-1]*.95
  result['methods'][m]=dict(n=2,em_count=sum(r['em'] for r in rs),mean_f1=mean(r['f1'] for r in rs),mean_input_tokens=mean(r['server']['prompt_eval_count'] for r in rs),mean_output_tokens=mean(r['server']['eval_count'] for r in rs),all_gold_count=sum(r['all_evidence'] for r in rs),mean_fact_recall=mean(r['fact_recall'] for r in rs),online_preprocess_ms=mean(times),online_preprocess_p95_ms=p95(times),selection_mean_ms=mean(select),selection_p95_ms=p95(select),preprocessing_stages_ms=stages,client_wall_seconds=mean(r['client_wall_seconds'] for r in rs),server_seconds=server)
 summary=result['methods'];base=summary['top40']
 for m,a in summary.items():
  a['token_saving_vs_top40']=1-a['mean_input_tokens']/base['mean_input_tokens'];a['gold_count_difference_vs_top40']=a['all_gold_count']-base['all_gold_count'];a['measured_components_sum_seconds']=a['client_wall_seconds']+a['online_preprocess_ms']/1000
 (O/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 for fn in ['summary.json','preprocessing.json','parity.json','fixed_trend.json','preflight.json','run_manifest.json','completed.json','evaluation_readiness.json']:(OUT/fn).write_bytes((O/fn).read_bytes())
 (OUT/'protocol.json').write_bytes((H/'protocol.json').read_bytes());(OUT/'answers.jsonl').write_bytes((O/'answers.jsonl').read_bytes())
 # Reuse report palette, keeping source data and presentation independent.
 prev=(R/'output/2026-10-29/RECOMP/index.html').read_text();css=prev.split('<style>')[1].split('</style>')[0]
 css+=' .chart{width:100%;height:auto}.barrow{display:grid;grid-template-columns:200px 1fr 90px;gap:10px;align-items:center;margin:14px 0}.bars{display:flex;height:28px;background:#263a43}.legend span{display:inline-block;margin-right:16px}.dot{display:inline-block;width:12px;height:12px;margin-right:5px}.mono{font-variant-numeric:tabular-nums}@media(max-width:700px){.barrow{grid-template-columns:125px 1fr 65px;font-size:12px}}'
 body='<nav><a href="../index.html">분석 목록</a><a href="../RECOMP/index.html">RECOMP 실제 중복 사례</a><a href="../../2026-10-23/공통기준/index.html">공통 기준</a></nav><p class="kicker">2026.10.29 · 개발용 실행 점검</p><h1>LLM 답변 생성과 전처리 비용 측정</h1><p class="lead">개발용 2질문에서 7설정, 총 14회 답변을 생성했습니다.</p><div class="box"><b>이 시험으로 확인한 것</b><p>저장된 검색 결과로 입력을 만들고, 로컬 모델의 답변·토큰·시간을 기록하는 실행 경로를 점검했습니다. 14회 모두 예상 입력 토큰 수와 서버 처리량이 일치했고 출력 길이 제한에 걸리지 않았습니다. 표본이 두 질문뿐이므로 기법의 성능 우열을 판단할 수 없습니다.</p></div>'
 body+='<section><h2>실험 조건</h2><div class="scroll"><table><tr><th>항목</th><th>조건</th></tr>'
 for k,v in [('질문','기존 개발용 질문 #0·#922. 공통 평가용 24질문과 겹치지 않음. 이 두 질문은 과거 압축 실험에서 사용한 질문이며 새로운 평가 표본이 아님.'),('검색','기존 MultiHop-RAG 검색 Top-40을 그대로 사용. 이번 실행에서 검색을 다시 수행하지 않음.'),('생성 모델','설치된 Llama 3.2 Instruct 3B, Q4_K_M, Ollama '+run['version'].get('version','')),('실행 장치','RECOMP 전처리는 CPU 4스레드. 답변 생성은 로컬 Ollama 사용; 실행 기록에서 모델 크기와 GPU 메모리 배치 크기가 동일하게 보고됨. 기존 CPU 압축 시간과 같은 실행 장치로 간주하지 않음.'),('입력·출력','문맥 16,384토큰, 출력 최대 64토큰, temperature=0, seed=20261029. 동일 질문 지시문과 대화 형식.'),('RECOMP','공식 공개 추출 모델의 저장 문장 벡터 사용. 질문 인코딩·문장 점수·정렬은 재실행했으며 기존 순위·선택 결과와 일치.'),('선택 조건','기존 5,746 o200k 토큰 한도 유지. Llama 토큰 한도가 아니므로 실제 입력량은 별도로 계산. 동일 기사·동일 문자열 제거 전후 비교.'),('고정 비교','Top-5·10·20·40 및 실제 Llama 입력량을 사이에 두는 Top-19·20. 문장 수를 검색 조각 수와 동일시하지 않음.'),('시간','전처리는 질문·방법별 3회 측정 중앙값. 답변 생성은 각 1회. 매 호출 모델 재로딩으로 프롬프트 캐시 제거; 로딩 비용 별도 표시.')]:body+=f'<tr><td>{k}</td><td>{v}</td></tr>'
 body+='</table></div></section><section><h2>입력·근거·답변을 함께 본 결과</h2><p>근거 보존은 지정 근거가 입력에 남았는지, EM/F1은 실제 생성 답변이 정답과 맞는지를 측정합니다. 두 지표는 같은 뜻이 아닙니다.</p><div class="scroll"><table><tr><th>방법</th><th>실제 평균 입력 토큰</th><th>Top-40 대비 절감</th><th>모든 근거 보존</th><th>평균 근거 보존</th><th>답변 EM</th><th>답변 F1</th></tr>'
 for m in METHODS:
  a=summary[m];body+=f'<tr><td>{LABEL[m]}</td><td>{a["mean_input_tokens"]:,.1f}</td><td>{a["token_saving_vs_top40"]:.1%}</td><td>{a["all_gold_count"]}/2</td><td>{a["mean_fact_recall"]:.1%}</td><td>{int(a["em_count"])}/2</td><td>{a["mean_f1"]*100:.1f}</td></tr>'
 body+='</table></div><div class="box"><b>두 질문에서의 관찰</b><p>Top-5와 RECOMP 두 설정은 각각 2/2 정답, Top-10·19·20·40은 각각 1/2 정답이었습니다. 모든 지정 근거를 남긴 질문은 전 설정에서 0/2였습니다. 정답과 일치하는 답을 냈다는 사실만으로 필요한 근거가 충분했다거나 해당 기법이 더 좋다고 판단할 수 없습니다. 내부 지식의 영향이나 일부 근거만으로 답한 가능성은 이번 실험에서 구분하지 않았습니다.</p></div><p class="small">EM은 정규화 후 정확히 같은 답인지, F1은 정답과 생성 답변의 단어가 얼마나 겹치는지 평가합니다. yes/no/noanswer의 불일치는 F1=0으로 처리합니다. 원 데이터셋 저장 정답을 사용하며 unknown을 정답에 맞춰 바꾸지 않습니다. 원 논문의 답변 점수를 재현한 결과가 아닙니다.</p>'
 # Whole fixed-k evidence trend and RECOMP points: two-query descriptive diagnostic.
 w,h=900,330;x0,y0=65,270;maxx=13000
 xy=lambda x,y:(x0+x/maxx*800,y0-y*210)
 points=[]
 for k in range(1,41):
  rr=[r for r in trend if r['k']==k];points.append(xy(mean(r['prompt_tokens_llama'] for r in rr),mean(r['fact_recall'] for r in rr)))
 svg=f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="입력 토큰과 두 질문의 근거 보존 비교"><rect width="900" height="330" fill="#172126"/>'
 for val in [0,.5,1]:
  y=xy(0,val)[1];svg+=f'<line x1="65" x2="865" y1="{y}" y2="{y}" stroke="#40535c"/><text x="5" y="{y+5}" fill="#c5d0d4" font-size="15">{val*100:.0f}%</text>'
 svg+='<polyline points="'+' '.join(f'{x:.1f},{y:.1f}' for x,y in points)+'" fill="none" stroke="#a9bac4" stroke-width="3"/>'
 for k in [5,10,20,40]:
  x,y=points[k-1];svg+=f'<circle cx="{x}" cy="{y}" r="5" fill="#fff"/><text x="{x-22}" y="{y-13}" fill="#fff" font-size="15">Top-{k}</text>'
 for m,color,dy in [('recomp_budget5746','#65dbc4',28),('dedup_budget5746','#ffad77',50)]:
  a=summary[m];x,y=xy(a['mean_input_tokens'],a['mean_fact_recall']);svg+=f'<circle cx="{x}" cy="{y}" r="7" fill="{color}"/><text x="{x+12}" y="{y+dy}" fill="{color}" font-size="15">{LABEL[m]}</text>'
 svg+='<text x="335" y="320" fill="#c5d0d4" font-size="16">평균 Llama 입력 토큰 →</text><text x="65" y="25" fill="#c5d0d4" font-size="16">평균 지정 근거 보존 비율 · n=2</text></svg>'
 body+=svg+'<p class="small">고정 Top-1~40의 전체 경향입니다. 두 질문의 관찰값이므로 계단 모양이나 같은 점에 겹치는 현상에서 일반적인 성능 경향을 추론하지 않습니다. Top-19·20은 이번 표본의 입력 토큰 비교 기준입니다.</p></section>'
 body+='<section><h2>LLM 입력을 준비하는 데 걸린 시간</h2><p>문장 벡터와 분할된 문장을 미리 저장해 둔 조건입니다. 아래 비용은 검색 결과가 준비된 뒤부터 최종 입력 문자열을 만들기까지의 온라인 처리입니다.</p><div class="scroll"><table><tr><th>방법</th><th>후보 구성 ms</th><th>질문 인코딩 ms</th><th>점수·정렬 ms</th><th>선택 ms</th><th>최종 입력 구성 ms</th><th>전처리 합계 ms</th></tr>'
 for m in METHODS:
  a=summary[m];st=a['preprocessing_stages_ms'];vals=[st[k] for k in ['candidate_assembly_ms','query_encoding_ms','scoring_sort_ms','selection_ms','final_prompt_ms']];body+='<tr><td>'+LABEL[m]+'</td>'+''.join('<td>해당 없음</td>' if v is None else f'<td>{v:.3f}</td>' for v in vals)+f'<td>{a["online_preprocess_ms"]:.3f}</td></tr>'
 body+='</table></div><p class="small">RECOMP의 ‘선택’에는 중복 검사와 토큰 한도에 맞추기 위한 임시 입력 구성·토큰 계산이 포함됩니다. ‘최종 입력 구성’은 확정 문장으로 최종 문자열을 만드는 시간입니다. 측정용 토큰 검증·근거 채점·파일 저장은 제외했습니다.</p><details><summary>평균·p95와 미측정 비용</summary><div class="scroll"><table><tr><th>방법</th><th>선택 평균 / p95 ms</th><th>전처리 평균 / p95 ms</th></tr>'
 for m in METHODS:
  a=summary[m];body+=f'<tr><td>{LABEL[m]}</td><td>{a["selection_mean_ms"]:.3f} / {a["selection_p95_ms"]:.3f}</td><td>{a["online_preprocess_ms"]:.3f} / {a["online_preprocess_p95_ms"]:.3f}</td></tr>'
 body+='</table></div><p>p95는 두 질문의 중앙값에서 계산한 선형 보간값입니다. 표본이 적어 안정적인 지연 지표가 아니며 본 평가에서 재측정이 필요합니다. 검색 시간은 미측정입니다. 문장 분할 시간도 이번 실행에서 측정하지 않았습니다.</p><p>기존 전체 코퍼스의 고유 문장 53,972개를 CPU로 벡터화한 기록은 415.036초입니다. 과거의 일회성 준비 비용이며 위 온라인 시간에 섞지 않았습니다. 벡터 캐시가 없는 새 기사 처리 비용과 같은 뜻도 아닙니다.</p></details></section>'
 body+='<section><h2>입력 읽기와 답변 생성 비용</h2><p>평균 시간(초). 모델 로딩·입력 처리·출력 생성을 분리했습니다. 서버 내부 세부 시간의 합과 클라이언트 대기 시간은 기타 처리 비용 때문에 정확히 같지 않을 수 있습니다.</p><div class="scroll"><table><tr><th>방법</th><th>모델 로딩</th><th>입력 처리</th><th>답변 생성</th><th>실제 호출 대기</th><th>평균 출력 토큰</th><th>전처리+호출 합산</th></tr>'
 for m in METHODS:
  a=summary[m];t=a['server_seconds'];body+=f'<tr><td>{LABEL[m]}</td><td>{t["load_duration"]:.3f}</td><td>{t["prompt_eval_duration"]:.3f}</td><td>{t["eval_duration"]:.3f}</td><td>{a["client_wall_seconds"]:.3f}</td><td>{a["mean_output_tokens"]:.1f}</td><td>{a["measured_components_sum_seconds"]:.3f}</td></tr>'
 body+='</table></div><p class="legend"><span><i class="dot" style="background:#ffad77"></i>모델 로딩</span><span><i class="dot" style="background:#65dbc4"></i>입력 처리</span><span><i class="dot" style="background:#b2bdf4"></i>답변 생성</span></p>'
 mx=max(sum(a['server_seconds'][k] for k in ['load_duration','prompt_eval_duration','eval_duration']) for a in summary.values())
 for m in METHODS:
  t=summary[m]['server_seconds'];total=sum(t[k] for k in ['load_duration','prompt_eval_duration','eval_duration']);body+=f'<div class="barrow"><span>{LABEL[m]}</span><div class="bars">'+''.join(f'<span style="width:{100*t[k]/mx:.2f}%;background:{c}"></span>' for k,c in [('load_duration','#ffad77'),('prompt_eval_duration','#65dbc4'),('eval_duration','#b2bdf4')])+f'</div><span>{total:.2f}초</span></div>'
 body+='<p>RECOMP가 줄인 입력 처리 시간과 추가 전처리 시간을 함께 확인할 수 있습니다. 다만 두 질문·생성 1회씩의 실행으로 전체 처리 효율의 개선을 확정할 수는 없습니다. 전처리+호출 합산은 별도로 측정한 두 구간을 더한 값입니다. 검색을 포함한 실제 전체 응답 시간은 아직 측정하지 않았습니다.</p><p class="small">시간·토큰 필드는 <a href="https://docs.ollama.com/api/usage">Ollama 공식 사용량 정의</a>를 따릅니다. 서버가 보고한 ns를 초로 변환했습니다. 프롬프트 캐시 사용 토큰은 모든 요청에서 0이었습니다.</p></section>'
 body+='<section><h2>질문별 실제 답변</h2>'
 for qid in cfg['query_ids']:
  rs=[r for r in rows if r['query_id']==qid];q=rs[0];body+=f'<details><summary>질문 #{qid} · {esc(q["question_type"])}</summary><p>{esc(q["question"])}</p><p><b>저장 정답: {esc(q["gold_answer"])}</b></p><div class="scroll"><table><tr><th>방법</th><th>실제 생성 답변</th><th>입력 토큰</th><th>모든 근거 보존</th><th>EM / F1</th></tr>'
  for m in METHODS:
   r=next(a for a in rs if a['method']==m);body+=f'<tr><td>{LABEL[m]}</td><td>{esc(r["prediction"])}</td><td>{r["server"]["prompt_eval_count"]}</td><td>{"예" if r["all_evidence"] else "아니오"}</td><td>{r["em"]:.0f} / {r["f1"]:.3f}</td></tr>'
  body+='</table></div></details>'
 body+='</section><section><h2>다음 평가 범위</h2><p>공통 평가용 24질문에서 같은 모델·지시문·생성 조건을 고정하고 고정 개수 방식과 각 기법의 대표 설정을 비교할 수 있는 실행 조건을 확인했습니다. 평가용 24질문의 Top-40 입력 길이는 최대 12,690토큰으로 현재 문맥 한도에 들어갑니다. 이 24질문에서는 입력 길이만 확인했으며, 현재 답변 생성 결과는 두 개발 질문에 한정됩니다. CAR·TAA-k·LongLLMLingua의 답변 평가는 이번 시험에 포함하지 않았습니다. Adaptive-RAG는 반복 검색을 포함하는 별도 실행 경로가 필요합니다.</p><p>전처리 비용과 답변 품질을 함께 평가한 뒤, 동일 기사 중복 제거를 넘어 문장 끝 구두점과 반복 안내문을 다루는 규칙을 각각 검증할 수 있습니다. 이번 시험에서 새로운 규칙은 적용하지 않았습니다.</p></section><section><h2>실행 기록</h2><p><a href="protocol.json">실험 조건</a> · <a href="summary.json">집계·시간 분해</a> · <a href="answers.jsonl">질문별 답변·서버 측정값</a> · <a href="preprocessing.json">전처리 반복 측정</a> · <a href="parity.json">기존 선택 결과 대조</a></p><p class="small">Llama 입력 계산은 설치된 GGUF 어휘와 <a href="https://github.com/meta-llama/llama3/blob/main/llama/tokenizer.py">Meta의 Llama 3 토크나이저 규칙</a>에 기반합니다. 서버의 자동 시작 토큰 1개를 포함해 실제 처리량과 대조했습니다. 모델 식별값·입력 해시는 실행 기록에 보존했습니다.</p></section>'
 (OUT/'index.html').write_text('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LLM 예비평가와 전처리 비용</title><style>'+css+'</style><main>'+body+'</main></html>')
 print(json.dumps(result['methods'],ensure_ascii=False,indent=2))
if __name__=='__main__':main()
