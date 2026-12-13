import json,shutil

def render_counts(root,out,table,section):
 src=root/'experiments/recomp_count_study';dest=out/'RECOMP/문장수실험';dest.mkdir(exist_ok=True)
 for p in (src/'results').iterdir():shutil.copy2(p,dest/p.name)
 shutil.copy2(src/'protocol.json',dest/'protocol.json')
 s=json.loads((src/'results/summary.json').read_text());m=s['methods'];rows=[]
 for k in [2,4,8,16,32,53,64,108,128]:
  a=m[f'raw_s{k}'];b=m[f'dedup_s{k}']
  rows.append([f'{k}문장',f'{a["prompt_tokens"]:,.1f} → {b["prompt_tokens"]:,.1f}',f'{a["all_evidence_count"]} → {b["all_evidence_count"]}개',f'{a["all_evidence"]*100:.2f} → {b["all_evidence"]*100:.2f}%'])
 body='<p>동일한 Top-40의 점수순 문장에서 정한 개수만큼 선택했습니다. <b>이 실험은 토큰 상한이 없습니다.</b> 표의 화살표는 중복 허용 → 중복 제거입니다. 53·108문장은 기존 예산 실험의 평균 선택량을 반올림한 대조 조건입니다.</p>'+'<details><summary>문장 수별 전체 수치</summary>'+table(['고정 문장 수','실제 평균 입력 토큰','모든 근거를 남긴 질문','모든 근거 보존 비율'],rows)+'</details>'
 body+='<img src="문장수실험/count_tradeoff.png" alt="토큰 상한 없이 문장 수를 늘린 RECOMP와 고정 문서 선택의 실제 입력량 및 근거 보존">'
 body+='<img src="시각화/count_gains.png" alt="고정 문장 수별 중복 제거 후 성공 질문 증가량과 비율 차이의 95퍼센트 구간"><p>왼쪽은 새로 모든 근거를 남긴 질문 수입니다. 오른쪽은 그 차이의 불확실성으로, 가로선이 0에 닿는 조건은 뚜렷한 개선으로 단정하기 어렵습니다. 이미 분석한 동일 데이터에서 여러 조건을 비교한 탐색 결과이며, 구간은 조건별 계산값으로 다중 비교 보정은 하지 않았습니다.</p>'
 body+='<p><b>문장 수가 같은 이유:</b> 반복 문장을 뺀 뒤 다음 순위 문장으로 채워 목표 개수를 유지하기 때문입니다. 108문장에서는 모두 108개를 전달하면서 성공 질문이 468 → 469개로 바뀌었습니다. 차이는 +0.046%p이며 질문 재표집 95% 구간은 0.000~0.137%p입니다. 큰 개선이라고 볼 근거는 부족합니다.</p><p>53문장에서는 245 → 253개(+8개), 128문장에서는 538 → 542개(+4개)였습니다. 문장을 더 많이 남기면 근거 보존과 입력량이 함께 늘었습니다. 128문장 중복 제거는 약 6,755토큰을 쓰므로, 약 5,746토큰을 쓰는 Top-20보다 성공 수가 많다는 사실만으로 선택 효율이 더 좋다고 할 수 없습니다.</p><p>기존 토큰 상한 실험은 일정한 비용 안에서의 비교입니다. 그 조건에서는 대체 문장이 길면 최종 문장 수가 오히려 줄 수 있습니다. 문장 수 고정 실험과 별도로 해석합니다.</p><p class="small"><a href="문장수실험/per_query.csv">질문별 결과</a> · <a href="문장수실험/summary.json">집계·차이의 통계 구간</a> · <a href="문장수실험/validation.json">기존 결과 대조 검증</a></p>'
 t=json.loads((src/'results/timing.json').read_text())['summary']
 body+=f'<p>108문장 조건의 선택·압축 연산은 중복 허용 평균 {t["raw_s108"]["mean_ms"]:.2f}ms → 중복 제거 {t["dedup_s108"]["mean_ms"]:.2f}ms였습니다. 같은 32질문·3회 반복·CPU 1스레드, 문장 벡터 캐시를 사용했습니다. 질문 인코딩·점수·정렬·중복 제거·선택을 포함하고 검색·최종 입력 조립·답변 생성은 제외합니다. <a href="문장수실험/timing.json">시간 원자료</a></p>'
 return section('sentence-count','토큰 상한 없이, 문장을 더 남겼을 때의 변화',body)
