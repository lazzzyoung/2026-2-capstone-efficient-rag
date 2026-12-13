# CAR: 오늘 실행할 공개 데이터 예비 실험

논문 Algorithm 1을 독립 구현했다. 공식 코드 재현이나 원 논문의 성능 재현이 아니다. 생성 API 없이 문서 선택·근거 보존·토큰을 측정할 수 있다.

## 실행 순서

프로젝트 루트에서 실행한다. 이미 만들어진 `.venv`, 데이터와 점수 캐시가 있으면 설치·prepare를 반복할 필요 없다.

```sh
cd /Users/kangtaeyeong/Desktop/grade-project
uv venv experiments/car/.venv --python python3
uv pip install --python experiments/car/.venv/bin/python -r experiments/car/requirements.lock.txt
experiments/car/.venv/bin/python experiments/car/prepare.py
experiments/car/.venv/bin/python -m unittest discover -s experiments/car -p 'test_*.py' -v
experiments/car/.venv/bin/python experiments/car/run.py --split pilot
experiments/car/.venv/bin/python experiments/car/run.py --split evaluation
```

`prepare.py`는 인터넷이 필요하다. 공개 HotpotQA validation 및 MiniLM을 내려받고 CPU로 임베딩한다. 다시 실행하면 현재 Hub revision을 조회하므로 **이번 실행의 정확한 재분석은 저장된 data와 scores를 그대로 사용**한다. revision과 샘플 SHA256은 `data/manifest.json`에 있다. 모델 최대 길이를 넘는 문단은 임베딩 단계에서 잘리며, LLM 프롬프트에는 전체 문단이 들어간다.

## 코드 읽는 순서

1. `car.py`: `select`의 거리 정규화 → silhouette로 군집 수 선택 → `boundary_cut`의 절단점 계산.
2. `test_car.py`: 인덱스가 하나 밀리는 오류, 부호·동점·상수 거리·근거 평가 검증.
3. `prepare.py`: 데이터 분할, 임베딩 모델, 원본 후보 10개 안에서의 순위 계산.
4. `run.py`: 기준선, 토큰, 근거 지표, 선택 시간, 질의별 결과.
5. `generate.py`: 선택 결과를 같은 생성기에 넣고 답변 EM/F1 및 실제 usage 기록.

## 실험 설정과 해석

- HotpotQA distractor validation에서 seed 20260920, 유형 비율을 맞춰 조정용 100개와 평가용 200개를 분리. pilot 30개는 조정용의 앞 30개다. 후보가 10개보다 적은 사례도 그대로 포함하며 Top-k는 `min(k, 실제 후보 수)`를 사용한다. 이번 300개 중 296개는 10문단, 2개는 2문단, 1개는 3문단, 1개는 9문단이다.
- 검색 점수: `sentence-transformers/all-MiniLM-L6-v2`, CPU, cosine similarity. 이전 계획의 Contriever 대신 로컬 당일 실행을 위해 선택했다. 모델 선택의 효과와 CAR 효과를 분리하려면 다음 실험에서 임베더를 바꿔 반복한다.
- 거리 `1-cosine`, 오름차순. 정답·supporting facts는 검색/선택 함수에 넣지 않는다.
- CAR 주 설정: 원문 Algorithm 1 그대로 `(정규화 거리, 1-based 순위)`, KMeans, k=2..5, random_state=42, n_init=10. 모든 질문에 동일한 grid를 쓰고 silhouette 최대 설정을 고른다.
- 민감도: 순위도 [0,1] 정규화. 결과를 보고 더 좋은 버전으로 주 설정을 교체하지 않는다.
- 절단 점수 `경계 gap / 최대 경계 gap + 경계의 1-based 순위 / N`. 해당 경계 바로 앞까지 보존한다. `+`를 `-`로 바꾸면 다른 방법이다.
- 군집화 불가능·모든 거리 같음·경계 gap=0이면 모두 보존하는 예외 정책. 동률이면 앞 경계. 원문에 명확하지 않은 부분에 추가한 정책이다.
- 근거 문장 보존율: 금표준 supporting facts 중 남은 문장 비율. 문단 전체를 남기므로 제목 포함 여부로 계산한다.
- 전체 근거 보존 성공률: 그 질문의 gold 문단들이 **모두** 남았는지. 답변 정확도가 아니다.
- prompt_tokens: 제목·구분자·질문·지시문을 포함한 문자열의 `o200k_base` 토큰. API 메시지 포장 및 실제 청구 usage는 제외.
- selection_ms: 단일 CPU 스레드 제한, 워밍업 후 질의당 3회 중앙값. 임베딩·LLM·네트워크가 제외된 선택 함수 시간이며 서비스 응답 시간이 아니다.
- Top-1..10을 모두 기록해 적응형이 같은 비용의 고정 k보다 유리한지 확인한다. 주요 표는 Top-2/5/10이다.

## 답변 생성까지 이어가기

추천 고정 모델은 `gpt-4.1-mini-2025-04-14`. 짧은 정답 비교, temperature=0, max_output_tokens=64, 4개 방법을 동일 조건으로 실행한다. temperature=0도 완전한 결정성을 보장하지 않는다. 공식 [모델 안내](https://developers.openai.com/api/docs/models/gpt-4.1-mini), [Responses 사용법](https://developers.openai.com/api/docs/guides/text).

아래 첫 명령은 유료 호출 없이 요청 수·예상 비용만 출력한다.

```sh
experiments/car/.venv/bin/python experiments/car/generate.py --split pilot
```

API 키는 채팅/코드에 쓰지 않고 현재 터미널 환경변수로 설정한다. zsh에서 다음은 키 입력을 화면에 표시하지 않는다.

```sh
read -s 'OPENAI_API_KEY?OpenAI API key: '
export OPENAI_API_KEY
experiments/car/.venv/bin/python experiments/car/generate.py --split pilot --execute
experiments/car/.venv/bin/python experiments/car/generate.py --split evaluation --execute
unset OPENAI_API_KEY
```

pilot은 30질문×4방법=120요청, evaluation은 200×4=800요청이다. 실행 중 실패하면 이미 완료한 요청을 `answers.jsonl`에서 읽어 이어간다. 자동 재시도는 하지 않는다. 네트워크 오류 후 재실행 시 서버에서 이미 처리된 마지막 요청은 중복 청구 가능성이 있다. 모델·프롬프트가 달라지면 요청 해시가 달라져 새로 실행한다. 생성 결과가 짧게 끊겼는지는 `incomplete`를 확인한다. EM/F1은 HotpotQA식 소문자·구두점·관사 정규화와 yes/no 예외를 적용한다.

## 오늘 확인할 체크포인트

1. 논문 설명을 읽고 ‘LLM 이전에 후보 개수를 결정한다’를 본인 말로 설명한다 (20분).
2. `car.py`와 테스트를 읽고 gap 점수, +순위 항, cutoff를 손으로 따라간다 (30분).
3. pilot 결과를 보고 질문별 cutoff·잃어버린 gold 문단을 확인한다 (20분).
4. 잠금 평가 200개 결과에서 절감량과 근거 손실을 함께 해석한다 (20분).
5. API 키 설정 후 pilot 답변 생성을 실행하고, 정상 작동하면 평가 200개를 실행한다 (API 속도에 따라 변동).
6. 교수님 보고문에 답변 EM/F1은 실제 실행 결과만 추가한다. 현재 미실행이면 미실행이라고 말한다.

SERAPH는 이 작은 CAR 선택 실험에 필수적이지 않다. 추후 큰 임베더·RECOMP·로컬 생성 모델을 비교할 때 배정 GPU를 사용한다. GPU 배정·접속은 아직 하지 않았다.

## MultiHop-RAG 실제 검색 Top-40 확장

`multihop_top40.py`는 공개 MultiHop-RAG 코퍼스에서 실제 검색 후보 40개를 만든 뒤, 동일 후보에 `Top-16`, `Top-40`, CAR를 적용한다. 검색으로 gold 근거가 Top-40에 들어오지 못한 실패와, Top-40에는 있었지만 CAR가 잘라낸 실패를 따로 기록한다.

```sh
# 공개 데이터는 experiments/car/multihop_data/에 있어야 한다.
experiments/car/.venv/bin/python -m unittest discover -s experiments/car -p 'test_*.py' -v
experiments/car/.venv/bin/python experiments/car/multihop_top40.py --phase all

# CAR가 사실상 고정 k가 아니었는지 확인하는 고정 Top-20 기준선
experiments/car/.venv/bin/python experiments/car/multihop_top40.py --phase fixed-top20
```

이번 실행은 MiniLM CPU 검색, `o200k_base` 256토큰 청크와 32토큰 overlap을 사용한다. 원 논문의 CDP 서비스·임베더·청커를 재현한 것은 아니다. 생성 API를 호출하지 않으므로 여기의 gold 근거 보존은 EM/F1이나 답변 품질이 아니다. 전수 실행 결과와 한계는 프로젝트 루트의 `CAR_MultiHopRAG_Top40_실험결과_2026-09-22.md`를 본다.
