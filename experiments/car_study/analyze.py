"""Apply frozen decision rules; report paired uncertainty without claiming fresh-test generalization."""
import json,csv,math,collections,statistics
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results'
def readlines(p):return [json.loads(x) for x in p.read_text().splitlines()]
def main():
 protocol=json.loads((ROOT/'protocol.json').read_text());rows=list(csv.DictReader((OUT/'per_query.csv').open()));details=readlines(OUT/'details.jsonl');timing=json.loads((OUT/'timing.json').read_text());fixed=np.load(OUT/'fixed_topk.npz');n=len(details)
 groups={m:[r for r in rows if r['method']==m] for m in ['car_raw','car_normalized']};arrays={m:{k:np.array([float(r[k]) for r in rs]) for k in ['chunks','clusters','prompt_tokens','fact_recall','all_evidence','top40_all_evidence']} for m,rs in groups.items()};a,b=arrays['car_raw'],arrays['car_normalized'];eligible=a['top40_all_evidence'].astype(bool)
 stats={}
 for m,rs in groups.items():
  arr=arrays[m];lat=[statistics.median(t[m]) for t in timing['rows']]
  stats[m]={k:float(v.mean()) for k,v in arr.items()};stats[m].update(all_evidence_count=int(arr['all_evidence'].sum()),conditional_all_evidence=float(arr['all_evidence'][eligible].mean()),selection_failures=int(eligible.sum()-arr['all_evidence'].sum()),cutoff_sd=float(arr['chunks'].std()),cutoff_histogram=dict(sorted(collections.Counter(map(int,arr['chunks'])).items())),cluster_histogram=dict(sorted(collections.Counter(map(int,arr['clusters'])).items())),cutoff20_share=float(np.mean(arr['chunks']==20)),timing_mean_ms=float(np.mean(lat)),timing_median_ms=float(np.median(lat)),timing_p95_ms=float(np.percentile(lat,95)))
 # Paired bootstrap: sample question indices identically for all metrics.
 rng=np.random.default_rng(protocol['controls']['seed']);reps=protocol['controls']['bootstrap_resamples'];dist={k:[] for k in ['all_evidence','fact_recall','prompt_tokens','conditional_all_evidence','relative_token_change']}
 for start in range(0,reps,100):
  idx=rng.integers(0,n,size=(min(100,reps-start),n))
  for k in ['all_evidence','fact_recall','prompt_tokens']:dist[k].extend((b[k][idx]-a[k][idx]).mean(axis=1).tolist())
  dist['relative_token_change'].extend((b['prompt_tokens'][idx].mean(axis=1)/a['prompt_tokens'][idx].mean(axis=1)-1).tolist())
  e=eligible[idx];den=e.sum(axis=1);dist['conditional_all_evidence'].extend((((b['all_evidence'][idx]-a['all_evidence'][idx])*e).sum(axis=1)/den).tolist())
 ci={k:[float(x) for x in np.percentile(v,[2.5,97.5])] for k,v in dist.items()}
 saving=1-b['prompt_tokens'].mean()/a['prompt_tokens'].mean();share_drop=stats['car_raw']['cutoff20_share']-stats['car_normalized']['cutoff20_share'];sd_ratio=stats['car_normalized']['cutoff_sd']/stats['car_raw']['cutoff_sd']
 h1=share_drop>=.10 and sd_ratio>=2
 h2='supported' if saving>=.05 and ci['all_evidence'][0]>=-.02 else ('not_supported' if saving<.05 or ci['all_evidence'][1]<-.02 else 'inconclusive')
 fixed_summary=[]
 for k in range(1,41):fixed_summary.append(dict(k=k,prompt_tokens=float(fixed['tokens'][:,k-1].mean()),all_evidence=float(fixed['all_evidence'][:,k-1].mean()),fact_recall=float(fixed['fact_recall'][:,k-1].mean()),all_evidence_count=int(fixed['all_evidence'][:,k-1].sum())))
 target=stats['car_normalized']['prompt_tokens'];lo=max([s for s in fixed_summary if s['prompt_tokens']<=target],key=lambda s:s['k']);hi=min([s for s in fixed_summary if s['prompt_tokens']>=target],key=lambda s:s['k']);weight=0 if lo['k']==hi['k'] else (target-lo['prompt_tokens'])/(hi['prompt_tokens']-lo['prompt_tokens']);interpolated={k:lo[k]*(1-weight)+hi[k]*weight for k in ['all_evidence','fact_recall']}
 bytype={}
 for qt in sorted({r['question_type'] for r in rows}):
  bytype[qt]={}
  for m in groups:
   rs=[r for r in groups[m] if r['question_type']==qt];bytype[qt][m]=dict(n=len(rs),all_evidence=statistics.mean(float(r['all_evidence']) for r in rs),fact_recall=statistics.mean(float(r['fact_recall']) for r in rs),prompt_tokens=statistics.mean(float(r['prompt_tokens']) for r in rs),chunks=statistics.mean(float(r['chunks']) for r in rs))
 qs=readlines(ROOT.parent/'car/results/multihop_top40/retrievals.jsonl');examples=[]
 conditions=[('normalized_only_success',lambda i:b['all_evidence'][i]>a['all_evidence'][i]),('raw_only_success',lambda i:a['all_evidence'][i]>b['all_evidence'][i]),('both_success_fewer_chunks',lambda i:b['all_evidence'][i]==a['all_evidence'][i]==1 and b['chunks'][i]<a['chunks'][i]),('retrieval_failure',lambda i:not eligible[i])]
 for label,fn in conditions:
  chosen=next((i for i in range(n) if fn(i)),None)
  if chosen is None:continue
  q=qs[chosen];ids=[c['chunk_id'] for c in q['top40']];gold_ranks=[[i+1 for i,cid in enumerate(ids) if cid in opt] for opt in q['gold_fact_chunk_options']]
  examples.append(dict(label=label,question=q['query'],question_type=q['question_type'],answer=q['answer'],gold_fact_ranks=gold_ranks,top40=q['top40'],**details[chosen]))
 analysis=dict(n=n,top40_success=int(eligible.sum()),top40_failure=int((~eligible).sum()),methods=stats,paired_bootstrap_ci95=ci,relative_token_saving=float(saving),mechanism=dict(cutoff20_share_drop=float(share_drop),cutoff_sd_ratio=float(sd_ratio),cutoff_changed_count=int(np.sum(a['chunks']!=b['chunks'])),raw_mean_rank_variance_share=float(np.mean([d['raw_rank_variance_share'] for d in details])),normalized_mean_rank_variance_share=float(np.mean([d['normalized_rank_variance_share'] for d in details]))),hypotheses=dict(H1='supported' if h1 else 'not_supported',H2=h2),pairs=dict(normalized_only_success=int(np.sum(b['all_evidence']>a['all_evidence'])),raw_only_success=int(np.sum(a['all_evidence']>b['all_evidence'])),both_success=int(np.sum((a['all_evidence']==1)&(b['all_evidence']==1))),both_failure=int(np.sum((a['all_evidence']==0)&(b['all_evidence']==0)))),fixed_frontier=dict(lower=lo,upper=hi,interpolation_weight=float(weight),interpolated_reference=interpolated,normalized_minus_reference={k:stats['car_normalized'][k]-interpolated[k] for k in interpolated},note='Descriptive interpolation of aggregate fixed-k points; not measured randomized selection or proof of superiority.'),by_question_type=bytype)
 (OUT/'summary.json').write_text(json.dumps(analysis,indent=2));(OUT/'fixed_topk_summary.json').write_text(json.dumps(fixed_summary,indent=2));(OUT/'examples.json').write_text(json.dumps(examples,ensure_ascii=False,indent=2));print(json.dumps(analysis,indent=2))
if __name__=='__main__':main()
