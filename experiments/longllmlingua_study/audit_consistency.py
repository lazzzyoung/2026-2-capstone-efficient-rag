"""Check the current pilot against frozen prior controls, without rerunning models."""
from pathlib import Path
import hashlib,json,math
import numpy as np
ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parents[1]
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 protocol=read(ROOT/'protocol.json');summary=read(ROOT/'evaluation/summary.json')
 rows=[json.loads(line) for line in (ROOT/'evaluation/details.jsonl').read_text().splitlines()]
 fixed=read(ROOT/'evaluation/fixed_topk.json')
 prior_path=PROJECT/'experiments/car_study/results/fixed_topk.npz'
 prior=np.load(prior_path);idx={int(q):i for i,q in enumerate(prior['query_ids'])}
 ids=protocol['sampling']['evaluation_ids'];methods=['base25','reduced25','base50','reduced50']
 assert len(ids)==24 and not set(ids)&set(protocol['sampling']['development_ids'])
 assert len(rows)==96 and {(r['query_id'],r['method']) for r in rows}=={(q,m) for q in ids for m in methods}
 assert len(fixed)==960
 assert {(r['query_id'],r['k']) for r in fixed}=={(q,k) for q in ids for k in range(1,41)}
 for r in fixed:
  i=idx[r['query_id']];k=r['k']-1
  for old,new in [('tokens','prompt_tokens'),('all_evidence','all_gold_exact'),('fact_recall','mean_gold_exact_recall')]:
   assert math.isclose(float(prior[old][i,k]),r[new],abs_tol=1e-9,rel_tol=0),(r['query_id'],r['k'],new)
 for m in methods:
  rr=[r for r in rows if r['method']==m];v=summary['methods'][m]
  for key in ['prompt_tokens','compression_seconds','coarse_documents','all_gold_exact','mean_gold_exact_recall','gold_token_coverage']:
   assert math.isclose(v[key],float(np.mean([r[key] for r in rr])),abs_tol=1e-9,rel_tol=0)
  assert math.isclose(v['compression_seconds_p95'],float(np.percentile([r['compression_seconds'] for r in rr],95)),abs_tol=1e-9,rel_tol=0)
  controls=summary['controls'][m]
  for key in ['coarse_count_floor','coarse_count_ceil','coarse_count_nearest','token_below','token_above']:
   assert str(controls[key]) in summary['fixed']
 assert summary['protocol_sha256']==sha(ROOT/'protocol.json')
 for path,digest in protocol['provenance'].items():assert sha(PROJECT/path)==digest,path
 assert read(ROOT/'pilot/trace_audit.json')['exact_native_output_match']
 assert read(ROOT/'pilot/variant_audit.json')['native_equals_instrumented']
 assert read(ROOT/'pilot/metric_checks.json')['full_text_matches_retrieval_upper_bound']
 result={
  'status':'passed','scope':'existing artifacts; no new compression or timing execution',
  'fixed_control_rows_checked':len(fixed),'fixed_metric_cells_checked':len(fixed)*3,
  'fixed_controls_equal_prior_car':True,'evaluation_rows':len(rows),'evaluation_queries':len(ids),
  'aggregate_means_and_time_p95_verified':True,'input_provenance_verified':True,
  'official_output_equivalence_verified':True,'development_evaluation_disjoint':True,
  'shared_process':['paper and implementation provenance','frozen common candidates and prompt token counting','baseline evaluation','single-parameter modification hypothesis','paired outcomes','fixed-k and actual-token controls','failure examples','project implications'],
  'differences':[
   {'item':'quality sample','prior':'CAR/TAA-k/RECOMP: 2189 queries','current':'24 fixed balanced queries; 4 separate development queries','status':'pilot only; full evaluation not run'},
   {'item':'timing','prior':'32 queries, 3 repeats, per-query median, CPU 1 thread','current':'24 queries, 1 run per setting, CPU 4 threads','status':'provisional; not a matched cross-method speed comparison'},
   {'item':'evidence scoring','prior':'whole chunks or selected source sentence spans','current':'source-specific original token tracing plus exact normalized fact text','status':'adapted to token deletion; full-text upper bound validated; neither is answer accuracy'},
   {'item':'original paper reproduction','prior':'method-specific application studies; routing evaluated separately','current':'official LongLLMLingua with GPT-2 on CPU instead of main-paper LLaMA-2-7B-Chat','status':'not full paper reproduction'}],
  'inputs_sha256':{str(p.relative_to(PROJECT)):sha(p) for p in [prior_path,ROOT/'protocol.json',ROOT/'evaluation/details.jsonl',ROOT/'evaluation/fixed_topk.json',ROOT/'evaluation/summary.json']}}
 (ROOT/'evaluation/consistency_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 print(json.dumps({k:v for k,v in result.items() if k not in ['inputs_sha256','shared_process','differences']},ensure_ascii=False))
if __name__=='__main__':main()
