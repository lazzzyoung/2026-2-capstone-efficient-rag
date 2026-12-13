"""Freeze a prospective analysis protocol before this new MultiHop ablation runs."""
import json,hashlib,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parent;CAR=ROOT.parent/'car'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
protocol=dict(
 id='CAR-rank-scaling-2026-10-07',created_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 scope='One-paper cycle: analysis, baseline audit, one-factor intervention, hypothesis assessment, application meaning. No generation; no other method changes.',
 sequential_plan=['CAR','TAA-k','RECOMP','DPS','LongLLMLingua','Adaptive-RAG','shared answer generation evaluation','application and combination decisions'],
 study_status='Exploratory: 2189 queries and raw results already inspected; rank-normalized variant previously explored on HotpotQA. Not an untouched holdout or novel algorithm.',
 observation='Raw CAR selects 20/40 chunks for 2150/2189 queries and 2 clusters for every query.',
 hypothesis_mechanism='The raw rank coordinate dominates Euclidean geometry; equal-range rank scaling reduces near-constant cutoffs.',
 hypothesis_utility='Equal-range scaling saves at least 5% mean prompt tokens while losing no more than 2 percentage points in all-gold-fact retention.',
 intervention=dict(only_change='rank coordinate r -> (r-1)/(N-1)',baseline='(minmax distance, raw rank 1..N)',variant='(minmax distance, normalized rank 0..1)',implementation='existing car.select(normalize_rank=True) sensitivity branch; no modification to original car.py'),
 fixed=dict(dataset='frozen MultiHop-RAG',queries=2189,candidates=40,retrieval='all-MiniLM-L6-v2 cosine',chunk_tokens=256,overlap_tokens=32,distance='float32 1-score, then float64; per-query minmax',clustering='KMeans K=2..20, n_init=10, random_state=42',selection='highest silhouette; gap/maxgap + first_rank/N; cutoff before best boundary',prompt='existing CAR prompt(), o200k_base',threads=1),
 controls=dict(fixed_top_k=list(range(1,41)),baseline='stored raw CAR on all 2189; exact replay on 64 seeded query indices',timing='64 seeded queries, raw/normalized alternated, three calls each, per-query median; separate warmup; selection only',seed=20261007,bootstrap_resamples=10000),
 decision_rules=dict(
  H1='Supported if share cutoff=20 drops >=10 percentage points AND cutoff SD increases >=2x. Also report variance shares, changed cutoff fraction and cluster distributions. Operational diagnostic, not a universal theorem.',
  H2='Supported if mean prompt tokens reduce >=5% AND lower bound of paired 95% bootstrap CI for all-evidence difference is >= -0.02; rejected if saving<5% OR upper bound<-0.02; otherwise inconclusive.',
  conditional='Also report all-evidence retention among 869 Top40-success queries; no separate tuning.',
  fixed_comparator='Adjacent fixed-k points bracketing normalized mean prompt tokens; linear interpolation is descriptive frontier reference, NOT a deployed method. Also show complete fixed-k curve.',
  stop='Run this one intervention, report supported/unsupported/inconclusive; do not tune further to force a positive result.'),
 metrics=['all_gold_fact_retention','mean_fact_recall','prompt_tokens','selected_chunks','cutoff_distribution','cluster_distribution','selector_latency','paired_wins_losses','retrieval_vs_selection_failures'],
 limitations=['No answer EM/F1, actual API charges or end-to-end latency','Exact source-specific gold fact matching is not semantic sufficiency','Top40 ceiling only 869/2189','One dataset/retriever and fixed KMeans seed; bootstrap does not repair data reuse or overlapping topics'],
 provenance={str(p.relative_to(ROOT.parent)):sha(p) for p in [CAR/'car.py',CAR/'run.py',CAR/'results/multihop_top40/retrievals.jsonl',CAR/'multihop_data/cache/chunks.jsonl',ROOT.parent/'taak/results/full/per_query.csv',ROOT.parent/'taak/results/full/details.jsonl']})
path=ROOT/'protocol.json'
if path.exists():raise RuntimeError('Protocol already frozen; preserve it rather than overwrite.')
path.write_text(json.dumps(protocol,ensure_ascii=False,indent=2));print(path)
