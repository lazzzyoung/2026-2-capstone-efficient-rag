# TAA-k official selector on CAR's frozen Top-40 candidates

The author's **unchanged selector functions** are used. This is a MultiHop-RAG
application comparison, not reproduction of the paper's original datasets/results.
No LLM calls, embedding requests, new retrieval, GPU rental or training are needed.

## Run

From the project root:

```sh
experiments/car/.venv/bin/python -m unittest discover -s experiments/taak -p 'test_*.py' -v
experiments/car/.venv/bin/python experiments/taak/compare.py --limit 10
experiments/car/.venv/bin/python experiments/taak/compare.py
experiments/car/.venv/bin/python experiments/taak/analyze.py
```

`--limit` writes pilot outputs. The full run writes `results/full/` and leaves CAR
inputs and results unchanged. See the Korean HTML report there for findings.
`per_query.csv` contains five rows for each query. `details.jsonl` records the CAR
clusters and TAA-k knee/window/cutoff. Source and data hashes are in `manifest.json`.

## Official sources

- Paper: https://arxiv.org/html/2606.11907v1
- Linked repository: https://anonymous.4open.science/r/pkdd2026taak
- File list: https://anonymous.4open.science/api/repo/pkdd2026taak/files
- Selector: https://anonymous.4open.science/api/repo/pkdd2026taak/file/TAA-k.py
- Knee helper: https://anonymous.4open.science/api/repo/pkdd2026taak/file/reranker.py

Retrieved 2026-10-06. The repository landing page/metadata returned
`not_connected`, but the files endpoint and raw files worked. Original bytes
are preserved in `sources/official`. `taak.py` loads only `_knee_detection` and
`evtCvmWindowTruncation` via AST extraction, so unrelated network/API drivers are
not executed. The official processOneQuestion's selector block is compared
against the adapter in tests on deterministic score inputs.

The author README says Python 3.10. Our existing CAR environment uses Python
3.14.7; exact installed numerical library versions are in requirements.lock.txt.
This difference can affect numerical optimizers and is disclosed.

## Preserved code behavior (do not silently substitute paper formulas)

- Knee: argmax(y-(1-x)) + 1; x runs from zero to one.
- Window radius: int(sqrt(N*log10(N))), which is 8 for N=40.
- MIN_TOPN=0, WINDOW_STEP=1; tail length at least 5; cutoff at least 1.
- Tail deficits: scores[k]-scores[k:] in zero-based indexing, including zero.
- `genpareto.fit(exceedances, loc=0)`: location is **not fixed**; loc is an initial
  value. Do not replace it with `floc=0`.
- Minimize `cramervonmises(...).statistic` (sample-scaled statistic), with first
  strict minimum retained and the author's original failure fallback.
- No clipping, smoothing, normalization changes or post-hoc cutoff safeguards
  are added for the valid Top-40 arrays. Input validation is external. Empty
  and singleton handling is only an adapter guard; these do not occur in this run.

Some of these differ from the printed equations. We prioritize the author's
executable implementation and report the differences without claiming a fix.
The early interpreted attempt is archived in `exploratory_interpretation/`;
it was interrupted, is NOT the final implementation, and is excluded from results.

## Fairness and limits

- Exact 2,189 query IDs, cosine scores, Top-40 ordering and gold mappings are
  reused from CAR's retrievals.jsonl. Null/unmappable exclusions remain identical.
- Same CAR prompt constructor and o200k_base token estimator.
- CAR and all fixed baselines are rerun in the same process as TAA-k.
- One numerical-library thread; warmups; method order rotates; one timed
  selector call per method/query. Timing excludes retrieval, token counting
  and answer generation. It is not end-to-end latency or API billing.
- Legacy quality and token results are audited including the separate Top-20 file.
- Gold facts are used only by evaluation, never by selectors.
- Evidence preservation is not answer accuracy. We do not evaluate EM/F1 here.
- The original paper uses WebQuestions, 2WikiMultiHopQA, MuSiQue and different
  embeddings. Our already-truncated Top-40 pool changes the available score tail.
- Future tuning needs a fixed development/evaluation split; this inspected
  evaluation set must not be used to pick improved thresholds.

Numerical definitions:
https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.genpareto.html
https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.cramervonmises.html
