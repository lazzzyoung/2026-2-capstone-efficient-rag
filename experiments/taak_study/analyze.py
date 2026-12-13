import json,csv,statistics,collections
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results';EXP=ROOT.parent
readlines=lambda p:[json.loads(x) for x in p.read_text().splitlines()]
def main():
 protocol=json.loads((ROOT/'protocol.json').read_text());rows=list(csv.DictReader((OUT/'per_query.csv').open()));traces=readlines(OUT/'traces.jsonl');fixed=np.load(EXP/'car_study/results/fixed_topk.npz');timing=json.loads((OUT/'timing.json').read_text());n=len(traces)
 arrays={};stats={}
 for method in ['taak_official','taak_wide']:
  rr=[r for r in rows if r['method']==method];a={k:np.array([float(r[k]) for r in rr]) for k in ['chunks','prompt_tokens','all_evidence','fact_recall','top40_all_evidence']};arrays[method]=a;eligible=a['top40_all_evidence'].astype(bool);lat=[statistics.median(r[method]) for r in timing['rows']]
  stats[method]={k:float(v.mean()) for k,v in a.items()};stats[method].update(all_evidence_count=int(a['all_evidence'].sum()),all_evidence_given_top40=float(a['all_evidence'][eligible].mean()),selection_failures=int(eligible.sum()-a['all_evidence'].sum()),cutoff_histogram=dict(sorted(collections.Counter(map(int,a['chunks'])).items())),cutoff_le9_count=int(np.sum(a['chunks']<=9)),timing_mean_ms=float(np.mean(lat)),timing_median_ms=float(np.median(lat)),timing_p95_ms=float(np.percentile(lat,95)))
 a,b=arrays['taak_official'],arrays['taak_wide'];eligible=a['top40_all_evidence'].astype(bool);mean_tokens=fixed['tokens'].mean(axis=0);target=b['prompt_tokens'].mean();lower=int(np.flatnonzero(mean_tokens<=target)[-1])+1;upper=int(np.flatnonzero(mean_tokens>=target)[0])+1;weight=0. if lower==upper else float((target-mean_tokens[lower-1])/(mean_tokens[upper-1]-mean_tokens[lower-1]))
 fixed_reference=fixed['all_evidence'][:,lower-1]*(1-weight)+fixed['all_evidence'][:,upper-1]*weight
 rng=np.random.default_rng(protocol['fixed']['seed']);samples={k:[] for k in ['all_evidence','fact_recall','prompt_tokens','conditional_all_evidence','wide_minus_cheaper_fixed','wide_minus_interpolated_fixed']}
 for j in range(0,protocol['fixed']['bootstrap'],100):
  ix=rng.integers(0,n,size=(min(100,protocol['fixed']['bootstrap']-j),n));e=eligible[ix]
  for k in ['all_evidence','fact_recall','prompt_tokens']:samples[k].extend((b[k][ix]-a[k][ix]).mean(axis=1).tolist())
  samples['conditional_all_evidence'].extend((((b['all_evidence'][ix]-a['all_evidence'][ix])*e).sum(axis=1)/e.sum(axis=1)).tolist())
  samples['wide_minus_cheaper_fixed'].extend((b['all_evidence'][ix]-fixed['all_evidence'][:,lower-1][ix]).mean(axis=1).tolist())
  samples['wide_minus_interpolated_fixed'].extend((b['all_evidence'][ix]-fixed_reference[ix]).mean(axis=1).tolist())
 ci={k:np.percentile(v,[2.5,97.5]).tolist() for k,v in samples.items()}
 required=np.array([r['required_cutoff'] for r in traces]);maxima=np.array([r['original_max'] for r in traces]);newly_reachable=(required>maxima)&(required<=35);recovered=newly_reachable&(b['all_evidence']==1)
 outside=np.array([r['wide_cutoff']<max(1,r['original_window']['window_min']) or r['wide_cutoff']>r['original_max'] for r in traces]);wins=b['all_evidence']>a['all_evidence'];losses=b['all_evidence']<a['all_evidence'];failed=[r for t in traces for r in t['trace'] if r.get('statistic') is None]
 bytype={}
 for qt in sorted({r['question_type'] for r in rows}):
  bytype[qt]={}
  for method in arrays:
   rr=[r for r in rows if r['method']==method and r['question_type']==qt];bytype[qt][method]=dict(n=len(rr),all_evidence=statistics.mean(float(r['all_evidence']) for r in rr),prompt_tokens=statistics.mean(float(r['prompt_tokens']) for r in rr),chunks=statistics.mean(float(r['chunks']) for r in rr))
 def fx(k):return dict(k=k,prompt_tokens=float(mean_tokens[k-1]),all_evidence=float(fixed['all_evidence'][:,k-1].mean()),all_evidence_count=int(fixed['all_evidence'][:,k-1].sum()),fact_recall=float(fixed['fact_recall'][:,k-1].mean()))
 summary=dict(n=n,methods=stats,paired_ci95=ci,prompt_token_change_relative=float(target/a['prompt_tokens'].mean()-1),latency_ratio=stats['taak_wide']['timing_mean_ms']/stats['taak_official']['timing_mean_ms'],pair_counts=dict(wide_only_success=int(wins.sum()),original_only_success=int(losses.sum()),both_success=int(np.sum((a['all_evidence']==1)&(b['all_evidence']==1))),both_failure=int(np.sum((a['all_evidence']==0)&(b['all_evidence']==0)))),mechanism=dict(original_window_can_retain_all=int(np.sum(required<=maxima)),expanded_window_can_retain_all=int(np.sum(required<=35)),top40_can_retain_all=int(eligible.sum()),newly_reachable_questions=int(newly_reachable.sum()),newly_reachable_recovered=int(recovered.sum()),newly_reachable_not_recovered=int((newly_reachable&~recovered).sum()),wide_outside_original_window=int(outside.sum()),knee1_questions=int(np.sum([r['original_window']['knee']==1 for r in traces])),knee1_wide_cutoff_gt9=int(np.sum([(r['original_window']['knee']==1 and r['wide_cutoff']>9) for r in traces])),invalid_fit_candidates=len(failed),full_fit_candidates=n*35,original_mean_fit_candidates=float(np.mean([r['original_max']-max(1,r['original_window']['window_min'])+1 for r in traces])),wide_mean_fit_candidates=35),fixed_reference=dict(lower=fx(lower),upper=fx(upper),weight=weight,interpolated_all_evidence=float(fixed_reference.mean()),wide_minus_cheaper=float(b['all_evidence'].mean()-fixed['all_evidence'][:,lower-1].mean())),decisions=dict(recovery_observed=bool(recovered.any()),retention_gain_clear_in_sample=ci['all_evidence'][0]>0,efficiency_advantage_over_cheaper_fixed=ci['wide_minus_cheaper_fixed'][0]>0),by_question_type=bytype)
 queries=readlines(EXP/'car/results/multihop_top40/retrievals.jsonl');examples=[]
 for label,mask in [('new_window_recovers_evidence',recovered),('original_only_success',losses),('more_tokens_still_missing_gold',(required<=35)&(b['all_evidence']==0)&(b['chunks']>a['chunks'])),('both_success_fewer_chunks',(a['all_evidence']==1)&(b['all_evidence']==1)&(b['chunks']<a['chunks']))]:
  ids=np.flatnonzero(mask)
  if not len(ids):continue
  i=int(ids[0]);q=queries[i];candidate_ids=[x['chunk_id'] for x in q['top40']]
  examples.append(dict(label=label,query_id=q['query_id'],question=q['query'],answer=q['answer'],question_type=q['question_type'],top40=q['top40'],gold_fact_ranks=[[j+1 for j,cid in enumerate(candidate_ids) if cid in opt] for opt in q['gold_fact_chunk_options']],original_cutoff=int(a['chunks'][i]),wide_cutoff=int(b['chunks'][i]),original_window=traces[i]['original_window'],required_cutoff=int(required[i]),trace=traces[i]['trace']))
 (OUT/'summary.json').write_text(json.dumps(summary,indent=2));(OUT/'examples.json').write_text(json.dumps(examples,ensure_ascii=False,indent=2));(OUT/'fixed_topk_summary.json').write_text(json.dumps([fx(k) for k in range(1,41)],indent=2));print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
