# 실험 순서와 커밋 내역

각 행은 등록 시점에 보존된 실험 스냅샷입니다. 기간은 연구 자료의 실험 식별 기간이며 Git 커밋 날짜와 구분합니다. 초기 커밋부터 단계별 실행 가능성을 보장하는 과거 개발 이력이 아닙니다. 전체 분석은 최신 커밋에서 확인합니다.

| 실험 기간 | 내용 | 커밋 |
|---|---|---|
| 2026-09-20~22 | CAR 독립 구현과 MultiHop-RAG 고정 Top-40 검색 | [d59a246426](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/d59a2464268ffa082b30501e6ad4c4954a573df5) |
| 2026-10-06 | CAR 순위 정규화와 선택량 및 근거 보존 비교 | [43aaef7b5c](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/43aaef7b5c5f8283d8f1f041cf9dcce28d222bac) |
| 2026-10-06 | TAA-k 구현과 공식 코드 대조 | [5b20d097ad](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/5b20d097ad462af471d77996c1db81687a845085) |
| 2026-10-06 | TAA-k 절단 후보 범위 확대 | [80caa4017f](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/80caa4017fa9e777d62235bda72c732c71be2a3c) |
| 2026-10-06 | RECOMP 공식 추출 모델을 공통 검색 후보에 적용 | [b0b5209249](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/b0b5209249ab2206debbb6ebbf28d23d8781ce52) |
| 2026-10-07 | 동일 기사 동일 문장 중복 제거 비교 | [8d13e52e88](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/8d13e52e8830baf1b8d756f098078e4d940a67ef) |
| 2026-10-07 | RECOMP 문장 수와 토큰 예산 비교 | [fd03ed781e](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/fd03ed781e646c4cc97ca9e0cc3b635388b20a55) |
| 2026-10-07 | Adaptive-RAG 경로 분류와 저자 저장 답변 재평가 | [ddae54dedd](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/ddae54dedd3309f2ff2167840cb7d04d2d53510b) |
| 2026-10-07 | 고정 기준선과 품질 및 비용 공동 비교 | [00546a3158](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/00546a3158c1a6200c0d4d49be65bcb4552a3c3e) |
| 2026-10-15 | DPS 공개 모델 조사와 재현 보류 기록 | [db82b09d2f](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/db82b09d2f44a5c4e2df2dfdccbf60d190a9fb34) |
| 2026-10-15 | CPU 소규모 압축 실험과 문서 예산 변경 | [9fda6b0274](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/9fda6b02748cce337821d1b76d1d4a6ae7bfca8a) |
| 2026-10-22 | LongLLMLingua 공통 질문 반복 시간 측정 | [054e54e75f](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/054e54e75fefe55a21c3e391e94a65039fabf541) |
| 2026-10-29 | 로컬 LLM 답변 평가 예비 실행 | [978644707d](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/978644707d15e530870a7ad987e59600123421ec) |
| 2026-10-29 | 공통 24질문 답변과 전처리 비용 평가 | [580f1b677d](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/580f1b677dd324e7f81e23293297139fdc9d07f4) |
| 2026-10-29 | RECOMP 중복 실제 사례 분석 | [24df3c46cb](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/24df3c46cbaa3d82cc023f502e1ae3273f0c2073) |
| 2026-11-03 | 공통 평가를 100질문으로 확대 | [99145c7c95](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/99145c7c95c312f78cb5e94a971b7cbb349b537f) |
| 2026-11-08 | 입력 근거와 실제 오답 사례 대조 | [a28e0e705e](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/a28e0e705e67ebc362b67a1ac871ae684d3434aa) |
| 2026-11-10 | 신규 100질문 추가와 코호트별 상승폭 분석 | [700a9340cf](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/700a9340cfe76dfb6ff82a66d6d47b75563edc58) |
| 2026-11-10~11 | 기사 묶음 및 원문 순서 변경 비교 | [da4418d5f8](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/da4418d5f8e0fe1b7e984995b477a96fce84306b) |
| 2026-11-18 | 정보 항목 점수와 반복 선택 감점 실험 | [7f77568b81](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/7f77568b81601478332949c2bf6506186a68dcf2) |
| 2026-11-18 | RECOMP 핵심 문장과 LongLLMLingua 보조 압축 결합 | [212ec25ae7](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/212ec25ae74fd8363b5ec83dfe3d6060ca32179d) |
| 2026-11-24 | 근거 판단을 이용한 Top-10에서 Top-40 확대 | [990af84118](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/990af84118e5f199dfa815f4744db4c269bf4eb0) |
| 2026-11-25 | unknown 조건 확대와 답변 및 근거 번호 동시 출력 | [0be2d647a0](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/0be2d647a0901ccdcf31d23b89218fff4b8de8c8) |
| 2026-11-28 | 평가 A 200질문의 생성 지시 및 출력 형식 비교 | [30d4019b88](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/30d4019b88dfb59708c76e74fb8ce96f73cc1386) |
| 2026-12-02 | 평가 B에서 조건 확인과 근거 요구 요인 분리 | [ff4bcabde0](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/ff4bcabde046869ef4c00ef06f0ff110bee27245) |
| 2026-12-04 | 평가 C에서 RECOMP와 LongLLMLingua로 생성 방식 적용 | [ed5820109c](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/ed5820109c24bbcebae9e2cc6f9af95ee412ac3b) |
| 2026-12-05 | 번호 및 출력 상한 진단과 통계 및 실패 사례 검증 | [a421ba5b2b](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/a421ba5b2bb8635ae34ed30f0d9c1b5e574dc9e2) |
| 2026-12-10~13 | 최종 발표 자료와 결과 집계 | [ff81d52d47](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/ff81d52d4785f8eba912c7cbee011874ba80a0a8) |
| 2026-12-14 | 최종 보고서와 그래프 및 근거 파일 해시 | [bd4ab5b359](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/bd4ab5b359bbc6887e6f45719e00a26f2755a342) |
| 2026-10~12 | 중간 결과 보고서와 HTML 생성 도구 | [2b8747a2fb](https://github.com/lazzzyoung/2026-2-capstone-efficient-rag/commit/2b8747a2fb3f19f385716293e97efc755a44c00f) |
