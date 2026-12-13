from shared import *
import html,shutil
sys.path.insert(0,str(PROJECT/'scripts'))
from build_readable_reports import CSS,table,section
R=FULL/'results';E=lambda x:html.escape(str(x));pct=lambda x:f'{100*x:.2f}%'
def render():
 p=json.loads((FULL/'protocol.json').read_text());st=json.loads((R/'status.json').read_text());done=st['state']=='complete';dest=OUT/'LongLLMLingua';data=dest/'자료';data.mkdir(parents=True,exist_ok=True)
 for src in [FULL/'protocol.json',R/'status.json',R/'timing_summary.json',R/'summary.json',R/'validation.json',R/'per_query.csv']:
  if src.exists():shutil.copy2(src,data/src.name)
 def page(path,title,body):
  refresh='' if done else '<meta http-equiv="refresh" content="60">'
  raw=f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{refresh}<title>{title}</title><style>{CSS}p,li,td,a{{overflow-wrap:anywhere}}figure{{margin:20px 0}}</style></head><body><main>{body}</main></body></html>'
  path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.tmp');tmp.write_text(raw);os.replace(tmp,path)
 title='LongLLMLingua · 전체 공통 평가'
 b='<a class="small" href="../index.html">← 2026.10.22 연구 현황</a><div class="eyebrow">LongLLMLingua · 2026.10.22 · CPU 전체 확장</div><h1>입력 압축의 이득을<br>전체 공통 질문에서 검증한다</h1>'
 names={'prepared':'실행 준비','starting':'실행 시작','timing_running':'반복 시간 측정 중','timing_complete':'반복 시간 측정 완료','quality_running':'전체 품질 평가 중','analyzing':'최종 집계·검증 중','complete':'전체 평가 완료','failed':'실행 중단 · 결과 미확정'}
 b+=f'<div class="box"><b>{names[st["state"]]}</b><p>반복 시간 측정 {st["timing_completed"]:,}/384회 · 품질 평가 {st["quality_completed"]:,}/8,756건</p><p class="small">품질 평가 1건은 질문 하나에 설정 하나를 적용한 결과입니다. 이전 24질문의 96건은 입력·코드 대조 후 재사용합니다. 갱신 {E(st["updated_at"])} (UTC)</p></div>'
 if not done:b+='<p>진행 중 집계를 최종 성능으로 제시하지 않습니다. 2,189질문과 네 설정이 모두 완료되고 검증을 통과한 뒤 최종 표와 그래프를 확정합니다.</p>'
 b+='<nav><a href="#what">기술</a><a href="#paper">논문 결과</a><a href="#environment">실험 조건</a><a href="#hypothesis">수정 가설</a><a href="#timing">반복 시간</a><a href="#results">전체 결과</a><a href="#meaning">적용 판단</a><a href="../공통기준/index.html">공통 기준</a></nav>'
 b+=section('what','1. 어떤 기술인가?','<p>LongLLMLingua는 질문에 중요한 문서를 고르고 배치한 뒤, 문서 내부에서도 덜 필요한 토큰을 삭제합니다. 문서를 통째로 고르는 CAR·TAA-k나 문장을 추출하는 RECOMP보다 더 작은 단위까지 줄입니다. 남길 입력량 목표는 사람이 정하고, 그 안에서 보존할 문서와 토큰을 계산합니다.</p>')
 b+=section('paper','2. 논문에서는 무엇을 확인했나?',table(['논문 MuSiQue · Table 7','입력 토큰','답변 F1'],[['원래 입력','2,427','45.8'],['주 실험 · LLaMA-2-7B-Chat','1,077','51.2'],['GPT-2-small 보조 실험','1,095','48.4']])+'<p>저자는 입력량과 답변 품질을 함께 평가했습니다. 위 표는 논문의 결과입니다. 이번 실행은 GPT-2·MultiHop-RAG·CPU 조건의 적용 실험이며, 논문 주 실험을 그대로 재현하지 않습니다. <a href="https://aclanthology.org/2024.acl-long.91.pdf">원논문</a></p>')
 b+=section('environment','3. 무엇을 고정했나?',table(['항목','이번 조건'],[['평가 질문','MultiHop-RAG 공통 2,189질문 · 질문별 기존 Top-40'],['모델·코드','같은 공식 LongLLMLingua 고정 버전 · GPT-2-small · 별도 재학습 없음'],['입력 목표','원래 문맥의 25% / 50% · 실제 최종 프롬프트 토큰 별도 집계'],['기본 / 수정','context_budget="*2" / "+100" · 이 파라미터만 변경'],['품질 실행','4스레드 CPU · 기존 24질문 결과 재사용 · 나머지 계속 실행'],['시간 실행','기존 공통 시간 표본과 같은 32질문 · 1스레드 · 3회 반복의 질문별 중앙값'],['비교군','고정 Top-1~40 · 주요 5/10/20/40 + 평균 선택 수 및 실제 토큰 대응 k'],['평가','출처가 맞는 지정 근거 원문·부분 토큰 보존·입력량·압축 시간. 답변 생성 없음']])+'<p>기존에 살펴본 점검·평가 28질문과 처음 압축하는 2,161질문을 구분합니다. 전체 풀은 앞선 기술 분석에 사용된 데이터이므로 독립된 새 시험셋이 아닙니다. 이번 확장에서는 모델·비율·수정 파라미터를 다시 조정하지 않습니다.</p>')
 b+=section('hypothesis','4. 무엇을 바꾸고 무엇을 예상했나?',table(['단계','내용'],[['관찰','24질문 예비 평가의 기본 설정에서 토큰 삭제 후 근거 원문 불일치가 발생. 원문 불일치는 오답과 같지 않음.'],['가설','문서를 먼저 적게 고르면 남긴 문서 내부에서 덜 삭제해 근거 손상을 줄일 수 있음.'],['변경','문서 선택 예산만 목표의 2배에서 목표 +100토큰으로 변경.'],['예상 이득','남은 출처의 원문 보존 증가와 압축 계산 감소.'],['예상 위험','문서 선택 단계에서 다른 연결 근거를 제외할 가능성.'],['판정','수정 전후의 대응 차이와, 비슷한 실제 입력량의 고정 방식 대비 이득을 함께 확인.']]))
 timing=json.loads((R/'timing_summary.json').read_text()) if (R/'timing_summary.json').exists() else None
 if timing:
  tt=timing['methods'];b+=section('timing','5. 같은 조건에서 반복 측정한 시간',table(['방법','평균 (초)','p95 (초)'],[[LABEL[n],f'{tt[n]["mean_seconds"]:.3f}',f'{tt[n]["p95_seconds"]:.3f}'] for n,_,_ in METHODS])+'<p>같은 32질문에서 3회씩 실행한 중앙값을 질문별 대표값으로 삼았습니다. 공식 압축 코드를 그대로 측정하며 근거 위치 추적은 제외합니다. 문서 점수·선택·토큰 삭제를 포함하고, 검색·모델 로딩·최종 프롬프트 조립·답변 생성은 제외합니다. 이전 기술과 측정 날짜가 다르며 작업용 Mac의 부하 영향을 받을 수 있습니다.</p>')
 else:b+=section('timing','5. 반복 시간 측정','<p>32질문 × 4설정 × 3회, 총 384회가 모두 끝나면 평균과 p95를 계산합니다. 고정 Top-k도 같은 표본에서 목록 선택 시간을 1,000회 묶음으로 측정합니다. 전체 답변 처리 시간은 아닙니다.</p>')
 if done:
  s=json.loads((R/'summary.json').read_text());f=s['fixed'];m=s['methods'];tt=s['timing']['methods'];controls={5,10,20,40}
  for v in s['controls'].values():controls.update(x for x in v.values() if x is not None)
  rows=[]
  for k in sorted(controls):
   v=f[str(k)];tm=tt['top'+str(k)];rows.append([f'고정 Top-{k}',f'{v["prompt_tokens"]:,.3f}',f'{v["successes"]:,} · {pct(v["all_gold_exact"])}',pct(v['mean_gold_exact_recall']),f'{tm["mean_seconds"]:.6f} / {tm["p95_seconds"]:.6f}'])
  for n,_,_ in METHODS:
   v=m[n];tm=tt[n];rows.append([LABEL[n],f'{v["prompt_tokens"]:,.3f}',f'{v["successes"]:,} · {pct(v["all_gold_exact"])}',pct(v['mean_gold_exact_recall']),f'{tm["mean_seconds"]:.3f} / {tm["p95_seconds"]:.3f}'])
  b+=section('results','6. 전체 질문에서 입력·근거·시간은 어땠나?',table(['방법','평균 입력 토큰','모든 근거 원문 보존','평균 근거 원문 보존','시간 평균 / p95 (초)'],rows)+'<figure><img src="자료/tradeoff.png" alt="동일 전체 질문의 입력량과 근거 원문 보존 비교"></figure><p>고정 방식은 목록 선택 연산, LongLLMLingua는 문서 점수 계산부터 토큰 삭제까지의 추가 처리입니다. 원문 전체가 남아야 성공으로 세므로 단어 삭제에 엄격하며, 의미 보존과 답변 정답률은 이 수치만으로 판단할 수 없습니다.</p>')
  b+=section('distribution','선택 개수와 처리 시간 분포','<figure><img src="자료/counts.png" alt="기본·수정 방식의 문서 선택 수 분포"></figure><figure><img src="자료/timing.png" alt="32질문 반복 시간 평균과 p95"></figure><p>선택 개수는 토큰을 삭제하기 전 문서 수이며, 문서 전체가 최종 입력에 남았다는 뜻이 아닙니다.</p>')
  delta_rows=[]
  for rate in ['25','50']:
   d=s['paired_changes'][rate]
   def dval(k,scale=1):
    x=d[k];return f'{x["change"]*scale:+.3f} ({x["ci95"][0]*scale:+.3f}~{x["ci95"][1]*scale:+.3f})'
   delta_rows.append([rate+'% 목표',dval('prompt_tokens'),dval('all_gold_exact',100),dval('mean_gold_exact_recall',100),dval('gold_token_coverage',100)])
  b+=section('test','7. 예상한 변화가 실제로 나타났나?',table(['수정 − 기본','입력 토큰','모든 근거 원문 (%p)','평균 근거 원문 (%p)','근거 토큰 생존 (%p)'],delta_rows)+'<p>괄호는 질문 유형별 개수를 유지한 대응 재표본 2,000회의 95% 구간입니다. 같은 기사를 공유하는 질문 간 의존성·다른 모델의 변동은 반영하지 않습니다. 원문 보존 변화와 답변 품질 변화는 구분합니다.</p>')
  trade=[];judgments=[]
  for n,_,_ in METHODS:
   v=m[n];c=s['controls'][n];k=c['token_below'];ref=f[str(k)] if k else None
   trade.append([LABEL[n],pct(v['token_saving_vs_top40']),f'{v["successes"]}/{f["40"]["successes"]} · {pct(v["success_retained_vs_top40"])}',f'Top-{c["token_below"]}~{c["token_above"]}',f'{c["count_floor"]}/{c["count_ceil"]} · 반올림 {c["count_nearest"]}'])
   if ref:
    delta=v['successes']-ref['successes'];judgments.append(f'<p><b>{LABEL[n]}:</b> 입력 {v["prompt_tokens"]:,.1f}토큰에서 모든 근거를 {v["successes"]}질문에 보존했습니다. 더 적거나 같은 평균 입력의 Top-{k}는 {ref["prompt_tokens"]:,.1f}토큰·{ref["successes"]}질문으로, 차이는 {delta:+d}질문입니다. 압축 처리 평균 {tt[n]["mean_seconds"]:.2f}초가 필요합니다.</p>')
  b+=section('tradeoff','8. 절감과 근거 손실을 함께 비교하면?',table(['방법','Top-40 대비 토큰 절감','Top-40 성공 중 유지','실제 토큰 대응 k','평균 문서 수 대응 k'],trade)+''.join(judgments)+'<p>이 비교는 현재 표본에서 관찰한 절충이며, 새 서비스의 최적 k나 허용할 품질 손실을 확정하지 않습니다. 같은 토큰의 고정 방식보다 근거가 적다면 압축만으로 선택 품질이 좋아졌다고 할 수 없습니다. 근거가 늘더라도 추가 계산을 포함한 전체 답변 성능은 후속 검증이 필요합니다.</p>')
  ex=[]
  for x in s['examples']:
   for fct in x['changed_facts']:ex.append([str(x['query_id']),x['rate']+'% · '+('회복' if x['direction']=='gain' else '손실'),E(fct['title']),E(fct['fact']),str(fct['before'])+' → '+str(fct['after'])])
  b+=section('examples','9. 실제로 바뀐 근거 사례',table(['질문','설정·변화','출처','지정 근거 원문','보존 여부'],ex) if ex else '<p>모든 근거 보존의 성공 여부가 전환된 질문이 없습니다. 부분 근거의 변화는 질문별 원자료에 기록했습니다.</p>')
  b+=section('meaning','10. 프로젝트 적용 의미','<p>가져올 설계는 문서 선택 예산과 문서 내부 압축 강도를 분리하는 구조입니다. 수정 방식이 남긴 출처를 덜 손상시키더라도 다른 출처를 버릴 수 있으므로 두 단계의 손실을 함께 판단해야 합니다.</p><p>이번 결과는 전체 공통 질문의 근거 보존과 압축 연산 평가입니다. 최종 채택은 같은 답변 모델·프롬프트·출력 길이에서 EM/F1·실제 입력 토큰·전체 시간을 비교한 뒤 결정합니다. 전체 풀에 대한 적용 결과이며 독립된 새 데이터에서의 일반화 검증은 남아 있습니다.</p>')
 else:b+=section('results','6. 전체 결과·가설 검증','<p>전체 평가가 완료되기 전에는 결과를 확정하지 않습니다. 입력량·근거 원문 보존·시간과 실제 회복·손실 사례를 함께 분석할 예정입니다.</p>')+section('meaning','프로젝트 적용 판단','<p>전체 결과 검증 후, 근거 보존과 입력량·추가 처리 시간을 함께 고려해 적용 방향을 정합니다. 최종 답변 성능은 후속 생성 평가에서 확인합니다.</p>')
 b+=section('sources','출처·원자료','<p><a href="https://aclanthology.org/2024.acl-long.91/">원논문</a> · <a href="https://github.com/microsoft/LLMLingua/tree/5a4c78ae18ab17a98cf997e8259354e546081d64">공식 코드 고정 버전</a> · <a href="자료/protocol.json">실행 전 고정 조건</a> · <a href="자료/status.json">실행 상태</a> · <a href="../../2026-10-15/LongLLMLingua/index.html">24질문 예비 실험</a></p>'+('<p><a href="자료/summary.json">전체 집계</a> · <a href="자료/per_query.csv">질문별 결과</a> · <a href="자료/validation.json">검증 기록</a></p>' if done else ''))
 page(dest/'index.html',title,b)
 common='<a href="../index.html">← 연구 현황</a><h1>공통 평가 기준</h1><p>MultiHop-RAG 2,189질문과 기존 검색 Top-40을 고정하고, 입력 토큰·출처별 지정 근거·추가 처리 시간을 비교합니다. CDP는 이번 로컬 평가 데이터가 아닙니다.</p><p>고정 Top-5·10·20·40과 선택량 평균의 내림·올림·반올림 및 실제 토큰을 감싸는 k를 비교합니다. 문서 수·문장 수·토큰 수를 같은 단위로 취급하지 않습니다.</p><p>시간은 기존 공통 32질문에서 CPU 1스레드·3회 중앙값을 기준으로 집계합니다. 측정 날짜·장비 부하·포함 연산을 구분하고, 미측정한 검색·답변 생성 시간을 0으로 간주하지 않습니다.</p><p>압축 후 원문 불일치는 의미 손실·오답을 직접 증명하지 않습니다. 이후 같은 생성 모델로 답변 EM/F1과 전체 시간을 검증합니다. 현재 평가를 통해 검색 누락·선택 누락·토큰 삭제의 영향을 먼저 분리합니다.</p><p>전체 풀은 앞선 실험에서 사용했습니다. 이번에는 예비 실험에서 정한 파라미터를 고정하고 전체로 확장하며, 독립된 새 시험셋으로 주장하지 않습니다. Adaptive-RAG는 검색 경로를 바꾸므로 고정 후보 평가와 분리하며 DPS는 재현 보류 상태입니다.</p>'
 page(OUT/'공통기준/index.html','공통 기준',common)
 page(OUT/'index.html','2026.10.22 연구 진행 현황',f'<div class="eyebrow">2026.10.22</div><h1>RAG 실험 진행 현황</h1><div class="card"><a class="title" href="LongLLMLingua/index.html">LongLLMLingua 전체 확장</a><p>{names[st["state"]]} · 품질 {st["quality_completed"]:,}/8,756건 · 반복 시간 {st["timing_completed"]}/384회</p></div><p><a href="공통기준/index.html">공통 기준</a> · <a href="../2026-10-15/index.html">이전 기법별 보고서</a> · <a href="../2026-10-07/종합비교/index.html">기존 4편의 종합 비교</a></p>')
if __name__=='__main__':render()
