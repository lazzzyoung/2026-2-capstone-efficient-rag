"""Shared audience-facing quality/cost comparison for fixed Top-40 studies."""
import json,shutil
LABELS={'car_raw':'CAR 기본 구현','car_normalized':'순위 정규화 CAR','taak_official':'TAA-k 원래 방식','taak_wide':'검사 범위를 넓힌 TAA-k'}
def render(root,out,paper,table):
 src=root/'experiments/tradeoff';s=json.loads((src/'results/summary.json').read_text());m=s['methods'];dest=out/paper/'트레이드오프';dest.mkdir(exist_ok=True)
 for name in ['summary.json','timing.json',f'{paper}_tradeoff.png',f'{paper}_tradeoff.svg']:shutil.copy2(src/'results'/name,dest/name)
 shutil.copy2(src/'protocol.json',dest/'protocol.json')
 selected=['car_raw','car_normalized'] if paper=='CAR' else ['taak_official','taak_wide']
 ks=sorted(set([40,20,10,5]+[s['comparisons'][x]['matched_k'] for x in selected]),reverse=True)
 rows=[]
 for name in [f'top{k}' for k in ks]+selected:
  z=m[name];lat=lambda x:'&lt;0.01' if x<.01 else f'{x:.2f}'
  rows.append([LABELS.get(name,name.replace('top','고정 Top-')),f'{z["chunks"]:.3f}',f'{z["prompt_tokens"]:,.3f}',f'{z["all_evidence_count"]}개 · {z["all_evidence"]*100:.2f}%',f'{z["fact_recall"]*100:.2f}%',lat(z['mean_ms'])+' / '+lat(z['p95_ms'])])
 body='<p><b>전체를 줄였다는 사실과, 같은 비용에서 더 잘 골랐다는 사실을 따로 판단합니다.</b></p>'+table(['방법','평균 문서 수','평균 입력 토큰','모든 근거 보존','평균 근거 보존','선택 시간 평균 / p95 (ms)'],rows)
 body+='<p class="small">품질·토큰: 같은 2,189질문. 시간: 동일한 32질문, 같은 CPU·수치 연산 1스레드에서 방법별 3회 측정 후 질문별 중앙값의 평균/p95. 고정 방식은 짧은 실행을 1,000번 묶어 측정했습니다. 이미 정렬된 후보에서 고르는 시간이며 검색·입력 조립·LLM 생성은 제외했습니다. 고정 방식의 시간이 0이라는 뜻은 아닙니다. 이 표의 시간은 수정 실험 시간과 별도로 측정한 공통 조건의 비교 결과입니다.</p>'
 body+='<h3>① Top-40보다 무엇을 아끼고, 무엇을 잃었나?</h3>'
 rows=[]
 for name in [f'top{k}' for k in ks]+selected:
  z=m[name];rows.append([LABELS.get(name,name.replace('top','고정 Top-')),f'{z["token_saving_vs_top40"]*100:.2f}%',f'{z["lost_successes_vs_top40"]}개 · {z["evidence_loss_pp_vs_top40"]:.2f}%p',f'{z["all_evidence_count"]}/869 · {z["successes_retained_vs_top40"]*100:.2f}%'])
 body+=table(['방법','입력 토큰 절감','모든 근거 보존 감소','Top-40 성공 중 유지한 비율'],rows)
 body+='<p>마지막 열의 분모는 전체 2,189개가 아니라 <b>Top-40에서 모든 근거가 있었던 869개</b>입니다. 예를 들어 이 비율 60%는 “정답률 60%”가 아니라, 처음 확보한 성공 가능 질문의 약 60%를 유지했다는 뜻입니다. 선택기는 Top-40에 없던 근거를 복구하지 못합니다.</p>'
 body+='<h3>② 평균 선택량과 비슷한 고정 방식보다 유리한가?</h3>'
 rows=[]
 for name in selected:
  c=s['comparisons'][name];rows.append([LABELS[name],f'Top-{c["matched_k"]}',f'{c["token_delta"]:+.3f} ({c["token_delta_pct"]:+.3f}%)',f'{c["quality_delta_count"]:+d}개 · {c["quality_delta_pp"]:+.2f}%p',f'{c["paired_ci95_pp"][0]:+.2f} ~ {c["paired_ci95_pp"][1]:+.2f}%p',f'{c["mean_time_delta_ms"]:+.2f}ms'])
 body+=table(['변화하는 방식','평균 개수 기준','입력 토큰 차이','모든 근거 보존 차이','차이의 95% 구간','추가 선택 시간'],rows)
 body+='<p>차이는 모두 변화하는 방식 − 고정 방식입니다. 토큰·시간 차이는 음수, 근거 보존 차이는 양수일수록 유리합니다. 구간은 같은 질문끼리 대응시킨 10,000회 재표본 계산이며, 이미 살펴본 데이터의 불확실성 점검입니다. 새 데이터 검증이나 실용적 중요성을 대신하지 않습니다.</p>'
 for name in selected:
  z=m[name];c=s['comparisons'][name];lo,hi=c['token_bracket'];body+=f'<p class="small">{LABELS[name]}: 평균 개수 {z["chunks"]:.3f} → Top-{c["matched_k"]}. 내림/올림은 {c["mean_floor"]}/{c["mean_ceil"]}, 실제 토큰을 사이에 두는 기준은 Top-{lo} ({m[f"top{lo}"]["prompt_tokens"]:,.1f}토큰·{m[f"top{lo}"]["all_evidence"]*100:.2f}%)와 Top-{hi} ({m[f"top{hi}"]["prompt_tokens"]:,.1f}토큰·{m[f"top{hi}"]["all_evidence"]*100:.2f}%)입니다. 평균에 맞춘 k는 이번 데이터에서 관찰한 진단 기준이지, 별도 검증 없이 서비스 최적값으로 확정한 값이 아닙니다.</p>'
 body+=f'<figure style="margin:25px 0"><img src="트레이드오프/{paper}_tradeoff.png" alt="입력 토큰과 모든 근거 보존율의 교환 관계: 고정 Top1부터40까지의 실측 곡선과 수정 전후 방법"><figcaption class="small">왼쪽 위일수록 적은 토큰으로 많은 근거를 보존합니다. 회색 선은 측정한 고정 k 점들을 연결한 안내선이며, 점 사이를 별도 실행한 결과는 아닙니다. </figcaption></figure>'
 body+='<h3>③ 많이 줄일 때와 조금 줄일 때의 경향</h3>'+table(['고정 개수 확대','추가 평균 토큰','추가 성공 질문','1,000토큰 추가당 근거 보존 증가'],[[f'Top-{r["low"]} → Top-{r["high"]}',f'{r["extra_tokens"]:,.1f}',f'{r["extra_successes"]}개',f'{r["quality_gain_pp_per_1000_tokens"]:.2f}%p'] for r in s['fixed_trend']])+'<p>이번 데이터에서는 고정 개수를 늘릴수록 근거 보존은 올라가지만, 추가 1,000토큰당 증가량은 5.14 → 3.89 → 2.78%p로 줄었습니다. 그렇다고 뒤쪽 근거가 불필요한 것은 아닙니다. 어느 지점에서 멈출지는 허용할 근거 손실과 입력 예산에 달려 있습니다.</p>'
 body+='<h3>④ 합당한 절충인지 판단하는 기준</h3><p>보편적인 점수 하나로 토큰·근거·시간을 임의 합산하지 않습니다. <b>요구하는 품질을 먼저 정하고, 그 품질을 만족하는 방법 중 입력량과 선택 시간을 비교</b>합니다. 아래는 기준을 이해하기 위한 시나리오이며, 프로젝트의 합격 기준으로 확정한 값은 아닙니다.</p>'+table(['Top-40 성공 중 유지 목표','필요한 성공 질문','이를 만족하는 최소 고정 k','평균 토큰','적응형 방식 중 목표 충족'],[[f'{r["target"]*100:.0f}%',str(r['required_successes']),f'Top-{r["minimum_fixed_k"]}',f'{r["fixed_tokens"]:,.1f}',', '.join(LABELS[x] for x in r['adaptive_qualifies'] if x in selected) or '없음'] for r in s['quality_scenarios']])
 if paper=='CAR':
  conclusion='기본 CAR는 Top-40 대비 약 절반의 입력으로 성공 가능 질문의 60.18%를 유지하는 절충안입니다. 다만 고정 Top-20이 사실상 같은 토큰과 같은 성공 수를 더 적은 선택 계산으로 얻습니다. 정규화 CAR는 약 60%의 토큰을 줄이지만 성공 가능 질문은 48.56%만 유지합니다. Top-16보다 토큰은 0.25% 적고 성공 질문은 13개 적어, 이번 자료에서는 정규화를 추가할 이점이 뚜렷하지 않습니다. 비슷한 비용의 고정 방식 대비 이점은 확인되지 않았습니다.'
 else:
  conclusion='원래 TAA-k는 Top-40 대비 약 75%의 입력을 줄이는 강한 절충안이지만 성공 가능 질문은 29.57% 유지합니다. 비슷한 입력의 Top-10보다 성공 질문이 24개 적고 선택 계산도 더 듭니다. 확대 버전은 약 절반의 입력으로 60.76%를 유지해 원래보다 근거를 되찾았습니다. 그러나 Top-20보다 평균 23.37토큰과 선택 계산을 더 쓰면서 얻은 성공 증가는 5개이며 차이의 구간도 0을 포함합니다. 현재는 추가 계산을 감수할 뚜렷한 이득을 확인하지 못했습니다.'
 body+='<div class="box"><b>이번 조건에서의 판단</b><p>'+conclusion+'</p></div><p>LLM 답변 정답률·전체 응답 시간·실제 API 비용은 아직 측정하지 않았습니다. 고정된 검색 순서에서 문서를 더 남기면 지정 근거는 줄지 않지만, 실제 답변 품질이 반드시 높아지는 것은 아닙니다.</p><p class="small"><a href="트레이드오프/summary.json">비교 수치·기준선 전체</a> · <a href="트레이드오프/timing.json">동일 표본 시간 측정</a> · <a href="트레이드오프/protocol.json">여섯 기술 공통 비교 규칙</a></p>'
 return body
