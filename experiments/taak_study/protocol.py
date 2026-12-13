"""Freeze this exploratory one-factor TAA-k intervention before outcomes are computed."""
import json,hashlib,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parent;EXP=ROOT.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[EXP/'taak/taak.py',EXP/'taak/sources/official/TAA-k.py',EXP/'taak/sources/official/reranker.py',EXP/'taak/results/full/per_query.csv',EXP/'taak/results/full/details.jsonl',EXP/'car/results/multihop_top40/retrievals.jsonl',EXP/'car/multihop_data/cache/chunks.jsonl',EXP/'car_study/results/fixed_topk.npz']
p=dict(id='TAA-k-full-window-2026-10-07',created_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 status='Exploratory: previously inspected 2189 queries; not fresh-test confirmation or official paper reproduction.',
 scope='TAA-k only; original implementation audit, one change, hypothesis assessment, project implication; no LLM answer generation, new retrieval, further variants or combinations.',
 observation='Original knee=1 for 1531/2189 queries; radius=8 permits cutoff 1..9. All evidence 257/2189 versus Top10 281/2189 at almost identical mean tokens.',
 question1='Does expanding the cutoff search recover gold evidence that was outside the original window?',
 question2='Does any gain remain useful after accounting for extra prompt tokens and selector computation?',
 intervention=dict(only_change='candidate cutoff search bounds',original='knee +/- floor(sqrt(N*log10(N)))',variant='full legal range 1..N-5 (1..35 for N=40)',unchanged=['knee helper retained','same official evtCvmWindowTruncation function','same raw scores and ranking','same genpareto.fit(loc=0) call: loc is an initial value, not fixed','same sample-scaled CvM statistic','same first strict-minimum tie and exception fallback','same n>=5 tail requirement','same prefix output']),
 expected='A wider window can reach later evidence and may recover losses; fitting more candidates must cost more. It may also choose earlier cutoffs and lose previously kept evidence.',
 fixed=dict(queries=2189,topN=40,retriever='MiniLM cosine',chunk_tokens=256,overlap_tokens=32,precision='stored float32 scores converted to float64',threads=1,seed=20261007,bootstrap=10000),
 controls=dict(fixed_topk='reuse audited CAR study Top1..40 exact prompt/evidence arrays',raw='reconstruct unchanged local-window selection from same full-window fit trace for all queries; direct replay on a seeded sample',timing='32 seeded questions, two methods, three repeats, per-query median, alternated order, warmed; inference/LLM excluded'),
 decisions=dict(question1='Recovery mechanism observed if >=1 query with all gold in Top40 has required cutoff beyond original effective max, within expanded max, and becomes fully retained; report count, denominator and net wins/losses, not universal proof.',
 retention_gain='Gain supported in this sample only if paired 95% bootstrap lower bound on all-evidence difference is >0; otherwise report uncertainty/no gain.',
 practical='Use fixed-k curve to bracket expanded mean prompt tokens. Predefined conservative comparison is nearest fixed-k with mean tokens <= expanded method. If paired 95% lower bound of retention difference vs this cheaper fixed-k is <=0, do not claim an efficiency advantage. Time is separately reported, no hidden waiver.',
 interpolation='Adjacent fixed-k interpolation is descriptive, not an executed method.',
 stop='One variant only. Preserve negative outcomes; do not modify knee orientation, GPD location, score statistic, minimum cutoff, tail size or retrieval after seeing results.'),
 limitations=['Top40 all-gold ceiling 869/2189; cutoff<=35 additionally limits recoverability','Need distinguish candidate-window reachability from chosen-cutoff success','Original dataset/encoder/relevance labels differ','Gold retention is not answer accuracy; copied news topics are not independent','Wider-window variant removes TAA-k localization benefit and is a diagnostic ablation, not author-endorsed improvement'],
 provenance={str(x.relative_to(EXP)):sha(x) for x in inputs})
path=ROOT/'protocol.json'
if path.exists():raise RuntimeError('Preserve frozen protocol')
path.write_text(json.dumps(p,ensure_ascii=False,indent=2));print(path)
