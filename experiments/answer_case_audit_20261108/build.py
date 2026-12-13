"""Post-hoc inspection of saved inputs/answers; never runs a model or edits raw results."""
from pathlib import Path
from collections import Counter
import hashlib
import html
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXP = ROOT / 'experiments/answer_eval100_20261103'
OUT = ROOT / 'output/2026-11-03/공통100질문답변평가'
DEST = OUT / '사례분석'
LABEL = {'top20': '고정 Top-20', 'top40': '고정 Top-40',
         'recomp_dedup5746': 'RECOMP 동일 기사 중복 제거'}


def read_rows(path):
    return [json.loads(line) for line in path.open()]


def esc(value):
    return html.escape(str(value))


def main():
    results = {(r['query_id'], r['method']): r for r in read_rows(EXP / 'results/logical_results.jsonl')}
    requests = {(r['query_id'], r['method']): r for r in read_rows(EXP / 'results/requests.jsonl')}
    retrieval_path = ROOT / 'experiments/car/results/multihop_top40/retrievals.jsonl'
    sentence_path = ROOT / 'experiments/recomp/cache/sentences.jsonl'
    retrievals = {r['query_id']: r for r in read_rows(retrieval_path)}
    sentences = {r['sid']: r for r in read_rows(sentence_path)}
    definitions = json.loads((HERE / 'cases.json').read_text())
    qids = sorted({q for q, m in results})
    assert len(qids) == 100 and len(results) == 1200
    comparisons = {}
    for a, b in [('recomp_dedup5746', 'top20'), ('top20', 'top40')]:
        counts = Counter((int(results[q, a]['em']), int(results[q, b]['em'])) for q in qids)
        comparisons[f'{a}_vs_{b}'] = {
            'a_only': [q for q in qids if results[q, a]['em'] == 1 and results[q, b]['em'] == 0],
            'b_only': [q for q in qids if results[q, a]['em'] == 0 and results[q, b]['em'] == 1],
            'both_correct': counts[1, 1], 'both_incorrect': counts[0, 0],
        }
    assert len(comparisons['recomp_dedup5746_vs_top20']['a_only']) == 10
    assert len(comparisons['recomp_dedup5746_vs_top20']['b_only']) == 5
    assert len(comparisons['top20_vs_top40']['a_only']) == 7
    assert results[836, 'recomp_dedup5746']['prediction'] == 'Yes'
    assert results[1961, 'recomp_dedup5746']['prediction'] == 'Gary Wang'
    assert results[557, 'top40']['prediction'] == 'When did Taylor Swift and Travis Kelce start dating?'
    assert results[557, 'top40']['prediction'] not in requests[557, 'top40']['prompt']
    assert all(not results[d['query_id'], m]['output_truncated'] for d in definitions for m in d['methods'])
    DEST.mkdir(parents=True, exist_ok=True)
    cards, exports = [], []
    for idx, d in enumerate(definitions, 1):
        q = d['query_id']
        chosen = requests[q, 'recomp_dedup5746']['sids']
        rank = {r['chunk_id']: r['rank'] for r in retrievals[q]['top40']}
        excerpt_html, excerpt_data = [], []
        for e in d['excerpts']:
            s = sentences[e['sid']]
            assert e['sid'] in chosen
            assert s['text'] in requests[q, 'recomp_dedup5746']['prompt']
            presence = {m: s['text'] in requests[q, m]['prompt'] for m in d['methods']}
            entry = dict(s, translation=e['translation'], retrieval_rank=rank[s['chunk_id']],
                         recomp_input_position=chosen.index(e['sid']) + 1,
                         exact_excerpt_present=presence)
            excerpt_data.append(entry)
            marks = ' · '.join(f'{LABEL[m]}: {"포함" if presence[m] else "동일 문장 없음"}' for m in d['methods'])
            excerpt_html.append(f'''<div class="excerpt"><p class="eyebrow">검색 {entry['retrieval_rank']}위 → RECOMP 입력 {entry['recomp_input_position']}번째 문장</p>
            <p><strong>{esc(e['translation'])}</strong></p><blockquote lang="en">{esc(s['text'])}</blockquote>
            <p class="small">{esc(s['title'])}<br>{esc(marks)}<br>기사 ID {s['doc_id']} · 조각 ID {s['chunk_id']} · 문장 ID {s['sid']}</p></div>''')
        table, full = [], []
        for m in d['methods']:
            r = results[q, m]
            request = requests[q, m]
            assert hashlib.sha256(request['prompt'].encode()).hexdigest() == r['prompt_sha256']
            table.append(f'''<tr><th scope="row">{LABEL[m]}</th><td class="{'good' if r['em'] else 'bad'}">{esc(r['prediction'])}</td>
            <td>{'정답' if r['em'] else '오답'}</td><td>{sum(r['evidence_kept'])}/{len(r['evidence_kept'])}</td>
            <td>{r['input_tokens']:,}</td><td>{r['measured_sum_seconds']:.2f}초</td></tr>''')
            full.append(f'<details><summary>{LABEL[m]} · 실제 입력 전체</summary><pre>{esc(request["prompt"])}</pre></details>')
        if q == 836:
            flow = '<div class="flow"><div>Top-20<br><b>검색 1위 골프 근거</b><br>26위 축구 근거 제외<br><strong class="bad">Unknown</strong></div><div>RECOMP<br><b>1위 골프 + 26위 축구 문장</b><br>두 지정 근거 포함<br><strong class="good">Yes</strong></div></div>'
        elif q == 1961:
            flow = '<div class="flow"><div>입력에 남은 인물 정보<br><b>Sam Bankman-Fried의 혐의</b><br>Gary Wang의 범죄 진술</div><div>RECOMP 입력으로 생성한 답변<br><strong class="bad">Gary Wang</strong><br>정답은 Sam Bankman-Fried</div></div>'
        else:
            flow = '<div class="flow"><div>Top-20 · 두 근거 포함<br><strong class="good">Yes</strong><br>원래 질문에 답함</div><div>Top-40 · 두 근거 포함<br><strong class="bad">언제 사귀기 시작했는가?</strong><br>답 대신 다른 질문을 출력</div></div>'
        cards.append(f'''<section id="q{q}"><p class="eyebrow">사례 {idx} · 질문 ID {q}</p><h2>{esc(d['title'])}</h2>
        <p class="question">{esc(d['question_ko'])}</p><p>데이터셋 정답: <b>{esc(results[q, 'top20']['gold_answer'])}</b></p>
        <details><summary>원래 질문</summary><p lang="en">{esc(results[q, 'top20']['question'])}</p></details>{flow}
        <div class="scroll"><table><tr><th>방법</th><th>실제 답변</th><th>EM 판정</th><th>지정 근거 보존</th><th>입력 토큰</th><th>전처리+생성</th></tr>{''.join(table)}</table></div>
        <h3>실제 입력의 핵심 문장</h3><div class="grid">{''.join(excerpt_html)}</div>
        <h3>확인된 결과</h3><p>{esc(d['observed'])}</p><h3>해석</h3><p>{esc(d['interpretation'])}</p>
        <p class="note">{esc(d['limit'])}</p><details><summary>원인을 분리할 후속 확인 · 미실행</summary><p>{esc(d['next_check'])}</p></details>
        <details><summary>실제 입력 전체와 검증 정보</summary><p>문장 번호는 RECOMP 입력에 배치된 순서다. 기사·조각·문장 ID는 저장된 자료의 식별자이며 검색 순위와 다르다. 위 한국어 문장은 원문 내용의 번역·요약이다.</p>{''.join(full)}</details></section>''')
        exports.append(dict(d, excerpts=excerpt_data,
                            results=[results[q, m] for m in d['methods']]))
    c = comparisons['recomp_dedup5746_vs_top20']
    c40 = comparisons['top20_vs_top40']
    page = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>공통 100질문 · 실제 답변 사례 분석</title>
    <style>body{{margin:0;background:#172126;color:#f5f7f4;font:17px/1.8 Arial,sans-serif}}main{{max-width:1160px;margin:auto;padding:42px 24px}}h1{{font-size:34px;line-height:1.4}}h2{{font-size:27px;line-height:1.5}}h3{{margin-bottom:6px}}p{{color:#c9d5d9}}a,.eyebrow{{color:#65dcc0}}section{{border-top:1px solid #42555f;margin-top:48px;padding-top:32px}}.grid,.flow{{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin:22px 0}}.excerpt,.flow>div,.note{{background:#21323a;padding:20px;border-radius:12px}}.flow{{text-align:center}}.flow strong{{font-size:24px}}.good{{color:#65dcc0}}.bad{{color:#ffad78}}blockquote{{margin:12px 0;border-left:3px solid #65dcc0;padding-left:14px;font-size:15px}}.small{{font-size:13px}}table{{width:100%;border-collapse:collapse}}th,td{{padding:12px;border-bottom:1px solid #42555f;text-align:left}}td{{min-width:75px}}.scroll{{overflow:auto}}summary{{cursor:pointer;color:#65dcc0;padding:10px 0}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.6 monospace;background:#101a1e;padding:16px}}.question{{font-size:20px}}.eyebrow{{font-size:14px;letter-spacing:.05em}}@media(max-width:760px){{.grid,.flow{{grid-template-columns:1fr}}h1{{font-size:28px}}h2{{font-size:23px}}}}@media print{{body{{background:white;color:#111}}p,a,.good,.bad,.eyebrow,summary{{color:#111}}section{{break-before:page}}details{{display:none}}.excerpt,.flow>div,.note{{background:#eee}}}}</style></head><body><main>
    <p class="eyebrow">공통 100질문 답변 평가 · 사후 사례 분석</p><h1>같은 질문에서 답변이 달라진 세 가지 사례</h1>
    <p>저장된 실제 입력과 답변을 대조했다. 추가 모델 호출이나 입력 수정 실험은 수행하지 않았다. 서로 다른 결과를 설명하기 위해 의도적으로 고른 사례이며, 세 사례의 비율을 전체 성능으로 해석하지 않는다.</p>
    <div class="scroll"><table><tr><th>100질문 대응 비교</th><th>앞 방법만 정답</th><th>뒤 방법만 정답</th><th>둘 다 정답</th><th>둘 다 오답</th></tr>
    <tr><td>RECOMP ↔ Top-20</td><td>{len(c['a_only'])}</td><td>{len(c['b_only'])}</td><td>{c['both_correct']}</td><td>{c['both_incorrect']}</td></tr>
    <tr><td>Top-20 ↔ Top-40</td><td>{len(c40['a_only'])}</td><td>{len(c40['b_only'])}</td><td>{c40['both_correct']}</td><td>{c40['both_incorrect']}</td></tr></table></div>
    <p>RECOMP는 42/100, Top-20은 37/100 정답이었다. 대응 EM 차이 +5%p의 95% bootstrap 구간은 −3~+12%p로, 우위를 확정하기에는 불확실성이 남는다. 여기서 RECOMP는 공식 추출 모델을 적용하고 동일 기사 내 동일 문장을 제거한 로컬 선택 설정이다.</p>
    <p class="note">공통 조건: Llama 3.2 3B Q4_K_M · 동일 질문 및 검색 Top-40 · temperature=0 · 최대 출력 64토큰 · 설정별 1회 생성. 근거 보존은 지정된 원문 근거의 보존 여부이며 답변 정확도와 다르다. 표의 시간은 별도 측정한 온라인 입력 준비와 생성 호출 시간의 합으로, 최초 검색과 오프라인 문장 벡터화는 포함하지 않는다. 아래 세 질문은 시간 기록 검증을 통과했다.</p>
    <nav><a href="#q836">① 뒤쪽 근거 선택</a> · <a href="#q1961">② 다른 인물 출력</a> · <a href="#q557">③ 근거 유지 후 오답</a></nav>
    {''.join(cards)}<section><h2>후속 연구에서 구분할 문제</h2><p>문장 선택 단계에서는 필요한 근거가 입력에 포함되는지, 답변 생성 단계에서는 남아 있는 근거를 올바른 대상·질문과 연결하는지 따로 점검할 필요가 있다. 이번 사례는 개선할 지점을 찾기 위한 분석이며, 중복 제거·문장 순서·추가 문서의 인과 효과를 검증한 실험은 아니다.</p>
    <p>평가 자료: MultiHop-RAG 공통 100질문. 근거 자료: 저장된 requests.jsonl, logical_results.jsonl, retrievals.jsonl, sentences.jsonl. 이 페이지에는 세 사례의 실제 입력이 포함되어 있어 단일 HTML로 열람할 수 있다.</p></section></main></body></html>'''
    (DEST / 'index.html').write_text(page)
    (DEST / 'cases.json').write_text(json.dumps(exports, ensure_ascii=False, indent=2))
    sources = [EXP / 'results/logical_results.jsonl', EXP / 'results/requests.jsonl', retrieval_path, sentence_path, HERE / 'cases.json']
    validation = {'cases': [d['query_id'] for d in definitions], 'comparison_counts': comparisons,
                  'prompt_hashes_verified': True, 'excerpts_verified_in_selected_input': True,
                  'all_case_outputs_untruncated': True, 'fresh_model_calls': 0,
                  'source_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}}
    (DEST / 'validation.json').write_text(json.dumps(validation, ensure_ascii=False, indent=2))
    # Add a repeatable post-hoc navigation link without changing frozen run code.
    overview = OUT / 'index.html'
    text = overview.read_text()
    link = '<p id="answer-case-audit"><a href="사례분석/index.html">실제 답변 사례 분석 · 근거 선택과 생성 실패</a></p>'
    if 'id="answer-case-audit"' not in text:
        text = text.replace('<h2>답변·근거·입력·시간 비교</h2>', link + '<h2>답변·근거·입력·시간 비교</h2>')
        overview.write_text(text)
    print(DEST / 'index.html')


if __name__ == '__main__':
    main()
