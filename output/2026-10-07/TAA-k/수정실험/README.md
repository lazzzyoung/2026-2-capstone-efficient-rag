# TAA-k single-paper cycle: widen only the cutoff search window

The original author's selector is tested on the frozen 2,189 MultiHop-RAG Top-40 questions. The only intervention removes the knee-localized cutoff bounds and searches every legal cutoff, 1..35. This is a diagnostic ablation, not a new author-endorsed TAA-k implementation. Answer generation and other papers are out of scope.

## Frozen protocol and code

`protocol.json` records questions, expected effects, controls, decision rules and prior exposure before this run. `protocol.py` refuses to overwrite it. The original `../taak/taak.py` and official source files are unchanged.

`variant.py` calls the unchanged official `evtCvmWindowTruncation(scores, 1, N, 1)` instead of its knee-localized bounds. The code still requires five points in the tail, so the largest tested cutoff is N-5. The original knee calculation is retained for diagnostics. GPD fitting, `loc=0` initial guess, CvM sample-scaled statistic, first strict minimum and exception fallback are identical.

Trace mode loads the exact same function body and uses transparent proxies to record its fit parameters and statistics. For each question the original cutoff is reconstructed from the corresponding subset of trace records. Every reconstructed cutoff and all baseline metrics must match stored official results. A deterministic 32-query sample directly replays the uninstrumented original selector. Timing then uses uninstrumented original and expanded selectors, three repetitions each, alternating order.

## Run

```sh
experiments/car/.venv/bin/python experiments/taak_study/test_variant.py
experiments/car/.venv/bin/python experiments/taak_study/run_study.py
experiments/car/.venv/bin/python experiments/taak_study/analyze.py
experiments/car/.venv/bin/python experiments/taak_study/validate.py
experiments/car/.venv/bin/python experiments/taak_study/plots.py
python3 scripts/build_readable_reports.py
```

The runner writes only `taak_study/results`. It reuses the complete, previously audited fixed Top1..40 token and evidence arrays from CAR's single-paper cycle. All files are matched by exact question IDs and SHA256 hashes.

## Interpretation

- Main report: `../../output/2026-10-07/TAA-k/index.html`.
- Plain wording separates the original paper's claim, our baseline application, our modification prediction and observed outcomes.
- Original paper uses WebQuestions, 2WikiMultiHopQA and MuSiQue, different embeddings and answer-string relevance labels. Here the metric is strict source-specific gold fact retention.
- 1,320 questions lack complete gold evidence in Top40 before selection. The minimum-tail rule additionally prevents cutoffs 36..40. Neither is silently removed from the denominator.
- An expanded window can choose an earlier cutoff too; it does not simply impose a larger minimum k.
- More retained evidence at more prompt tokens does not itself establish efficiency. The protocol compares against a cheaper neighboring fixed-k point and reports the complete fixed-k curve. Interpolation is descriptive, not an executed selector.
- Single-thread CPU timing excludes retrieval, token construction and generation. The wider range intentionally sacrifices the paper's localization speed benefit.
- Data were previously inspected. Bootstrap intervals do not fix exploratory data reuse or correlated news topics. A later independent evaluation and common LLM answer test are still needed.

Source: https://arxiv.org/html/2606.11907v1. Original author code is preserved in `../taak/sources/official`; no API endpoint or credential-containing driver is executed.
