"""Download public validation data/model and freeze a 100/200 split before testing."""
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parent
os.environ.setdefault('HF_HOME', str(ROOT / '.cache/huggingface'))
os.environ.setdefault('TIKTOKEN_CACHE_DIR', str(ROOT / '.cache/tiktoken'))
os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
import json
import hashlib
import random
import platform
import time
import numpy as np
import torch
import tiktoken
from datasets import load_dataset
from huggingface_hub import HfApi
from sentence_transformers import SentenceTransformer


def main():
    out = ROOT / 'data'
    out.mkdir(exist_ok=True)
    api = HfApi()
    dataset_id = 'hotpotqa/hotpot_qa'
    model_id = 'sentence-transformers/all-MiniLM-L6-v2'
    data_rev = api.dataset_info(dataset_id).sha
    model_rev = api.model_info(model_id).sha
    print('Loading validation data', flush=True)
    ds = load_dataset(dataset_id, 'distractor', split='validation', revision=data_rev)
    # Stratify by question type, with disjoint tuning and evaluation indices.
    rng = random.Random(20260920)
    groups = {t: [] for t in sorted(set(ds['type']))}
    for i, t in enumerate(ds['type']):
        groups[t].append(i)
    tuning, evaluation = [], []
    types = list(groups)
    for pos, t in enumerate(types):
        ids = groups[t]
        rng.shuffle(ids)
        nt = round(100 * len(ids) / len(ds)) if pos < len(types)-1 else 100-len(tuning)
        ne = round(200 * len(ids) / len(ds)) if pos < len(types)-1 else 200-len(evaluation)
        tuning.extend(ids[:nt])
        evaluation.extend(ids[nt:nt+ne])
    rng.shuffle(tuning)
    rng.shuffle(evaluation)
    assert not set(tuning) & set(evaluation)
    rows = []
    for split, indices in [('tuning', tuning), ('evaluation', evaluation)]:
        for i in indices:
            row = dict(ds[i])
            row['split'] = split
            rows.append(row)
    serialized = '\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n'
    (out / 'samples.jsonl').write_text(serialized)
    print('Loading encoder on CPU', flush=True)
    torch.set_num_threads(4)
    model = SentenceTransformer(model_id, revision=model_rev, device='cpu')
    queries = [r['question'] for r in rows]
    paragraphs = [title + '\n' + ''.join(sentences) for r in rows
                  for title, sentences in zip(r['context']['title'], r['context']['sentences'])]
    counts = [len(r['context']['title']) for r in rows]
    lengths = [len(model.tokenizer(t, truncation=False)['input_ids']) for t in paragraphs]
    start = time.perf_counter()
    q = model.encode(queries, batch_size=32, normalize_embeddings=True, show_progress_bar=True)
    p = model.encode(paragraphs, batch_size=32, normalize_embeddings=True, show_progress_bar=True)
    embedding_seconds = time.perf_counter() - start
    scores = np.full((len(rows), max(counts)), np.nan)
    offset = 0
    for i, count in enumerate(counts):
        scores[i, :count] = p[offset:offset+count] @ q[i]
        offset += count
    np.save(out / 'scores.npy', scores)
    enc = tiktoken.get_encoding('o200k_base')
    enc.encode('warmup')
    manifest = dict(dataset=dataset_id, dataset_revision=data_rev, config='distractor',
                    source_split='validation', source_count=len(ds), seed=20260920,
                    tuning_count=100, evaluation_count=200,
                    sample_sha256=hashlib.sha256(serialized.encode()).hexdigest(),
                    encoder=model_id, encoder_revision=model_rev, device='cpu',
                    torch_threads=4, max_sequence_length=model.max_seq_length,
                    truncated_paragraphs=sum(n > model.max_seq_length for n in lengths),
                    paragraph_count=len(paragraphs), candidate_counts={str(n):counts.count(n) for n in sorted(set(counts))},
                    embedding_seconds=embedding_seconds,
                    platform=platform.platform(), machine=platform.machine(),
                    python=platform.python_version(), prompt_tokenizer='o200k_base',
                    generation_model='gpt-4.1-mini-2025-04-14')
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2), flush=True)

if __name__ == '__main__':
    main()
