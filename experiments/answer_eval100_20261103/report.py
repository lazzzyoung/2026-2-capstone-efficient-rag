"""Audience-facing results, generated only after all 100 questions finish."""
from pathlib import Path
import html
import json
import shutil

H = Path(__file__).resolve().parent
R = H.parents[1]
O = H / 'results'
OUT = R / 'output/2026-11-03/공통100질문답변평가'
LABELS = {'car_raw': 'CAR 기본', 'taak_wide': 'TAA-k 검사 범위 확대',
          'recomp_dedup5746': 'RECOMP 동일 기사 중복 제거',
          'long_reduced50': 'LongLLMLingua 수정 · GPT-2'}


def main():
    cfg = json.loads((H / 'protocol.json').read_text())
    result = json.loads((O / 'summary.json').read_text())
    assert result['questions'] == 100
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ['summary.json', 'validation.json', 'logical_results.jsonl', 'fixed_trend.json']:
        shutil.copy2(O / name, OUT / name)
    shutil.copy2(H / 'protocol.json', OUT / 'protocol.json')
    rows = []
    for method in cfg['methods']:
        a = result['methods'][method]
        t = result['timing_common'][method]
        rows.append(f"<tr><td>{html.escape(LABELS.get(method, method))}</td><td>{a['exact_answers']}/100</td>"
            f"<td>{a['f1']['mean']*100:.2f}</td><td>{a['input_tokens']['mean']:.3f}</td>"
            f"<td>{a['all_gold_questions']}/100</td><td>{a['fact_recall']['mean']*100:.2f}%</td>"
            f"<td>{t['preprocess_seconds']['mean']:.3f} / {t['preprocess_seconds']['p95']:.3f}</td>"
            f"<td>{t['measured_sum_seconds']['mean']:.3f} / {t['measured_sum_seconds']['p95']:.3f}</td></tr>")
    pairs = []
    for method, controls in result['paired_comparisons'].items():
        for base, p in controls.items():
            ci = p['em']['ci95']
            pairs.append(f"<tr><td>{html.escape(LABELS.get(method, method))}</td><td>{base}</td>"
                f"<td>{p['token_saving_fraction']*100:.2f}%</td>"
                f"<td>{p['em']['mean_difference']*100:+.2f}%p [{ci[0]*100:+.2f}, {ci[1]*100:+.2f}]</td>"
                f"<td>{len(p['em_wins'])} / {len(p['em_losses'])}</td>"
                f"<td>{p['matched_time_sum_difference']:+.3f}</td></tr>")
    ntime = next(iter(result['timing_common'].values()))['n']
    body = f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>공통 100질문 답변 평가</title><style>body{{background:#172126;color:#f5f7f4;font:17px/1.8 Arial,sans-serif;max-width:1250px;margin:auto;padding:40px}}h1,h2,a{{color:#65dcc0}}table{{border-collapse:collapse;width:100%}}td,th{{padding:12px;border-bottom:1px solid #42555f;text-align:left}}.scroll{{overflow:auto}}p{{color:#c1cdd2}}</style>
    <h1>공통 100질문 답변 평가</h1><p>MultiHop-RAG의 동일 검색 Top-40. 기존 24질문과 추가 76질문을 합해 비교 34·추론 33·시간 33개로 구성했다. 개발용 4질문은 제외했다. 유형을 균형 있게 구성한 탐색 평가이며 모집단의 자연 비율이나 새로운 독립 평가셋을 뜻하지 않는다.</p>
    <p>동일한 Llama 3.2 3B Q4_K_M, 프롬프트, temperature=0, 최대 출력 64토큰. 생성 모델의 입력을 자르지 않았으며 출력 제한에 도달한 답변도 평가에 포함했다. 동일 질문의 완전히 같은 입력은 한 번 생성하고 결과 공유를 기록했다.</p>
    <h2>답변·근거·입력·시간 비교</h2><p>답변 품질은 100질문, 시간은 기록 검증을 통과한 공통 {ntime}질문이다. 전처리와 생성은 별도로 측정한 구간의 합이며 최초 검색을 포함한 전체 RAG 응답 시간은 아니다. RECOMP는 미리 계산한 문장 벡터를 사용하고 질문 인코딩·점수 계산·선택을 다시 측정했다. LongLLMLingua 압축은 CPU에서 측정했다.</p>
    <div class="scroll"><table><tr><th>방법</th><th>정답 EM</th><th>답변 F1</th><th>평균 입력 토큰</th><th>모든 근거 보존</th><th>평균 근거 보존</th><th>전처리 평균/p95 초</th><th>전처리+생성 평균/p95 초</th></tr>{''.join(rows)}</table></div>
    <h2>같은 질문에서의 품질·비용 차이</h2><p>Top-40 및 평균 선택량·실제 입력 토큰이 가까운 고정 방식과 비교한다. EM 차이의 괄호는 질문 유형별 대응 bootstrap 95% 구간이다. 질문별 승/패는 한쪽만 정답인 질문 수이며, 같은 총 정답 수가 같은 성공 질문을 뜻하지 않는다.</p>
    <div class="scroll"><table><tr><th>방법</th><th>비교 대상</th><th>입력 절감</th><th>EM 차이 [95% 구간]</th><th>승/패</th><th>시간 차이 초</th></tr>{''.join(pairs)}</table></div>
    <p>질문·기사 간 연관성, 생성 반복의 변동은 이 구간에 반영하지 못한다. 근거 보존은 답변 정확도와 다르다. 중복 허용 RECOMP와의 답변 비교는 포함하지 않았으므로 중복 제거 자체의 답변 개선 효과는 분리할 수 없다. Adaptive-RAG의 반복 검색 경로는 이 고정 검색 후보 비교에 포함하지 않는다.</p>
    <p>CAR는 논문 기반 독립 구현, TAA-k는 공식 선택 코드에 검사 범위를 확대한 설정, RECOMP는 공식 추출 모델을 적용한 로컬 선택 과정이다. LongLLMLingua는 공식 알고리즘에 GPT-2를 사용한 CPU 적용 실험으로 원논문의 생성·압축 모델 조건 재현이 아니다.</p>
    <p><a href="protocol.json">실험 조건</a> · <a href="summary.json">전체 집계와 불확실성</a> · <a href="logical_results.jsonl">질문별 결과</a> · <a href="fixed_trend.json">Top-1~40 입력·근거 경향</a> · <a href="validation.json">검증 기록</a></p></html>'''
    (OUT / 'index.html').write_text(body)
    print(OUT / 'index.html')


if __name__ == '__main__':
    main()
