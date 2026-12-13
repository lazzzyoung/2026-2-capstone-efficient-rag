# 재현 범위와 실행 준비

## 먼저 저장 기록 검토

```sh
python3 scripts/verify_repository.py
python3 scripts/restore_artifacts.py
```

8 MiB 이상 기록은 `artifacts/` 아래 gzip으로 보존합니다. 복원 후 원래 `experiments/...` 경로에서 읽을 수 있습니다. 원본 SHA-256과 크기는 `docs/repository/archives.json`에 있습니다. 기존 파일 내용이 다르면 복원 도구는 덮어쓰지 않고 중단합니다.

`verify_repository.py`는 최초 등록 파일 전체의 해시를 검사합니다. 이 검사가 통과하는 것은 기록이 보존되었다는 의미이며 실험 결과의 과학적 타당성이나 새 환경의 수치 동일성을 보장하지 않습니다.

## 환경 구성

원 실험은 macOS에서 실행했습니다. 생성 모델은 로컬 Ollama의 Llama 3.2 3B 계열이며 버전, digest, temperature, seed, context 및 출력 상한은 각 `protocol.json`을 따릅니다. 동일 태그를 새로 다운로드해도 digest가 다를 수 있습니다. 생성 시간은 하드웨어, 캐시와 전원 상태에 따라 달라집니다.

```sh
uv venv experiments/car/.venv --python python3
uv pip install --python experiments/car/.venv/bin/python -r experiments/car/requirements.lock.txt
# RECOMP를 다시 계산할 때 필요한 추가 의존성
uv pip install --python experiments/car/.venv/bin/python -r experiments/recomp/requirements-lock.txt
# LongLLMLingua는 별도 환경 사용
uv venv experiments/longllmlingua_study/.venv --python python3
uv pip install --python experiments/longllmlingua_study/.venv/bin/python -r experiments/longllmlingua_study/requirements.lock.txt
```

위 명령은 준비 예시이며 새 머신 전체 환경을 검증한 설치 프로그램은 아닙니다. 초기와 후기 실험에서 요구 버전이 다를 수 있으므로 해당 실험의 lock 파일과 실행 기록을 우선합니다. 외부 소스와 모델도 준비해야 합니다.

## 외부 소스와 모델

`THIRD_PARTY.md`에 기록된 저장소를 지정 revision으로 내려받습니다. `recomp/common.py`는 `experiments/recomp-source/run_extractive_compressor.py`의 공식 함수를 읽습니다. LongLLMLingua는 지정한 소스 폴더를 직접 import합니다.

```sh
git clone https://github.com/carriex/recomp.git experiments/recomp-source
git -C experiments/recomp-source checkout 51d4432151efb3275257a9407dc71d1e5ec6634d
git clone https://github.com/microsoft/LLMLingua.git experiments/longllmlingua_study/sources/LLMLingua-5a4c78ae18ab17a98cf997e8259354e546081d64
git -C experiments/longllmlingua_study/sources/LLMLingua-5a4c78ae18ab17a98cf997e8259354e546081d64 checkout 5a4c78ae18ab17a98cf997e8259354e546081d64
```

RECOMP 모델은 `fangyuan/hotpotqa_extractive_compressor` revision `25d11ad98ac802590c903af50d8735049679e8ef`입니다. 코드가 참조하는 로컬 Hugging Face cache에 준비해야 합니다. LongLLMLingua의 CPU 실험은 논문의 LLaMA-2 대신 `openai-community/gpt2` revision `607a30d783dfa663caf39e06633721c8d4cfcd7e`를 사용한 적용 실험입니다. 원 논문 성능 재현이 아닙니다. `download_model.py`는 최신 revision을 조회하는 과거 도구이므로 그대로 실행해 원래 revision이라고 간주하지 않습니다.

`experiments/recomp/cache/sentence_embeddings.npy`는 대형 재생성 캐시로 제외했습니다. 모델과 공식 소스 준비 후 `experiments/recomp/prepare.py`에서 다시 생성할 수 있으나, 재계산 전 기존 데이터와 결과를 별도 보존해야 합니다. 정확한 비교에는 보존된 검색 후보, 질문 목록과 입력 기록을 사용합니다.

Adaptive-RAG는 저자의 과거 답변 replay와 경로 분류 실험입니다. `official/` 및 모델 가중치는 별도로 준비해야 하며 이 저장소의 결과 JSON/NPZ는 포함합니다. 새 MultiHop-RAG 답변 생성과 혼동하지 않습니다.

## 재실행 시 주의할 점

- 원시 기록은 기존 연구의 스냅샷입니다. `done` 표시와 manifest가 존재하므로 기존 launcher가 실행을 건너뛰거나 버전 불일치로 중단할 수 있습니다. 새 실행은 별도 checkout과 결과 디렉터리에서 시작합니다.
- 일부 launcher는 macOS `caffeinate`, `fcntl` 및 로컬 디렉터리 구조를 전제로 합니다. Linux에서는 실행 래퍼를 조정해야 합니다.
- 모델을 자동 재학습하거나 논문 원래 설정을 모두 재현하는 저장소는 아닙니다.
- 최종 보고서와 발표 생성기는 로컬 폰트 및 문서 렌더링 도구에 의존합니다. 전달용 PDF, DOCX, PPTX는 별도 설치 없이 열 수 있도록 포함합니다.
- 생성 모델을 호출하지 않는 분석과 신규 생성 실험을 구분합니다. 이 업로드 과정에서는 기존 실험을 다시 실행하지 않았습니다.

## 원시 결과의 주요 위치

| 단계 | 위치 |
|---|---|
| 고정 검색 후보 | `experiments/car/results/multihop_top40/` |
| 평가 A | `experiments/citation_ablation_20261128/results/` |
| 평가 B | `experiments/generation_factors_20261202/results/` |
| 평가 C | `experiments/generation_transfer_20261204/results/` |
| 후속 검증 | `experiments/final_validation_20261205/results/` |

각 단계의 표본과 시간 제외 기준은 해당 프로토콜과 집계에 기록되어 있습니다. A/B/C 질문 수를 단순히 누적 실행 횟수와 동일시하지 않습니다.
