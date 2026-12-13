"""Actual-retrieval Top-40 CAR evaluation on the public MultiHop-RAG corpus.

This is an independent extension, not a reproduction of CAR's private CDP
service experiment.  It retrieves fixed-size corpus chunks with the same local
MiniLM encoder used by the HotpotQA pilot, then compares fixed prefixes with
CAR on each query's *same* Top-40 ranked candidates.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.environ.setdefault('HF_HOME', str(ROOT / '.cache' / 'huggingface'))
os.environ.setdefault('TIKTOKEN_CACHE_DIR', str(ROOT / '.cache' / 'tiktoken'))
os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
import numpy as np
import tiktoken
import torch
from sentence_transformers import SentenceTransformer
from threadpoolctl import threadpool_limits

from car import select
from run import prompt

DATA = ROOT / 'multihop_data'
CACHE = DATA / 'cache'
OUT = ROOT / 'results' / 'multihop_top40'
MODEL_ID = 'sentence-transformers/all-MiniLM-L6-v2'
DATASET_REVISION = '71ac0d0bd1f951d2d6b70311f7d2ae404e1ffa82'


def local_model_path():
    snapshots = ROOT / '.cache' / 'huggingface' / 'hub' / 'models--sentence-transformers--all-MiniLM-L6-v2' / 'snapshots'
    paths = sorted(snapshots.glob('*'))
    if not paths:
        raise FileNotFoundError('MiniLM cache is missing; run prepare.py once with network access.')
    return paths[-1]


def normalized(text):
    return re.sub(r'[^\w]+', '', text).lower()


def chunk_body(title, body, encoder, chunk_tokens=256, overlap_tokens=32):
    """Split one corpus document into overlapping o200k token chunks."""
    tokens = encoder.encode(body)
    step = chunk_tokens - overlap_tokens
    if step <= 0:
        raise ValueError('overlap_tokens must be less than chunk_tokens')
    if not tokens:
        return [title]
    return [title + '\n' + encoder.decode(tokens[start:start + chunk_tokens])
            for start in range(0, len(tokens), step)]


def evidence_options(evidence, corpus_by_title, chunks_by_doc):
    """Return matching chunk-id options for every official evidence fact.

    A fact is counted only where its normalized text is contained in an
    overlapping chunk from the corpus article with the matching title.
    """
    options = []
    for fact in evidence:
        needle = normalized(fact['fact'])
        matches = []
        for doc_id in corpus_by_title[fact['title']]:
            for chunk in chunks_by_doc[doc_id]:
                if needle in chunk['normalized_text']:
                    matches.append(chunk['chunk_id'])
        options.append(matches)
    return options


def selection_metrics(gold_options, selected_ids):
    selected = set(selected_ids)
    kept = [bool(set(options) & selected) for options in gold_options]
    if not kept:
        return dict(fact_recall=1.0, all_evidence=1)
    return dict(fact_recall=sum(kept) / len(kept), all_evidence=int(all(kept)))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(rebuild=False):
    """Create chunk records and local MiniLM embeddings, reusing safe caches."""
    CACHE.mkdir(parents=True, exist_ok=True)
    queries = json.loads((DATA / 'MultiHopRAG.json').read_text())
    corpus = json.loads((DATA / 'corpus.json').read_text())
    chunks_path = CACHE / 'chunks.jsonl'
    corpus_embeddings_path = CACHE / 'corpus_embeddings.npy'
    query_embeddings_path = CACHE / 'query_embeddings.npy'
    enc = tiktoken.get_encoding('o200k_base')

    if rebuild or not chunks_path.exists():
        chunks = []
        for doc_id, document in enumerate(corpus):
            for chunk_index, text in enumerate(chunk_body(document['title'], document['body'], enc)):
                chunks.append(dict(chunk_id=len(chunks), doc_id=doc_id, chunk_index=chunk_index,
                                   title=document['title'], text=text,
                                   normalized_text=normalized(text)))
        chunks_path.write_text('\n'.join(json.dumps(c, ensure_ascii=False) for c in chunks) + '\n')
    else:
        chunks = [json.loads(line) for line in chunks_path.read_text().splitlines()]

    needs_embedding = rebuild or not corpus_embeddings_path.exists() or not query_embeddings_path.exists()
    if not needs_embedding:
        corpus_embeddings = np.load(corpus_embeddings_path)
        query_embeddings = np.load(query_embeddings_path)
        needs_embedding = corpus_embeddings.shape[0] != len(chunks) or query_embeddings.shape[0] != len(queries)
    if needs_embedding:
        print(f'Embedding {len(chunks)} corpus chunks and {len(queries)} queries on CPU', flush=True)
        torch.set_num_threads(4)
        model = SentenceTransformer(str(local_model_path()), device='cpu', local_files_only=True)
        start = time.perf_counter()
        corpus_embeddings = model.encode([c['text'] for c in chunks], batch_size=32,
                                          normalize_embeddings=True, show_progress_bar=True)
        query_embeddings = model.encode([q['query'] for q in queries], batch_size=64,
                                         normalize_embeddings=True, show_progress_bar=True)
        seconds = time.perf_counter() - start
        np.save(corpus_embeddings_path, corpus_embeddings)
        np.save(query_embeddings_path, query_embeddings)
    else:
        seconds = None

    manifest = dict(
        dataset='yixuantt/MultiHopRAG', dataset_revision=DATASET_REVISION,
        queries=len(queries), corpus_documents=len(corpus), corpus_chunks=len(chunks),
        chunking='o200k_base 256 tokens, 32-token overlap; title prepended',
        encoder=MODEL_ID, device='cpu', top_n=40,
        source_files=dict(queries_sha256=sha256(DATA / 'MultiHopRAG.json'),
                          corpus_sha256=sha256(DATA / 'corpus.json')),
        embedding_seconds=seconds,
    )
    (CACHE / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2), flush=True)
    return queries, corpus, chunks, corpus_embeddings, query_embeddings


def evaluate(queries, corpus, chunks, corpus_embeddings, query_embeddings, limit=None):
    """Retrieve Top-40 chunks and evaluate Top-16/40/CAR on identical ranks."""
    OUT.mkdir(parents=True, exist_ok=True)
    corpus_by_title = defaultdict(list)
    for doc_id, document in enumerate(corpus):
        corpus_by_title[document['title']].append(doc_id)
    chunks_by_doc = defaultdict(list)
    for chunk in chunks:
        chunks_by_doc[chunk['doc_id']].append(chunk)

    indices = [i for i, query in enumerate(queries) if query['question_type'] != 'null_query']
    if limit is not None:
        indices = indices[:limit]
    methods = [('top16', 16), ('top40', 40), ('car_raw', None)]
    token_encoder = tiktoken.get_encoding('o200k_base')
    records, retrievals, failures, unmappable = [], [], [], []
    unmapped_facts = 0

    with threadpool_limits(limits=1):
        for warmup in range(3):
            select(np.linspace(0, 1, 40))
        for position, query_id in enumerate(indices, start=1):
            query = queries[query_id]
            gold_options = evidence_options(query['evidence_list'], corpus_by_title, chunks_by_doc)
            unmapped_facts += sum(not options for options in gold_options)
            if any(not options for options in gold_options):
                # A gold sentence spanning our artificial chunk boundary must not be
                # misreported as a retrieval or CAR selection failure.
                unmappable.append(dict(query_id=query_id, question_type=query['question_type'],
                                       missing_fact_count=sum(not options for options in gold_options)))
                continue
            scores = query_embeddings[query_id] @ corpus_embeddings.T
            ranked_ids = np.argsort(-scores, kind='stable')[:40].tolist()
            ranked_scores = scores[ranked_ids]
            distances = (1 - ranked_scores).astype(float)
            search = selection_metrics(gold_options, ranked_ids)
            search_success = search['all_evidence']
            retrieved_docs = [(chunks[cid]['title'], chunks[cid]['text']) for cid in ranked_ids]
            retrievals.append(dict(query_id=query_id, question_type=query['question_type'], query=query['query'],
                                   answer=query['answer'], top40=[dict(rank=rank + 1, chunk_id=cid,
                                   doc_id=chunks[cid]['doc_id'], title=chunks[cid]['title'],
                                   score=float(scores[cid])) for rank, cid in enumerate(ranked_ids)],
                                   gold_fact_chunk_options=gold_options, top40_all_evidence=search_success))
            for method, fixed_cutoff in methods:
                if fixed_cutoff:
                    detail = dict(cutoff=fixed_cutoff)
                    selection_ms = 0.0
                else:
                    start = time.perf_counter_ns()
                    detail = select(distances)
                    selection_ms = (time.perf_counter_ns() - start) / 1e6
                cutoff = detail['cutoff']
                selected_ids = ranked_ids[:cutoff]
                evidence = selection_metrics(gold_options, selected_ids)
                prompt_tokens = len(token_encoder.encode(prompt(query['query'], retrieved_docs[:cutoff])))
                record = dict(query_id=query_id, question_type=query['question_type'], method=method,
                              chunks=cutoff, prompt_tokens=prompt_tokens,
                              selection_ms=float(selection_ms),
                              top40_all_evidence=search_success,
                              selection_failure=int(search_success and not evidence['all_evidence']),
                              search_failure=int(not search_success),
                              **evidence)
                if method.startswith('car'):
                    record.update(clusters=detail.get('clusters'), silhouette=detail.get('silhouette'),
                                  boundary_count=len(detail.get('boundaries', [])), cutoff_reason=detail.get('reason'))
                records.append(record)
                if method == 'car_raw' and search_success and not evidence['all_evidence']:
                    failures.append(dict(query_id=query_id, question=query['query'], answer=query['answer'],
                                         question_type=query['question_type'], car_cutoff=cutoff,
                                         ranked_chunks=[dict(rank=rank + 1, chunk_id=cid,
                                         title=chunks[cid]['title']) for rank, cid in enumerate(ranked_ids)],
                                         gold_fact_chunk_options=gold_options, car_detail=detail))
            if position % 50 == 0 or position == len(indices):
                print(f'evaluate: {position}/{len(indices)}', flush=True)

    with (OUT / 'per_query.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=sorted({key for r in records for key in r}))
        writer.writeheader()
        writer.writerows(records)
    (OUT / 'retrievals.jsonl').write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in retrievals) + '\n')
    (OUT / 'car_selection_failures.jsonl').write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in failures) + ('\n' if failures else ''))
    (OUT / 'unmappable_gold_facts.jsonl').write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in unmappable) + ('\n' if unmappable else ''))

    summary = dict(n=len({r['query_id'] for r in records}), candidate_queries=len(indices),
                   skipped_null_queries=sum(q['question_type'] == 'null_query' for q in queries),
                   skipped_unmappable_queries=len(unmappable), top_n=40,
                   unmapped_gold_facts=unmapped_facts, methods={})
    for method, _ in methods:
        rows = [r for r in records if r['method'] == method]
        metrics = {key: float(np.mean([r[key] for r in rows])) for key in
                   ['chunks', 'prompt_tokens', 'selection_ms', 'fact_recall', 'all_evidence',
                    'top40_all_evidence', 'search_failure', 'selection_failure']}
        metrics['selection_failure_given_top40_success'] = (float(sum(r['selection_failure'] for r in rows) /
            max(1, sum(r['top40_all_evidence'] for r in rows))))
        metrics['selection_p95_ms'] = float(np.percentile([r['selection_ms'] for r in rows], 95))
        metrics['by_question_type'] = {kind: dict(n=sum(r['question_type'] == kind for r in rows),
            all_evidence=float(np.mean([r['all_evidence'] for r in rows if r['question_type'] == kind])))
            for kind in sorted({r['question_type'] for r in rows})}
        if method.startswith('car'):
            metrics['cutoff_distribution'] = {str(k): v for k, v in sorted(Counter(r['chunks'] for r in rows).items())}
            metrics['cluster_distribution'] = {str(k): v for k, v in sorted(Counter(r['clusters'] for r in rows).items())}
        summary['methods'][method] = metrics
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2), flush=True)


def evaluate_fixed_top20(chunks):
    """Add the fixed Top-20 baseline from a completed Top-40 retrieval run.

    This intentionally reuses the persisted rankings, so it adds no retrieval or
    CAR-selection variability and avoids recomputing the expensive K grid.
    """
    retrieval_path = OUT / 'retrievals.jsonl'
    if not retrieval_path.exists():
        raise FileNotFoundError('Run --phase evaluate before --phase fixed-top20.')
    token_encoder = tiktoken.get_encoding('o200k_base')
    rows = []
    for line in retrieval_path.read_text().splitlines():
        record = json.loads(line)
        selected_ids = [item['chunk_id'] for item in record['top40'][:20]]
        docs = [(chunks[chunk_id]['title'], chunks[chunk_id]['text']) for chunk_id in selected_ids]
        evidence = selection_metrics(record['gold_fact_chunk_options'], selected_ids)
        search_success = record['top40_all_evidence']
        rows.append(dict(query_id=record['query_id'], question_type=record['question_type'], method='top20',
                         chunks=20, prompt_tokens=len(token_encoder.encode(prompt(record['query'], docs))),
                         selection_ms=0.0, top40_all_evidence=search_success,
                         selection_failure=int(search_success and not evidence['all_evidence']),
                         search_failure=int(not search_success), **evidence))
    with (OUT / 'top20_per_query.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = {key: float(np.mean([row[key] for row in rows])) for key in
               ['chunks', 'prompt_tokens', 'selection_ms', 'fact_recall', 'all_evidence',
                'top40_all_evidence', 'search_failure', 'selection_failure']}
    summary['selection_failure_given_top40_success'] = float(sum(row['selection_failure'] for row in rows) /
        max(1, sum(row['top40_all_evidence'] for row in rows)))
    summary['n'] = len(rows)
    (OUT / 'top20_summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps({'top20': summary}, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--phase', choices=['prepare', 'evaluate', 'fixed-top20', 'all'], default='all')
    parser.add_argument('--limit', type=int, default=None, help='Non-null queries; use only for a smoke test.')
    parser.add_argument('--rebuild', action='store_true')
    args = parser.parse_args()
    queries, corpus, chunks, corpus_embeddings, query_embeddings = prepare(rebuild=args.rebuild)
    if args.phase in ['evaluate', 'all']:
        evaluate(queries, corpus, chunks, corpus_embeddings, query_embeddings, args.limit)
    if args.phase == 'fixed-top20':
        evaluate_fixed_top20(chunks)


if __name__ == '__main__':
    main()
