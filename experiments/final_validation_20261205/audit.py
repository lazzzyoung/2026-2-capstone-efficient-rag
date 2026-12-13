"""Reproducible offline evidence pack. No model calls and no writes to prior studies."""
from pathlib import Path
import json,html,collections,sys
H=Path(__file__).resolve().parent;E=H.parent;R=E.parent;O=H/'results'
def read(p):return json.loads(p.read_text())
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2))
def esc(v):return html.escape(str(v))
def lines(p):return [json.loads(x) for x in p.open()]

# Purposive close reading, not a random sample or an estimate of semantic citation accuracy.
REVIEWS=[
 dict(query_id=19,method='top10:evidence',category='최종 답은 맞지만 조건과 근거의 연결은 부정확',
  finding='D2S11은 해당 경기 스트리밍에 구독이 필요하다고 명시한다. 따라서 구독이 필요 없다는 질문의 전제를 반박할 수 있다. 그러나 출력한 condition은 그 반대 주장을 그대로 반복했고, D8S10은 영화 구독 여부를 입증하지 않는다. No의 정답과 조건별 근거 출력의 정확성을 구분해야 한다.',ids=['D2S11','D8S10']),
 dict(query_id=228,method='recomp:short',category='동일한 선택 문장에서 unknown이 No로 변경',
  finding='D1S1은 부상이나 선수 이동으로 배당이 변한다고 명시하고, D2S1은 정보를 수집해 NBA 신인상 배당을 조정한다고 명시한다. 두 문장은 “절대로 조정하지 않는다”는 질문을 반박한다. 기존 방식에도 같은 문장이 있었으므로 자료 추가 효과는 아니다. 부정 조건 확인이 개선 원인 후보이나 모델 내부 판단을 관찰한 것은 아니다.',ids=['D1S1','D2S1']),
 dict(query_id=548,method='top10:evidence',category='답의 내용과 EM 불일치를 구분해야 하는 악화',
  finding='번호 없는 짧은 JSON 방식은 Sportsbooks를 포함하지만 긴 설명과 다른 주체를 덧붙여 EM에서 오답이다. 근거 번호 방식은 Sportsbooks만 출력해 정답이다. 긴 답을 낸 현상은 확인되지만, 이를 근거 추론 실패와 동일하게 해석할 수 없다. 근거 번호 출력도 날씨 환불 등 질문의 모든 조건을 다루지는 않는다.',ids=['D3S10','D4S12','D2S13']),
 dict(query_id=984,method='top10:evidence',category='정답보다 넓은 대상 범위 출력',
  finding='번호 없는 짧은 JSON은 Google LLC and Alphabet Inc.를 답해 Google이라는 정답과 EM이 다르다. 기사에는 모회사 Alphabet도 등장하지만 질문은 단일 회사를 요구한다. 실제 출력 범위 확대를 확인했으며, 이를 단순 별칭 동의어로 자동 정답 처리하지 않는다. 근거 방식의 D4S2는 소송 혐의가 아니라 회사의 반박이다.',ids=['D1S9','D3S1','D3S2','D4S2']),
 dict(query_id=1311,method='recomp:short',category='필요한 두 사실이 남아 있어도 답이 악화',
  finding='Rogers 주가 하락과 Ternan의 소송 반대 입장이 D44S1과 D16S1에 모두 남아 있다. RECOMP 기존 답변 Yes가 수정 후 No로 바뀌었다. 이번 비교는 선택 문장을 유지하므로 새 선택 과정의 근거 삭제로 설명할 수 없다. 추가로 Top-10 근거 방식은 Yes를 맞혔지만 입력에 없는 D11S1과 D11S2를 인용했다.',ids=['D16S1','D44S1']),
 dict(query_id=1263,method='long:short',category='압축문에 관계가 남아 있으나 상대 팀을 답한 악화',
  finding='압축된 입력에 India의 세 번째 우승 가능성, 162점 패배, 2015년 준결승이 모두 남아 있다. LongLLMLingua 기존 답변 India가 수정 후 Australia로 바뀌었다. 주체와 상대 팀의 혼동 가능성을 보여주지만 내부 원인은 확정할 수 없다. 이 사례의 실패를 압축 중 해당 세 사실 삭제로 설명할 수는 없다.',ids=['D1S18','D1S47','D1S51']),
 dict(query_id=815,method='top10:evidence',category='정답을 맞혔으나 기사 간 비교 근거는 불완전',
  finding='D6S5~S7은 별거를 뒷받침한다. 하지만 D8S1~S3은 혼전계약과 결혼 약속이고 D10S1은 마침표뿐이다. 두 날짜의 기사 일치 여부를 출력된 모든 근거가 입증한다고 보기 어렵다. 이번 사례를 성공적인 다중 홉 근거 연결의 확정 증거로 사용하지 않는다.',ids=['D6S5','D6S6','D6S7','D8S2','D10S1','D10S3']),
 dict(query_id=162,method='top10:evidence',category='부정 질문에 대한 답과 출력 조건이 충돌',
  finding='질문은 보도 변화가 없었는지 묻는데, 첫 condition은 보도가 달랐다고 적으면서 answer는 Yes이다. D4S3은 솔직하지 못했다는 해임 설명을 담는다. 날짜 구분에 사용한 D4S1과 D3S1은 지정 날짜를 입증하지 않는다. 번호 없는 짧은 JSON은 No로 정답이지만 근거 출력 방식은 오답이다.',ids=['D4S3','D4S1','D3S1'])
]

def main():
 base=E/'generation_transfer_20261204';rows=lines(base/'results/test_calls.jsonl');idx={(r['query_id'],r['method']):r for r in rows};summary=read(base/'results/summary.json')['test']
 assert len(rows)==2200 and summary['status']=='complete'
 pairs=[('top10:short_noids','top10:direct'),('top10:short','top10:direct'),('top10:evidence','top10:direct'),('recomp:short','recomp:direct'),('long:short','long:direct'),('top10:evidence','top10:short_noids')]
 transitions=[]
 for a,b in pairs:
  aa=[r for r in rows if r['method']==a];wins=[r for r in aa if r['em']>idx[r['query_id'],b]['em']];losses=[r for r in aa if r['em']<idx[r['query_id'],b]['em']]
  unknown=lambda x:x.strip().lower().strip('.')=='unknown'
  transitions.append(dict(changed=a,baseline=b,wins=len(wins),losses=len(losses),win_ids=[r['query_id'] for r in wins],loss_ids=[r['query_id'] for r in losses],wins_from_unknown=sum(unknown(idx[r['query_id'],b]['prediction']) for r in wins),
   same_prediction=sum(r['prediction']==idx[r['query_id'],b]['prediction'] for r in aa),
   by_gold_answer_class={g:dict(n=len(z:=[r for r in aa if ('yes_no' if r['gold_answer'].strip().lower() in ['yes','no'] else 'other')==g]),before_correct=sum(idx[r['query_id'],b]['em'] for r in z),after_correct=sum(r['em'] for r in z)) for g in ['yes_no','other']}))
 reviews=[]
 for note in REVIEWS:
  r=idx[note['query_id'],note['method']];ss=[]
  for sid in note['ids']:
   assert sid in r['valid_ids'],(r['key'],sid);ss.append(dict(id=sid,text=r['valid_ids'][sid]))
  reviews.append(dict(**note,question=r['question'],gold=r['gold_answer'],source_key=r['key'],excerpts=ss,
   outputs={m:dict(answer=idx[r['query_id'],m]['prediction'],em=idx[r['query_id'],m]['em'],raw=idx[r['query_id'],m]['server']['response']) for m in ['top10:direct','top10:short_noids','top10:evidence','recomp:direct','recomp:short','long:direct','long:short']}))
 citation=[]
 for m in ['top10:evidence','recomp:evidence','long:evidence']:
  rr=[r for r in rows if r['method']==m];bad=[];total_refs=0;missing_refs=0
  for r in rr:
   output=json.loads(r['server']['response']);refs=[sid for e in output.get('evidence',[]) for sid in e.get('sentence_ids',[])];invalid=[sid for sid in refs if sid not in r['valid_ids']]
   total_refs+=len(refs);missing_refs+=len(invalid)
   if invalid:bad.append(dict(query_id=r['query_id'],invalid_ids=invalid,em=r['em']))
  citation.append(dict(method=m,n=len(rr),questions_with_nonexistent_ids=len(bad),correct_despite_nonexistent_ids=sum(x['em'] for x in bad),total_reference_occurrences=total_refs,nonexistent_occurrences=missing_refs,cases=bad,
   limitation='Checks ID existence only. Does not establish semantic support or all-condition coverage.'))
 trends=read(base/'results/test_trend.json');trend_means=[]
 for k in range(1,41):
  cells={mode:[v for q in trends for v in q['rows'] if v['k']==k and v['mode']==mode] for mode in ['direct','short','evidence']}
  avg=lambda rr,key:sum(x[key] for x in rr)/len(rr)
  trend_means.append(dict(k=k,tokens={m:avg(v,'input_tokens') for m,v in cells.items()},all_evidence=avg(cells['direct'],'all_evidence'),fact_recall=avg(cells['direct'],'fact_recall'),executable_questions={m:sum(x['executable'] for x in v) for m,v in cells.items()}))
 artifact=dict(cohort='Fresh transfer100 at original execution; reused for final diagnostics',methods=summary['methods'],timing_exclusions=summary['excluded_timing_ids'],paired_prespecified=summary['paired'],transitions=transitions,
  fixed_k_trend=trend_means,token_brackets=read(base/'results/test_plan.json')['brackets'],
  citation_id_audit=citation,case_review=dict(scope='Eight purposively chosen questions; assistant close reading, not independent human adjudication; no population error-rate estimate.',cases=reviews),invalid_outputs=[dict(key=r['key'],gold=r['gold_answer'],raw=r['server']['response'],done_reason=r['server'].get('done_reason')) for r in rows if not r['parse_valid']])
 save(O/'evidence_audit.json',artifact)
 # Save exact reusable prompts and settings by extracting the completed run.
 sys.path.insert(0,str(base));import transfer as t
 spec=dict(model_name=read(base/'protocol.json')['model'],generation=read(base/'protocol.json')['generation'],base=t.f.BASE,condition_checks=t.f.CHECKS,short_output=t.f.ANSWER,answer_schema=t.previous.ANSWER_SCHEMA,
  evidence_prompt=t.previous.prior.CITATION_PROMPT,evidence_schema=t.previous.prior.CITATION_SCHEMA,
  procedure=['Fix retrieved input and document order.','Serialize unnumbered or numbered delivered text according to frozen mode.','Instruct the model to check requested entity, source, date, relationship and yes/no negation using supplied text.','Generate once under answer JSON or answer/evidence/missing JSON schema.','Extract answer for EM/F1; invalid/truncated output is failure. ID existence is a separate diagnostic, not semantic validation.'],
  scope='Prompt-based condition checking, not a separately implemented semantic decomposition algorithm. No new training. Answer field is emitted first; do not claim evidence-first reasoning.',source_settings=read(base/'protocol.json')['source_settings'])
 save(O/'method_specification.json',spec)
 report(artifact,spec)
 print(json.dumps(dict(report=str(R/'output/2026-12-05/답변방식개선_검증정리/index.html'),transitions=transitions,citation_id_audit=[{k:v for k,v in c.items() if k!='cases'} for c in citation]),ensure_ascii=False))

def table(headers,rr):
 return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(x)+'</td>' for x in row)+'</tr>' for row in rr)+'</tbody></table></div>'

def report(a,s):
 ms=a['methods'];body=['<p class="tag">졸업프로젝트 / 추가 검증</p><h1>답변 방식의 개선과 다른 입력 구성으로의 적용</h1>',
 '<p>같은 검색 자료를 사용하면서 질문의 조건을 확인하는 지시와 JSON 출력 형식을 변경했다. 새로 학습한 선택 모델이나 압축 모델의 비교가 아니라, 고정 문서와 선택 또는 압축된 자료에 같은 생성 방식을 적용한 실험이다.</p>',
 '<h2>1. 재현 가능한 변경 범위</h2>',
 '<p>고정 Top-10, RECOMP, LongLLMLingua 각각의 입력 내용과 순서를 유지했다. 기존 방식은 짧은 문자열 답변이며 출력 상한은 64토큰이다. 기본 수정 방식은 전달된 텍스트에 번호를 붙이고 질문에서 요구하는 대상과 조건을 확인하도록 지시하며 answer만 담은 JSON을 생성한다. 출력 상한은 640토큰이다. 번호 제거와 상한 64토큰은 별도 대조 실험으로 구분했다.</p>',
 '<ol><li>질문과 선택된 자료를 입력한다.</li><li>질문이 요구하는 인물, 회사, 날짜, 관계와 Yes/No의 조건을 확인하도록 지시한다.</li><li>자료가 지지하는 짧은 답변을 JSON으로 한 번 출력하게 한다. 지원하지 못하면 unknown을 출력하도록 지시한다.</li><li>answer 값을 추출해 EM/F1을 평가한다. 형식 오류나 출력 잘림은 실패로 처리한다.</li></ol>',
 '<p>위 절차는 프롬프트로 지시한 처리 절차이다. 조건이 실제로 검증됐음을 보장하는 외부 알고리즘은 아니다. 근거 방식도 answer를 먼저 출력하므로 사실을 먼저 추론한 뒤 답했다는 해석은 하지 않는다.</p>',
 '<details><summary>정확한 추가 조건 지시와 JSON 출력 지시</summary><pre>'+esc(s['condition_checks']+'\n'+s['short_output'])+'</pre></details>',
 '<p>RECOMP는 공식 공개 인코더에 기존 동일 기사 중복 제거 설정을 적용했다. LongLLMLingua는 공식 코드에 GPT-2를 사용한 CPU 실행 조건으로, 원 논문의 압축 모델을 그대로 재현한 것은 아니다. 실패했던 정보별 선택 감점이나 두 기법의 결합 설정은 이 비교에 사용하지 않았다.</p>',
 '<h2>2. 동일한 별도 100질문에서의 결과</h2>',
 '<p>이전 864개 사용 또는 예약 질문 ID를 제외한 100질문이다. 비교 34개, 추론 33개, 시간 33개이며 모든 방법이 같은 질문을 받았다. 기사나 주제까지 분리한 평가는 아니다. 정확도는 전체 100개, 시간은 공통 97개를 사용했다.</p>']
 main=['top5:direct','top10:direct','top20:direct','top40:direct','top10:short','top10:short_noids','top10:evidence','recomp:direct','recomp:short','recomp:evidence','long:direct','long:short','long:evidence','top18:short','top19:short','top20:short','top18:evidence','top19:evidence','top20:evidence']
 names={'direct':'기존 답변','short':'조건 확인 JSON + 번호','short_noids':'조건 확인 JSON, 번호 없음','evidence':'답변과 근거 번호','short64':'조건 확인 JSON + 번호, 상한64'}
 label=lambda m:m.split(':')[0]+' / '+names[m.split(':')[1]]
 def rr(keys):
  return [[label(m),f'{int(ms[m]["correct"])}/100',f'{ms[m]["f1"]*100:.2f}',f'{ms[m]["input_tokens"]:,.2f}',f'{ms[m]["total_seconds"]:.2f}',f'{ms[m]["total_seconds_p95"]:.2f}',f'{ms[m]["all_evidence"]*100:.1f}%',f'{ms[m]["fact_recall"]*100:.2f}%'] for m in keys]
 body.append(table(['방식','정답 EM','F1 (%)','입력 토큰','평균 초','p95 초','모든 근거 보존','평균 근거 보존'],rr(main)))
 body+=['<p class="note">원문 선택 또는 압축 비용, 입력 구성 및 생성 시간을 포함했다. 생성 모델 로딩은 생성 시간에 포함한다. 최초 검색, 오프라인 분할과 문장 벡터화는 측정하지 않았다. 압축기와 인코더 초기 로딩은 별도이며 위 평균에 포함하지 않는다. 원문 근거 보존은 정답률과 다른 지표다.</p>',
 '<p><strong>RECOMP는 35→61개, LongLLMLingua는 42→65개로 증가했다.</strong> 그러나 같은 생성 지시를 적용한 비슷한 토큰 수의 고정 방식보다 선택 또는 압축이 우수하다는 결과는 별개이다. 예를 들어 LongLLMLingua 수정 방식은 65개이고 Top-19 수정 방식도 65개이나, 처리 시간은 각각 약 57.41초와 26.08초다.</p>',
 '<p>번호 없는 짧은 JSON은 66개, 근거 번호 방식은 68개다. 같은 정답 개수에 가까워도 성공한 질문은 다르며, 두 방법 간 개선 14개와 악화 12개가 있었다. 번호 제거 자체가 보편적으로 우수하다는 결론은 내리지 않는다.</p>']
 body.append(table(['사전 지정 비교','차이 (%p)','95% 구간 (%p)','개선 / 악화','Holm 보정 p'],[[k,f'{v["delta_pp"]:.1f}',f'{v["ci95_pp"][0]:.1f} ~ {v["ci95_pp"][1]:.1f}',f'{len(v["wins"])} / {len(v["losses"])}',f'{v["holm_p"]:.6g}'] for k,v in a['paired_prespecified'].items()]))
 body.append('<p>질문 유형별 대응 bootstrap 4,000회로 차이의 구간을 추정했다. p값은 대응 McNemar 검정 후 사전 지정한 여섯 비교에 Holm 보정을 적용했다. 이 표는 해당 질문 표본의 불확실성을 다루며 다른 모델이나 데이터셋으로의 일반화를 보장하지 않는다.</p>')
 body+=['<h2>3. 개선과 악화의 구성</h2>',table(['변경 설정','기준','개선','악화','기존 unknown에서 개선'],[[x['changed'],x['baseline'],x['wins'],x['losses'],x['wins_from_unknown']] for x in a['transitions']]),
 '<p><strong>번호 없는 Top-10 JSON의 개선 37개 중 33개는 기존 unknown에서 정답으로 바뀌었다.</strong> Yes/No 61질문의 정답은 5→38개, 그 외 39질문은 27→28개였다. 전체 개선이 모든 질문 종류에 고르게 나타난 것은 아니다. Yes 31개와 No 30개이므로 한 답만 반복해도 얻을 수 있는 점수와 구분할 필요가 있다.</p>',
 table(['변경 설정','Yes/No 정답 전 → 후 (61개)','그 외 정답 전 → 후 (39개)'],[[x['changed'],f'{int(x["by_gold_answer_class"]["yes_no"]["before_correct"])} → {int(x["by_gold_answer_class"]["yes_no"]["after_correct"])}',f'{int(x["by_gold_answer_class"]["other"]["before_correct"])} → {int(x["by_gold_answer_class"]["other"]["after_correct"])}'] for x in a['transitions'][:5]]),
 '<p>변경은 지시, 형식, 번호 등 여러 요소를 포함한다. 이 결과 전체를 특정 문장 하나의 인과 효과로 해석하지 않는다. 별도의 요인 실험에서도 조건 지시와 근거 출력의 효과가 함께 사용하는 방식에 따라 달랐다. 실제 개선은 과도한 답변 보류 감소, 대상과 부정 조건 확인, 출력 형식 준수 등으로 나누어 검토한다.</p>',
 '<h3>토큰 수가 달라진 이유</h3>',table(['Top-10 설정','평균 입력 토큰','평균 실제 출력 토큰'],[[label(m),f'{ms[m]["input_tokens"]:.2f}',f'{ms[m]["output_tokens"]:.2f}'] for m in ['top10:direct','top10:short_noids','top10:short','top10:evidence']]),
 f'<p>기존 답변에서 번호 없는 JSON으로 바꿀 때 본문을 유지한 채 지시와 템플릿 변경으로 평균 {ms["top10:short_noids"]["input_tokens"]-ms["top10:direct"]["input_tokens"]:.2f}토큰이 증가했다. 같은 JSON 지시에 문장 번호를 붙이면 평균 {ms["top10:short"]["input_tokens"]-ms["top10:short_noids"]["input_tokens"]:.2f}토큰이 더 든다. 번호가 있는 짧은 JSON에서 근거 방식으로 바꾸면 지시 변경으로 평균 {ms["top10:evidence"]["input_tokens"]-ms["top10:short"]["input_tokens"]:.2f}토큰이 증가한다. 이는 실제 토크나이저의 전체 프롬프트 차이이며 경계 토큰화도 포함한다. 출력 상한 640은 실제로 640토큰을 생성했다는 의미가 아니다. API 스키마는 기록된 prompt_eval_count에 포함되지 않는다.</p>',
 '<h2>4. 실제 입력과 출력의 사례 점검</h2><p>아래 8질문은 개선과 악화 원인을 살펴보기 위해 의도적으로 선정해 실행 기록을 대조한 사례이다. 독립 평가자의 판정이나 전체 의미적 근거 정확도 추정치가 아니다.</p>']
 for c in a['case_review']['cases']:
  body+=['<article><h3>질문 '+str(c['query_id'])+' — '+esc(c['category'])+'</h3><p>'+esc(c['question'])+'</p><p>정답: <strong>'+esc(c['gold'])+'</strong></p>',table(['설정','출력','EM'],[[m,v['answer'],int(v['em'])] for m,v in c['outputs'].items()]),'<p>'+esc(c['finding'])+'</p>','<details><summary>대조한 실제 문장 ('+esc(c['method'])+')</summary>'+''.join('<blockquote><b>'+esc(x['id'])+'</b><br>'+esc(x['text'])+'</blockquote>' for x in c['excerpts'])+'</details></article>']
 body+=['<h2>5. 근거 번호의 유효성</h2>',table(['방식','없는 번호를 출력한 질문','그중 EM 정답'],[[c['method'],c['questions_with_nonexistent_ids'],int(c['correct_despite_nonexistent_ids'])] for c in a['citation_id_audit']]),'<p>번호 존재 여부만 자동 확인한 결과다. 존재하는 번호도 질문 조건을 지지하지 않을 수 있다. 따라서 정답률 개선을 근거의 정확성이나 다중 홉 추론의 완전한 검증으로 표현하지 않는다.</p>',
 '<h2>6. 최종 설정 점검</h2>']
 status=read(O/'summary.json') if (O/'summary.json').exists() else read(O/'progress.json') if (O/'progress.json').exists() else {}
 body+=['<p>동일한 평가 100질문을 다시 사용해 번호 없는 JSON의 출력 상한 640 대 64를 비교하고, 문서를 제거한 대조군을 실행한다. 이는 결과를 확인한 뒤 수행하는 진단이며 새로운 독립 평가가 아니다.</p><p>문서 없는 대조군에서 맞혔다고 반드시 문서를 사용하지 않았다는 뜻은 아니다. 사전 지식, 질문의 단서와 답변 경향을 점검하는 보조 자료다. 문서 없이 틀렸다는 사실만으로 올바른 근거 활용을 증명할 수도 없다.</p>',
 '<p>실행 상태: '+esc(str(status.get('completed_calls',0)))+'/300 호출. 보고서 생성 시점의 기록이며 미완료 결과는 확정 결론에 사용하지 않는다.</p>']
 if status.get('complete'):
  body.append(table(['설정','정답','입력 토큰','평균 생성 초','p95 생성 초'],[[m,v['correct'],f'{v["input_tokens"]:.2f}',f'{v["generation_mean"]:.2f}',f'{v["generation_p95"]:.2f}'] for m,v in status['methods'].items()]))
  body.append('<p>이번 점검의 시간은 캐시된 프롬프트를 사용한 생성 시간만 측정했다. 앞 표의 전체 입력 준비 및 생성 시간과 직접 비교하지 않는다.</p>')
 body+=['<h2>7. 현재 결과가 뒷받침하는 범위</h2><p>하나의 생성 모델과 MultiHop-RAG 환경에서, 질문 조건과 출력 형식을 변경한 답변 방식의 개선이 고정 문서뿐 아니라 RECOMP와 LongLLMLingua 입력에서도 관찰됐다. 더 나은 선택 또는 압축 알고리즘을 개발했다는 주장과는 구분한다. 다른 생성 모델, 다른 데이터셋, 기사 단위 분리와 독립적인 근거 정확도 평가는 남아 있다.</p>',
 '<details><summary>전체 고정 기준선과 처리 비용</summary>',table(['방식','정답 EM','F1 (%)','입력 토큰','평균 초','p95 초','모든 근거 보존','평균 근거 보존'],rr(sorted(ms))),table(['방식','선택 평균 초','선택 p95 초','전처리 평균 초','전처리 p95 초'],[[m]+[f'{ms[m][k]:.4f}' for k in ['selector_seconds','selector_seconds_p95','prep_seconds','prep_seconds_p95']] for m in sorted(ms)]),'</details>',
 '<details><summary>고정 Top-1~40의 입력량과 근거 보존 추이</summary><p>이 표는 입력 구성과 근거 보존을 계산한 결과다. 모든 k에서 답변을 생성한 것은 아니다. 질문마다 문서 길이가 달라 같은 k도 입력 토큰 수가 다르며, 16,384 문맥 한도를 넘는 가상 입력은 실제 생성에 사용하지 않았다.</p>',table(['k','기존 답변 입력','JSON+번호 입력','근거 출력 입력','모든 근거 보존','평균 근거 보존','실행 가능 질문 기존/JSON/근거'],[[x['k']]+[f'{x["tokens"][m]:,.2f}' for m in ['direct','short','evidence']]+[f'{x["all_evidence"]*100:.1f}%',f'{x["fact_recall"]*100:.2f}%',' / '.join(str(x['executable_questions'][m]) for m in ['direct','short','evidence'])] for x in a['fixed_k_trend']]),'</details>',
 '<p class="note">출처: generation_transfer_20261204의 고정 protocol, test_calls 2,200건, test_trend, summary 및 본 점검의 evidence_audit.json. 평가 질문과 사례의 정답은 실행 이후 분석에만 사용했다.</p>']
 path=R/'output/2026-12-05/답변방식개선_검증정리/index.html';path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>답변 방식 개선 검증</title><style>body{background:#172226;color:#eef4f4;font-family:system-ui,sans-serif;line-height:1.75;margin:0}main{max-width:1180px;margin:auto;padding:42px 28px}h1{font-size:34px}h2{margin-top:48px;color:#65dac2}h3{color:#65dac2}.tag{color:#65dac2}strong{color:#ffaf79}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:10px;border-bottom:1px solid #43575f;text-align:left;min-width:70px}th{color:#65dac2}article{background:#203239;padding:24px;margin:24px 0;border-radius:12px}pre{white-space:pre-wrap;overflow-wrap:anywhere}blockquote{border-left:3px solid #65dac2;padding-left:18px}.note{color:#b4c3c9}summary{cursor:pointer;color:#65dac2}details{margin:18px 0}</style><main>'+''.join(body)+'</main></html>')

if __name__=='__main__':main()
