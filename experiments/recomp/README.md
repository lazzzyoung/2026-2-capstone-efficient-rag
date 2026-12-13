# RECOMP extractive comparison on frozen MultiHop-RAG Top-40

Official pretrained HotpotQA extractive compressor applied to the exact 2,189 queries and retrieved candidates previously evaluated with CAR and TAA-k. This is a cross-dataset application experiment, not a reproduction of the original paper's downstream QA results.

## Scope

- Official model: `fangyuan/hotpotqa_extractive_compressor`, revision `25d11ad98ac802590c903af50d8735049679e8ef`.
- Official repository: https://github.com/carriex/recomp, commit `51d4432151efb3275257a9407dc71d1e5ec6634d`; source in `../recomp-source`.
- Paper: https://arxiv.org/abs/2310.04408; v1 Table 2 uses two extractive sentences for HotpotQA.
- Primary setting: top 2 sentences; predeclared sensitivity: 4, 8, 16 sentences.
- Additional project settings: prefixes within 2,905 / 5,746 prompt tokens. These approximate the existing TAA-k / CAR **global mean** token usage, not per-query matched budgets, and are not original paper settings.
- No abstractive model, retraining, answer generation, LLM API calls, rented GPUs, selector combinations, or improvement interventions.

## Implementation

`common.py` loads the official `mean_pooling` function unchanged through AST extraction. `selector.py` applies masked mean pooling to AutoModel token embeddings and raw query–sentence dot products; no unit normalization. AutoTokenizer defaults to 512 tokens as in the official scoring script, not the separate SentenceTransformer configuration. `benchmark.py` compares the unmodified official scoring function against batched/cached inference, including all candidate scores on the timing sample.

Sentence splitting uses pysbd 0.3.4 (`clean=False`, `char_span=True`) on existing chunk bodies. Existing chunk boundaries are preserved, so some units are fragments at chunk edges. No gold data is used for segmentation, scoring, ranking, or budget choice. Sentence spans retain source chunk/title provenance. Identical text shares one cached vector, but **duplicate candidate occurrences remain selectable**; there is no hidden deduplication. Stable score ties follow retrieved chunk order, then sentence order.

The same CAR prompt function is reused. Each selected sentence is an individual `Document i: title` entry; full prompt token counts include instructions, question, labels, and repeated titles. This serialization is a project adaptation, not the paper's original prompt. Token counts use o200k_base and are estimates, not billed API usage. Higher-budget selection takes the longest contiguous sentence-score prefix fitting the budget; it does not skip sentences.

## Evaluation

The exact gold fact must remain in text from the correct source article, with punctuation/whitespace normalization inherited from CAR evaluation. Adjacent selected spans can reconstruct a fact split by sentence boundaries; missing spans cannot be bridged. This is a strict evidence-preservation proxy, not answer accuracy or semantic adequacy. Different sentences can contain a valid answer while failing this metric.

All-sentence candidate ceilings match the original Top-40 per-query metrics on all 2,189 queries. Top-40 contains every mapped gold fact for only 869 queries. The remaining 1,320 queries have retrieval-stage omissions. Original exclusion of 301 null queries and 66 queries with unmappable gold facts is preserved.

CPU timing separates offline sentence encoding from online query encoding, scoring, and sorting. Full-run cached timings include separate packing measurements. `benchmark.py` uses 16 deterministic questions (seed 20261006) to measure CAR, TAA-k, and RECOMP with/without sentence-vector cache in one process. Model loading, retrieval, generation, and budget packing are excluded from this sampled comparison. Torch uses four CPU threads; BLAS uses one. There is one warmed observation per sampled method/query; this is not a service latency benchmark.

## Reproduce

Use `../car/.venv/bin/python`; installed package versions are in `requirements-lock.txt`. Model weights and frozen retrievals are already available locally; no credentials required.

```sh
experiments/car/.venv/bin/python experiments/recomp/test_selector.py
experiments/car/.venv/bin/python experiments/recomp/prepare.py
experiments/car/.venv/bin/python experiments/recomp/check_ceiling.py
experiments/car/.venv/bin/python experiments/recomp/evaluate.py
experiments/car/.venv/bin/python experiments/recomp/benchmark.py
experiments/car/.venv/bin/python experiments/recomp/validate_outputs.py
experiments/car/.venv/bin/python experiments/recomp/report.py
```

`prepare.py` rebuilds the sentence cache. `evaluate.py` overwrites only RECOMP outputs, not previous experiments. Run timing steps sequentially without concurrent heavy computation. Full selection evaluation ran October 6, 2026; sampled latency and report finalization ran October 7.

## Artifacts

- `results/RECOMP_CAR_TAAk_비교분석.html`: Korean findings, comparison, limitations, examples, source links.
- `results/per_query.csv`: 13,134 method/query measurements.
- `results/summary.json`: aggregates and input/model provenance.
- `results/rankings.jsonl`: complete sentence score ranking per query.
- `results/details.jsonl`: selected sentence IDs and per-fact preservation.
- `results/analysis.json`: paired wins/losses and question-type results.
- `results/examples.json`: deterministic success/failure examples.
- `results/latency.json`: timing sample, parity checks, raw measurements.
- `results/validation.json`: output validation and source hashes.
- `cache/manifest.json`: immutable input/model hashes and preprocessing costs.

Further model development and combination experiments await the next user request.
