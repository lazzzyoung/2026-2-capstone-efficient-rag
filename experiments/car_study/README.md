# CAR single-paper research cycle: rank scaling

This study freezes the experimental criteria, audits the existing CAR baseline, changes one coordinate scale, evaluates the hypothesis, and records its application meaning. Other papers and LLM answer generation are not executed.

## Reproduce

From the workspace root, using the existing CAR virtual environment:

```sh
# protocol.json is already frozen. Do not overwrite/recreate it.
experiments/car/.venv/bin/python experiments/car_study/run_study.py
experiments/car/.venv/bin/python experiments/car_study/analyze.py
experiments/car/.venv/bin/python experiments/car_study/validate.py
experiments/car/.venv/bin/python experiments/car_study/plots.py
experiments/car/.venv/bin/python experiments/car_study/report.py
```

`run_study.py` overwrites only `car_study/results`, never original CAR or TAA-k artifacts. `protocol.py` is the original protocol creation script and intentionally refuses to overwrite an existing protocol. Package versions are recorded in `requirements-lock.txt`; matplotlib is needed only for figures.

## Implementation and controls

- Original selector remains `../car/car.py`.
- The existing `normalize_rank=True` sensitivity branch changes only rank `r` to `(r-1)/(N-1)`. This branch was previously explored on HotpotQA; this is a controlled MultiHop experiment, not a newly invented method.
- Distances follow the original float32 `1-score`, then float64 and minmax normalization. KMeans K=2..20, n_init=10, seed 42, silhouette selection, boundary formula and prefix selection remain unchanged.
- All 2,189 frozen questions/Top-40 inputs and source hashes are audited.
- Original CAR metrics are independently recomputed and checked on all questions. On 64 indices fixed before the experiment, exact raw selector output dictionaries are replayed and compared.
- The normalized selector runs on all questions. Top-1..40 metrics and exact common prompt token counts are measured, giving 87,560 fixed-k question rows.
- Paired latency: 64 seeded questions, three calls per method, per-question median, alternating order, one numerical thread. No retrieval, prompt construction or LLM time included.
- Paired question bootstrap: 10,000 resamples, seed 20261007. This describes sampling uncertainty within the already-inspected dataset; it does not correct for post-hoc data reuse or overlapping news topics.

## Decision rules and outcomes

See immutable `protocol.json` for the rules written before this run. H1 is supported: raw rank coordinate scale influences nearly constant selection. H2 is not supported: token reduction is accompanied by evidence loss greater than the predeclared tolerance. No additional variants were tried after this negative finding.

A fixed-k curve and adjacent-point interpolation give descriptive budget references. Interpolation is not a separately executed adaptive selector. Exact source-specific gold fact retention is not answer accuracy or semantic sufficiency.

The paper's Algorithm 1 uses raw rank while section 5.4 refers to scaled index/distance pairs. Rank normalization is reported as an implementation sensitivity rather than a confirmed bug fix or official reproduction.

## Outputs

- `../../output/2026-10-07/CAR/index.html`: plain-language report, paper-versus-our-results comparison, and modification findings. The old `results/CAR_분석_수정실험_가설검증.html` link redirects here.
- `../../output/2026-10-07/index.html`: dated entry page for all six methods.
- `report.py` delegates to `../../scripts/build_readable_reports.py`; publication copies existing evidence and does not run experiments.
- `protocol.json`: prospective operational thresholds and hypotheses, with prior data exposure disclosed.
- `results/per_query.csv`: 4,378 paired method/query records.
- `results/details.jsonl`: cluster labels, silhouette and boundary scores per method/query.
- `results/fixed_topk.npz`: 2,189×40 token/evidence arrays.
- `results/summary.json`: results, bootstrap intervals, hypothesis assessments and type breakdowns.
- `results/timing.json`, `examples.json`, `manifest.json`, `validation.json`: evidence and audit trail.
- `results/*.png`, `results/*.svg`: standalone figures.

Source: https://arxiv.org/html/2511.14769v1, sections 4–5. CAR is an independent Algorithm 1 implementation; the original CDP environment and paper results are not reproduced.
