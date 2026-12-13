# RECOMP one-factor study, 2026-10-07

Same frozen 2,189 questions / Top-40. Official pretrained extractive scorer and stored rankings remain unchanged. Filter exact duplicates only within the same source article, keeping the first highest-ranked occurrence, before the existing prefix/budget selection. Cross-source repetitions are preserved. No retraining or LLM answer generation.

Primary comparison: original vs filtered, prompt budget 5746. Secondary budget 2905 and fixed sentence counts 2/4/8/16 were declared before execution. The protocol records reuse of previously inspected data; not an untouched test set. Shared chunk baselines Top40/20/10/5, nearest actual-token controls, and fixed sentence counts at the observed mean are reported. Sentences and chunks are never treated as interchangeable units.

Run with `experiments/car/.venv/bin/python`, from project root:

```sh
experiments/car/.venv/bin/python experiments/recomp_study/run_study.py
experiments/car/.venv/bin/python experiments/recomp_study/analyze.py
experiments/car/.venv/bin/python experiments/recomp_study/benchmark.py
experiments/car/.venv/bin/python experiments/recomp_study/validate.py
experiments/car/.venv/bin/python experiments/recomp_study/plots.py
python3 scripts/build_readable_reports.py
python3 scripts/check_readable_reports.py
```

Run benchmarks sequentially without other heavy work. Timing includes online query encoding, cached sentence scoring/sorting, filtering, budget packing; excludes retrieval, offline sentence encoding, model load, final prompt construction and answer generation. Sentence cache preparation previously cost ~415s, separately disclosed.

`summary.json`, `per_query.csv`, `details.jsonl`, `timing.json`, `validation.json`, `manifest.json` and plots are published under `output/2026-10-07/RECOMP/수정실험`. Original RECOMP outputs are preserved. Strict source-span evidence metrics are held fixed; this proxy does not measure semantic sufficiency or generated-answer accuracy.
