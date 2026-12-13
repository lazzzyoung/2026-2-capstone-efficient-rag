# TAA-k on frozen CAR MultiHop-RAG Top-40 candidates

Status: **independent, explicitly interpreted implementation; not official reproduction**.
No LLM calls, embeddings, new retrieval, training or GPU rental are required.

## Reproduce

From the project root:

```sh
experiments/car/.venv/bin/python -m unittest discover -s experiments/taak -p 'test_*.py' -v
experiments/car/.venv/bin/python experiments/taak/compare.py --limit 10
experiments/car/.venv/bin/python experiments/taak/compare.py
experiments/car/.venv/bin/python experiments/taak/analyze.py
```

`--limit` writes to `results/pilot`; a full run writes to `results/full`.
A full run is sequential to keep selector timing comparable. It does not modify
CAR data/results. Progress and candidate-fit diagnostics are flushed per query.
A completed run writes a CSV with five methods for every query.

## Inputs and protocol

- `../car/results/multihop_top40/retrievals.jsonl`: exact 2,189 query IDs,
  descending cosine scores, Top-40 chunk IDs, and gold chunk alternatives.
- `../car/multihop_data/cache/chunks.jsonl`: unchanged candidate text.
- Same prompt constructor and `o200k_base` token estimator as CAR.
- All methods receive the same ordering. The selectors only access score arrays.
- Null queries and unmappable gold facts remain excluded as in the CAR run.
- Fixed Top-16/20/40, original CAR, and interpreted TAA-k are timed in the same
  process with one numerical-library thread, after warmup. Method order rotates.
- One timed call per method/query; these are observational selection latencies,
  not end-to-end API latency or a repeated hardware benchmark.
- Input/code SHA256 hashes, runtime versions and assumptions are in manifest.json.

## Source audit and explicit deviations

Paper: https://arxiv.org/html/2606.11907v1 (Algorithm 1 and equations 1,3,5,6,7).
Official repository linked by the paper: https://anonymous.4open.science/r/pkdd2026taak
Both repository page and metadata endpoint returned `{"error":"not_connected"}`
on 2026-10-06. Saved raw responses are in `sources/`; no official code was obtained.
No accessible later arXiv version or author-maintained alternative was verified.

1. The paper defines descending y, increasing x, then argmax(y-x). This is
   mathematically at rank 1 for every nonconstant sorted score sequence. Tests
   and a per-query literal-knee diagnostic demonstrate this. The main independent
   implementation instead uses positive deviation from the **descending chord**,
   1-x-y with x=(rank-1)/(N-1). This is our interpretation, not an author-approved fix.
2. Paper equation 3 gives s_i-s_k for i>k, hence nonpositive values, while calling
   them reflected GPD excesses. We use s_k-s_i, which is nonnegative.
3. SciPy GPD MLE uses fixed location zero and unconstrained shape. The paper's
   theoretical negative-shape assumption is not an optimizer specification.
   Shape estimates and invalid fits are logged. Estimates below -1 can have
   endpoint-related nonregular MLE behavior; they are a numerical limitation,
   not evidence that the theory's assumptions hold.
4. We minimize the CVM integral in equation 5: W²/m, where m is tail size.
   The common sample-scaled W² statistic gives a different comparison when m
   changes. `analyze.py` reports this sensitivity without retuning the main run.
5. Window delta=ceil(sqrt(N*ln(N))), minimum tail size=5, inclusive k window,
   k>=1, earliest exact tie. Flat/short input or all-invalid fits keeps everything.
6. Tail samples are divided by their positive maximum before MLE for numerical
   conditioning. Affine score invariance is tested.

Numerical documentation:
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.genpareto.html
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.cramervonmises.html

## How to interpret results

This is a **MultiHop-RAG application test**, not the paper's WebQuestions,
2WikiMultiHopQA and MuSiQue benchmark reproduction. Evidence preservation is
not answer accuracy. Prompt token counts are estimates, not billed API usage.
Do not say the official TAA-k algorithm is faster/slower/better/worse based on
this implementation. The useful conclusions concern this pipeline, its explicit
assumptions, and the behavior of a score-distribution-based selector.

Before claiming faithful TAA-k reproduction, obtain author code or clarification
of the knee/excess signs, GPD fitting constraints and CVM scaling convention.
Do not tune thresholds on this already-inspected evaluation set. Use a separate
fixed development/evaluation split for future modifications.
