"""저장된 공식 모델 점수로 선택 규칙을 비교. 재학습/LLM 호출 없음."""
import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import statistics
import sys
import time
from datetime import datetime

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path[:0] = [str(EXP / 'recomp'), str(EXP / 'car')]
import tiktoken
from common import readlines, evidence_metrics
import config
from selection import select_sentences

spec = importlib.util.spec_from_file_location('car_prompt', EXP / 'car/run.py')
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)


def reference_selection(ranked, dedup, count_tokens):
    """고정 비교군. selection.py를 수정해도 비교군의 규칙은 바뀌지 않습니다."""
    seen, items = set(), []
    for s in ranked:
        key = (s['doc_id'], s['text'])
        if not dedup or key not in seen:
            items.append(s)
        seen.add(key)
    if config.MODE == 'sentences':
        return items[:config.SENTENCE_COUNT]
    lo, hi = 0, len(items)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if count_tokens(items[:mid]) <= config.TOKEN_BUDGET:
            lo = mid
        else:
            hi = mid - 1
    return items[:lo]


def main():
    assert config.QUESTION_SET in ('development4', 'evaluation24')
    assert config.MODE in ('sentences', 'tokens')
    assert type(config.SENTENCE_COUNT) is int and config.SENTENCE_COUNT > 0
    assert type(config.TOKEN_BUDGET) is int and config.TOKEN_BUDGET > 0
    assert math.isfinite(config.SOURCE_PENALTY) and config.SOURCE_PENALTY >= 0
    assert type(config.REMOVE_EXACT_DUPLICATES) is bool
    assert type(config.TIMING_REPEATS) is int and config.TIMING_REPEATS > 0
    sampling = json.loads((EXP / 'longllmlingua_study/protocol.json').read_text())['sampling']
    ids = sampling['development_ids' if config.QUESTION_SET == 'development4' else 'evaluation_ids']
    paths = [EXP / 'car/results/multihop_top40/retrievals.jsonl',
             EXP / 'car/multihop_data/MultiHopRAG.json',
             EXP / 'recomp/cache/sentences.jsonl', EXP / 'recomp/cache/chunks.json',
             EXP / 'recomp/results/rankings.jsonl']
    queries = {q['query_id']: q for q in readlines(paths[0])}
    gold = json.loads(paths[1].read_text())
    sentences = {s['sid']: s for s in readlines(paths[2])}
    chunks = {int(k): v for k, v in json.loads(paths[3].read_text()).items()}
    rankings = {r['query_id']: r for r in readlines(paths[4])}
    enc = tiktoken.get_encoding('o200k_base')
    out = HERE / 'runs' / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    out.mkdir(parents=True, exist_ok=False)
    for name in ('config.py', 'selection.py', 'run_experiment.py'):
        (out / name).write_bytes((HERE / name).read_bytes())
    rows, details = [], []
    settings = dict(mode=config.MODE, sentence_count=config.SENTENCE_COUNT,
                    token_budget=config.TOKEN_BUDGET)

    for qid in ids:
        q = queries[qid]
        ranked = [dict(sentences[sid], score=score) for sid, score in
                  zip(rankings[qid]['sids'], rankings[qid]['scores'], strict=True)]
        def make_prompt(selected):
            return cp.prompt(q['query'], [(s['title'], s['text']) for s in selected])
        def tokens(selected):
            return len(enc.encode(make_prompt(selected)))
        if config.MODE == 'tokens' and tokens([]) > config.TOKEN_BUDGET:
            raise ValueError(f'질문 {qid}: 질문·지시문만으로 토큰 한도 초과')

        def record(method, operation):
            times, packing = [], []
            for _ in range(config.TIMING_REPEATS):
                start = time.perf_counter()
                selected, trace, prompt_docs, eval_sentences = operation()
                times.append((time.perf_counter() - start) * 1000)
                start = time.perf_counter()
                text = cp.prompt(q['query'], prompt_docs)
                count = len(enc.encode(text))
                packing.append((time.perf_counter() - start) * 1000)
            metrics = evidence_metrics(gold[qid]['evidence_list'], eval_sentences, chunks)
            row = dict(query_id=qid, method=method, prompt_tokens=count,
                       selected_sentences=len(selected) if method.startswith('recomp') else None,
                       selected_chunks=len({s['chunk_id'] for s in selected}),
                       selected_articles=len({s['doc_id'] for s in selected}),
                       all_evidence=metrics['all_evidence'], fact_recall=metrics['fact_recall'],
                       cached_selection_ms=statistics.median(times),
                       prompt_pack_ms=statistics.median(packing))
            rows.append(row)
            if method.startswith('recomp'):
                details.append(dict(query_id=qid, question=q['query'], method=method,
                                    selected=selected, selection_trace=trace,
                                    evaluation_only={'gold': gold[qid]['evidence_list'], 'kept': metrics['kept']}))
                if method == 'recomp_custom':
                    (out / f'question_{qid}_prompt.txt').write_text(text)

        for name, dedup, penalty in [('recomp_raw', False, 0.0),
                                     ('recomp_dedup', True, 0.0),
                                     ('recomp_custom', config.REMOVE_EXACT_DUPLICATES, config.SOURCE_PENALTY)]:
            def operation(dedup=dedup, penalty=penalty, name=name):
                if name == 'recomp_custom':
                    ss, trace = select_sentences(ranked, **settings, remove_duplicates=dedup,
                                                 source_penalty=penalty, count_tokens=tokens)
                else:
                    ss, trace = reference_selection(ranked, dedup, tokens), []
                return ss, trace, [(s['title'], s['text']) for s in ss], ss
            record(name, operation)
        # 문장 수와 문서 조각 수를 같게 취급하지 않습니다. 전체 Top-k 곡선으로 비교.
        for k in range(1, 41):
            def fixed(k=k):
                cs = [chunks[x['chunk_id']] for x in q['top40'][:k]]
                spans = [dict(c, start=0, end=len(c['body'])) for c in cs]
                return cs, [], [(c['title'], c['body']) for c in cs], spans
            record(f'top{k}', fixed)
        print(f'질문 {qid} 완료', flush=True)

    with (out / 'per_query.csv').open('w') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0]); writer.writeheader(); writer.writerows(rows)
    (out / 'details.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in details))
    summary = {}
    for method in dict.fromkeys(r['method'] for r in rows):
        group = [r for r in rows if r['method'] == method]
        times = sorted(r['cached_selection_ms'] for r in group)
        summary[method] = {key: statistics.mean(r[key] for r in group) for key in
                           ('prompt_tokens', 'fact_recall', 'selected_chunks', 'selected_articles',
                            'cached_selection_ms', 'prompt_pack_ms')}
        summary[method]['all_evidence_count'] = sum(r['all_evidence'] for r in group)
        summary[method]['cached_selection_p95_ms'] = times[math.ceil(.95 * len(times)) - 1]
        if method.startswith('recomp'):
            summary[method]['selected_sentences'] = statistics.mean(r['selected_sentences'] for r in group)
    target = summary['recomp_custom']['prompt_tokens']
    below = [k for k in range(1, 41) if summary[f'top{k}']['prompt_tokens'] <= target]
    above = [k for k in range(1, 41) if summary[f'top{k}']['prompt_tokens'] >= target]
    brackets = {'below': max(below) if below else None, 'above': min(above) if above else None}
    paired = {}
    custom = {r['query_id']: r for r in rows if r['method'] == 'recomp_custom'}
    for method in ('recomp_raw', 'recomp_dedup'):
        ds = [custom[r['query_id']]['all_evidence'] - r['all_evidence'] for r in rows if r['method'] == method]
        paired[method] = {'gained_questions': sum(d > 0 for d in ds), 'lost_questions': sum(d < 0 for d in ds)}
    timing = '저장 점수 이후 선택 규칙(토큰 한도 탐색 포함)과 최종 프롬프트 구성·토큰 계산을 분리 측정. 검색·모델 로딩·문장/질문 인코딩·점수 계산·LLM 생성 제외. 기존 전체 전처리 시간과 직접 비교 불가.'
    result = dict(question_ids=ids, question_set=config.QUESTION_SET, methods=summary,
                  token_bracketing_topk=brackets, paired_all_evidence=paired, timing_scope=timing,
                  source_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    (out / 'summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
    labels = {'recomp_raw': '중복 허용', 'recomp_dedup': '동일 기사 중복 제거', 'recomp_custom': '내 설정'}
    shown = [f'top{k}' for k in sorted({5, 10, 20, 40, *[k for k in brackets.values() if k]})] + list(labels)
    lines = [f'# RECOMP 연습 결과 ({len(ids)}질문)', '',
             '공식 사전학습 모델의 저장된 점수를 재사용한 선택 규칙 실험. 답변 정확도 측정 아님.', '', timing, '',
             '| 방법 | 평균 입력 토큰 | 모든 근거 보존 | 평균 근거 보존 | 선택 평균/p95 ms | 입력 구성 ms |',
             '|---|---:|---:|---:|---:|---:|']
    for method in shown:
        s = summary[method]
        lines.append(f"| {labels.get(method, method)} | {s['prompt_tokens']:.3f} | {s['all_evidence_count']}/{len(ids)} | {s['fact_recall']:.2%} | {s['cached_selection_ms']:.3f}/{s['cached_selection_p95_ms']:.3f} | {s['prompt_pack_ms']:.3f} |")
    s = summary['recomp_custom']; full = summary['top40']
    lines += ['', f"Top-40 대비 토큰 절감: {1-s['prompt_tokens']/full['prompt_tokens']:.2%}. 모든 근거를 남긴 질문 감소: {full['all_evidence_count']-s['all_evidence_count']}개.",
              f'비슷한 평균 토큰의 고정 비교 대상: {brackets}. 범위 밖이면 해당 방향은 None.',
              f'내 설정의 질문별 회복/손실: {paired}', '',
              '소수 질문 탐색 결과로 우위를 확정하지 않습니다. 같은 총개수여도 성공한 질문은 다를 수 있습니다.',
              'Top-1~40 전체 결과는 summary.json/per_query.csv에 저장합니다. 문장 수와 문서 조각 수는 다른 단위입니다.']
    (out / '결과.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines)); print(f'\n결과 폴더: {out}')


if __name__ == '__main__':
    main()
