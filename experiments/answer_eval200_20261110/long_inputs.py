"""Fresh CPU compression timing; source evidence from output-matched token traces."""
from pathlib import Path
import datetime
import hashlib
import json
import sys
import time

H = Path(__file__).resolve().parent
R = H.parents[1]
E = R / 'experiments'
O = H / 'results'
sys.path[:0] = [str(E / 'longllmlingua_study'), str(E / 'answer_pilot_20261029')]
import common as lc
from traced import TracedCompressor
from run_study import trace_metrics
from tokenizer_local import render
from threadpoolctl import threadpool_limits


def main():
    ids = json.loads((H / 'sample.json').read_text())['query_ids']
    path = O / 'long_details.jsonl'
    existing = lc.readlines(path) if path.exists() else []
    done = {r['query_id'] for r in existing}
    assert len(done) == len(existing) and done <= set(ids)
    previous = {}
    for source in [E / 'longllmlingua_study/evaluation/details.jsonl',
                   E / 'longllmlingua_full_20261022/results/details.jsonl']:
        source_hash = lc.sha(source)
        for row in lc.readlines(source):
            if row['method'] == 'reduced50':
                previous[row['query_id']] = (row, str(source.relative_to(R)), source_hash)
    qs, chunks, gold = lc.load_data()
    qs = {q['query_id']: q for q in qs}
    if len(done) < len(ids):
        start = time.perf_counter()
        native = lc.model()
        threadpool_limits(1, user_api='blas')
        load_seconds = time.perf_counter() - start
        native.compress_prompt(['A small test sentence.', 'A second test sentence.'],
                               question='What is a test?', rate=.5, rank_method='longllmlingua',
                               condition_in_question='after_condition', condition_compare=True)
        traced = None
        with (O / 'long_launches.jsonl').open('a') as f:
            f.write(json.dumps({'started_at': datetime.datetime.now().astimezone().isoformat(),
                                'model_load_seconds': load_seconds, 'threads': lc.torch.get_num_threads(),
                                'sample_sha256': lc.sha(H / 'sample.json')}) + '\n')
        for ix, qid in enumerate(ids):
            if qid in done:
                continue
            if (H / 'STOP').exists():
                raise SystemExit(75)
            q = qs[qid]
            start = time.perf_counter()
            texts = lc.context_for(q, chunks)
            assembly = (time.perf_counter() - start) * 1000
            print(f'START CPU compression {ix+1}/100 Q{qid}', flush=True)
            native.context_idxs = []
            start = time.perf_counter()
            result = native.compress_prompt(texts, **lc.kwargs(q, .5, '+100'))
            selection = (time.perf_counter() - start) * 1000
            start = time.perf_counter()
            prompt = lc.make_prompt(q, [result['compressed_prompt']])
            render(prompt)
            packing = (time.perf_counter() - start) * 1000
            if qid in previous:
                old, source, digest = previous[qid]
                assert old['rate'] == .5 and old['context_budget'] == '+100'
                assert old['compression_only'] == result['compressed_prompt'], ('native/cache parity', qid)
                assert old['prompt'] == prompt
                metrics = {k: old[k] for k in ['coarse_documents', 'coarse_all_gold',
                           'coarse_fact_recall', 'all_gold_exact', 'mean_gold_exact_recall', 'gold_token_coverage']}
                detail = old['details']
                origin = {'kind': 'cached trace validated against fresh native output', 'source': source, 'sha256': digest}
            else:
                if traced is None:
                    traced = lc.model(TracedCompressor)
                traced.context_idxs = []
                traced_result = traced.compress_prompt(texts, **lc.kwargs(q, .5, '+100'))
                assert traced_result['compressed_prompt'] == result['compressed_prompt'], ('native/trace parity', qid)
                metrics, detail = trace_metrics(traced, q, texts, chunks, gold)
                decoded = traced.tokenizer.decode([traced.trace_input_ids[i] for i in traced.trace_final]).replace('<s> ', '').replace('<s>', '').strip()
                assert decoded == result['compressed_prompt'].strip()
                origin = {'kind': 'fresh trace, matched to native output; diagnostic time excluded'}
            timing = dict(query_id=qid, method='long_reduced50', candidate_assembly_ms=assembly,
                          query_encoding_ms=None, scoring_sort_ms=None, selection_ms=selection,
                          final_prompt_ms=packing, online_preprocess_ms=assembly+selection+packing,
                          threads=lc.torch.get_num_threads(), repeat=0, prompt_parity=True,
                          output_sha256=hashlib.sha256(result['compressed_prompt'].encode()).hexdigest())
            row = dict(query_id=qid, question_type=q['question_type'], method='reduced50',
                       rate=.5, context_budget='+100', prompt=prompt,
                       compression_only=result['compressed_prompt'], details=detail,
                       **metrics, preprocessing=timing, trace_origin=origin)
            with path.open('a') as f:
                f.write(json.dumps(row, ensure_ascii=False) + '\n'); f.flush()
            print(f'DONE {ix+1}/100 Q{qid}, native {selection/1000:.1f}s', flush=True)
    rows = lc.readlines(path)
    assert len(rows) == 100 and {r['query_id'] for r in rows} == set(ids)
    (O / 'preprocessing_long.jsonl').write_text(''.join(json.dumps(r['preprocessing']) + '\n' for r in rows))
    print('LONG INPUTS COMPLETE', flush=True)


if __name__ == '__main__':
    main()
