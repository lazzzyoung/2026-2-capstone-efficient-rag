# 외부 코드와 자료

이 프로젝트의 독립 구현과 외부 코드 및 사전 학습 모델을 구분합니다. 외부 자료의 권리는 해당 저자와 원 출처에 있으며 이 저장소 전체에 임의의 오픈소스 라이선스를 부여하지 않습니다.

| 자료 | 사용 범위와 버전 |
|---|---|
| CAR | 논문 알고리즘 독립 구현. 논문 고유 데이터와 성능 전체를 재현한 것이 아님 |
| TAA-k | 로컬 구현과 저자 코드 대조. `experiments/taak/sources/official/provenance.json`의 URL 및 파일 해시 |
| RECOMP | https://github.com/carriex/recomp commit `51d4432151efb3275257a9407dc71d1e5ec6634d`와 공식 HotpotQA 추출 모델 |
| LongLLMLingua | https://github.com/microsoft/LLMLingua commit `5a4c78ae18ab17a98cf997e8259354e546081d64`; CPU 실행용 GPT-2 대체 모델 |
| Adaptive-RAG | https://github.com/starsuzi/Adaptive-RAG commit `0c88670af8707667eb5c1163151bb5ce61b14acb`; 저장 답변 replay, 로컬 분류기 실험 |
| MultiHop-RAG | https://github.com/yixuantt/MultiHop-RAG checkout `c1c1287aa60a94acf9c4d20c891c9cd611a0f6e8`; 데이터 revision `71ac0d0bd1f951d2d6b70311f7d2ae404e1ffa82` |
| HotpotQA | 초기 CAR 예비 실험. 데이터 revision은 `experiments/car/data/manifest.json` |
| MiniLM | `sentence-transformers/all-MiniLM-L6-v2`; manifest에 encoder revision 기록 |
| Llama 3.2 | 로컬 Ollama 답변 생성. 실제 digest와 호출 설정은 각 protocol 및 runtime 기록 |
| DPS | 조사 기록만 포함. 학습 모델과 논문 일치 실행 절차를 확보하지 못해 재현 보류 |

외부 소스 전체 checkout과 다운로드 가중치는 업로드하지 않습니다. 보존한 공식 소스 발췌 및 메타데이터는 원래 경로의 라이선스와 출처 파일을 함께 확인합니다. 데이터셋의 기사 내용과 질문은 연구 입력 및 출력 기록에 포함될 수 있으므로 공개 전환 시 원 데이터 이용 조건을 다시 확인해야 합니다. 현재 저장소는 비공개 연구 보관용입니다.
