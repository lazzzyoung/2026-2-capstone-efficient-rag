from pathlib import Path
import json,csv,math,hashlib
import numpy as np
HERE=Path(__file__).parent;EXP=HERE.parent;OUT=HERE/'results'
fx=np.load(EXP/'car_study/results/fixed_topk.npz');n=len(fx['query_ids']);ids=fx['query_ids'].tolist();top=fx['all_evidence'][:,-1];topn=int(top.sum())
labels={'car_raw':'CAR 기본 구현','car_normalized':'순위 정규화 CAR','taak_official':'TAA-k 원래 방식','taak_wide':'검사 범위를 넓힌 TAA-k'}
methods={};arrays={};timing=json.loads((OUT/'timing.json').read_text())['summary']
def aggregate(name,k,t,a,r):
 return dict(name=name,chunks=float(np.mean(k)),prompt_tokens=float(np.mean(t)),all_evidence=float(np.mean(a)),all_evidence_count=int(np.sum(a)),fact_recall=float(np.mean(r)),token_saving_vs_top40=float(1-np.mean(t)/fx['tokens'][:,-1].mean()),evidence_loss_pp_vs_top40=float((top.mean()-np.mean(a))*100),successes_retained_vs_top40=float(np.sum(a)/topn),lost_successes_vs_top40=topn-int(np.sum(a)),**timing.get(name,{}))
for k in range(1,41):
 name=f'top{k}';arrays[name]={'all_evidence':fx['all_evidence'][:,k-1],'prompt_tokens':fx['tokens'][:,k-1],'fact_recall':fx['fact_recall'][:,k-1]};methods[name]=aggregate(name,k,arrays[name]['prompt_tokens'],arrays[name]['all_evidence'],arrays[name]['fact_recall'])
for folder in ['car_study','taak_study']:
 rows=list(csv.DictReader((EXP/folder/'results/per_query.csv').open()))
 for name in sorted({r['method'] for r in rows}):
  rowsm={int(r['query_id']):r for r in rows if r['method']==name};assert set(rowsm)==set(ids)
  a={k:np.array([float(rowsm[i][k]) for i in ids]) for k in ['chunks','all_evidence','prompt_tokens','fact_recall']};arrays[name]=a;methods[name]=aggregate(name,a['chunks'],a['prompt_tokens'],a['all_evidence'],a['fact_recall'])
# A paired bootstrap of {-1,0,+1} differences can be sampled by multinomial counts.
def ci_difference(x,y):
 d=np.asarray(x,dtype=int)-np.asarray(y,dtype=int);values,counts=np.unique(d,return_counts=True);rng=np.random.default_rng(20261007)
 means=rng.multinomial(len(d),counts/len(d),size=10000)@values/len(d)
 return [float(x)*100 for x in np.percentile(means,[2.5,97.5])]
comp={}
for name in labels:
 m=methods[name];k=int(np.clip(math.floor(m['chunks']+.5),1,40));base=methods[f'top{k}'];lo=max(x for x in range(1,41) if methods[f'top{x}']['prompt_tokens']<=m['prompt_tokens']);hi=min(x for x in range(1,41) if methods[f'top{x}']['prompt_tokens']>=m['prompt_tokens']);CI=ci_difference(arrays[name]['all_evidence'],arrays[f'top{k}']['all_evidence'])
 comp[name]=dict(matched_k=k,mean_floor=math.floor(m['chunks']),mean_ceil=math.ceil(m['chunks']),token_bracket=[lo,hi],token_delta=m['prompt_tokens']-base['prompt_tokens'],token_delta_pct=(m['prompt_tokens']/base['prompt_tokens']-1)*100,quality_delta_pp=(m['all_evidence']-base['all_evidence'])*100,quality_delta_count=m['all_evidence_count']-base['all_evidence_count'],paired_ci95_pp=CI,mean_time_delta_ms=m['mean_ms']-base['mean_ms'],fixed_successes_at_less_or_equal_tokens=max(methods[f'top{x}']['all_evidence_count'] for x in range(1,41) if methods[f'top{x}']['prompt_tokens']<=m['prompt_tokens']))
trend=[]
for low,high in [(5,10),(10,20),(20,40)]:
 a,b=methods[f'top{low}'],methods[f'top{high}'];dt=b['prompt_tokens']-a['prompt_tokens'];dp=(b['all_evidence']-a['all_evidence'])*100
 trend.append(dict(low=low,high=high,extra_tokens=dt,extra_successes=b['all_evidence_count']-a['all_evidence_count'],quality_gain_pp=dp,quality_gain_pp_per_1000_tokens=dp/dt*1000))
scenarios=[]
for target in [.5,.6,.8,.9]:
 k=next(k for k in range(1,41) if methods[f'top{k}']['successes_retained_vs_top40']>=target)
 scenarios.append(dict(target=target,required_successes=math.ceil(topn*target),minimum_fixed_k=k,fixed_tokens=methods[f'top{k}']['prompt_tokens'],adaptive_qualifies=[name for name in labels if methods[name]['successes_retained_vs_top40']>=target]))
result=dict(n=n,top40_success=topn,methods=methods,comparisons=comp,fixed_trend=trend,quality_scenarios=scenarios,scope='retention proxies and selector time, no answer generation',source_sha256={str(p.relative_to(EXP)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [EXP/'car_study/results/fixed_topk.npz',EXP/'car_study/results/per_query.csv',EXP/'taak_study/results/per_query.csv',OUT/'timing.json']})
(OUT/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({'comparisons':comp,'fixed_trend':trend,'quality_scenarios':scenarios},ensure_ascii=False,indent=2))
