# RECOMP 정보별 문장 선택 실험

사용자 승인 범위: 기존200 진단, 개발30에서 A/B/C 비교, 규칙 고정 후 별도100 평가. LongLLMLingua 결합·추가 검색은 실행하지 않습니다.

- `protocol.json`: 답변 생성 전 고정한 표본, 점수식, 통제 조건, 개발 선택 규칙.
- `common.py`: 로컬 Ollama API·토크나이저·데이터·근거 평가.
- `study.py`: 질문만 이용한 정보 요구 생성 → 공식 RECOMP 인코더 점수 → A/B/C 선택 → 답변 평가.
- `ordering()`: B/C의 선택 우선순위. `prepare_inputs()`는 선택 후 모두 원 질문 점수순으로 직렬화합니다.
- A는 기존5746 o200k 예산의 동일 기사·동일 문장 중복 제거 방식. B/C는 각 질문의 A 실제 Llama 입력 토큰을 넘지 않습니다. 문장 경계로 생긴 미사용 토큰을 보고합니다.
- 정보 요구 수2~4, B 원 질문/정보 점수 비중0.5/0.5. C는 정보 요구별 누적 배정 수의 제곱근으로 정보 점수를 나눕니다. 실제 정보 충족을 판정한 것은 아닙니다.
- 기사·주제는 개발/평가 사이에 겹칠 수 있습니다. 질문ID 분리이며 독립 주제 평가로 부르지 않습니다.
- 생성 입력에는 정답·정답 근거를 넣지 않습니다. 답변 평가와 근거 분석에만 정답 정보를 사용합니다.

## 실행과 상태

```sh
experiments/car/.venv/bin/python experiments/recomp_aspects_20261118/status.py
experiments/car/.venv/bin/python experiments/recomp_aspects_20261118/launch.py
```

중단은 이 폴더에 `STOP` 파일을 만들면 현재 요청 완료 후 적용됩니다. 실행 중 코드/프로토콜을 수정하면 다음 단계에서 중단됩니다. 기존 실험 파일은 덮어쓰지 않습니다.

## 결과

- `results/historical_audit.json`: 기존200의 검색 누락·선택 손실·근거 보존 상태. 원인 확정이 아닌 진단.
- `results/dev_decomposition_v1_pre_answer.jsonl`: 최초 개발 분해 점검 기록. 단어 목록·항목 수 오류를 발견해 **답변 평가 전에** 예시/JSON schema를 보강했습니다. 프로토콜v1도 보존합니다.
- `results/dev_decomposition.jsonl`, `test_decomposition.jsonl`: 최종 정보 요구 및 원본 모델 출력·호출 비용.
- `results/*_inputs.jsonl`: 실제 프롬프트·선택 문장ID·토큰·전처리 시간.
- `results/*_answers.jsonl`: 독립 프롬프트별 모델 원 응답과 시간.
- `results/*_logical.json`: 방법별 결과. 완전히 같은 프롬프트만 생성 결과를 공유합니다.
- `results/frozen_choice.json`: 개발 EM → F1 → 전처리 시간 순으로 B/C 중 선택. 개발에서 A보다 나빠도 최선 수정안의 별도 평가 결과를 그대로 보고합니다.
- `results/test_fixed_trend.jsonl`: 고정Top1~40 전체 입력량·근거 보존.
- `../../../output/2026-11-18/RECOMP정보별선택/index.html`: 교수님용 진행/결과 보고서. 단계 완료 시 갱신됩니다.

모든 시간은 동일 질문의 새 실행에서 측정합니다. 정보 분해 시간도 수정안 전처리에 부과합니다. 최초 검색·오프라인 문장 벡터화는 재사용하므로 미측정이며, 전처리+생성 구간 합계를 전체 RAG 실측 지연으로 부르지 않습니다.
