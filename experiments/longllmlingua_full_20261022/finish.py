from shared import *
import collections,math,csv
R=FULL/'results'
def stats(rows):
 keys=['prompt_tokens','coarse_documents','all_gold_exact','mean_gold_exact_recall','gold_token_coverage','coarse_fact_recall']
 return {'n':len(rows),'successes':sum(r['all_gold_exact'] for r in rows),**{k:float(np.mean([r[k] for r in rows])) for k in keys},'count_distribution':dict(sorted(collections.Counter(r['coarse_documents'] for r in rows).items()))}
def analyze():
 p=json.loads((FULL/'protocol.json').read_text());rows=records(R/'details.jsonl');ids=p['question_ids'];names=[x[0] for x in METHODS]
 assert len(rows)==8756 and {(r['query_id'],r['method']) for r in rows}=={(q,m) for q in ids for m in names}
 assert len(records(R/'full_text_checks.jsonl'))==2189
 assert len(records(R/'timing.jsonl'))==384
 prior=np.load(PROJECT/'experiments/car_study/results/fixed_topk.npz');assert prior['query_ids'].tolist()==ids
 fixed={str(k):{'prompt_tokens':float(prior['tokens'][:,k-1].mean()),'successes':int(prior['all_evidence'][:,k-1].sum()),'all_gold_exact':float(prior['all_evidence'][:,k-1].mean()),'mean_gold_exact_recall':float(prior['fact_recall'][:,k-1].mean())} for k in range(1,41)}
 methods={name:stats([r for r in rows if r['method']==name]) for name in names};controls={};pairs={}
 for name,v in methods.items():
  count=v['coarse_documents'];tok=v['prompt_tokens']
  controls[name]={'count_floor':math.floor(count),'count_ceil':math.ceil(count),'count_nearest':math.floor(count+.5),'token_below':max([k for k in range(1,41) if fixed[str(k)]['prompt_tokens']<=tok],default=None),'token_above':min([k for k in range(1,41) if fixed[str(k)]['prompt_tokens']>=tok],default=None)}
  v['token_saving_vs_top40']=1-tok/fixed['40']['prompt_tokens'];v['success_retained_vs_top40']=v['successes']/fixed['40']['successes']
 by={(r['query_id'],r['method']):r for r in rows};types={q:by[(q,'base25')]['question_type'] for q in ids}
 rng=np.random.default_rng(20261022);strata=[[q for q in ids if types[q]==t] for t in sorted(set(types.values()))]
 # Fixed seed, query-type-preserving paired resampling; no post-hoc threshold tuning.
 samples=[np.concatenate([rng.choice(g,len(g),replace=True) for g in strata]).tolist() for _ in range(2000)]
 for rate in ['25','50']:
  pairs[rate]={}
  for key in ['prompt_tokens','all_gold_exact','mean_gold_exact_recall','gold_token_coverage','coarse_documents']:
   delta={q:by[q,'reduced'+rate][key]-by[q,'base'+rate][key] for q in ids}
   ci=np.quantile([np.mean([delta[q] for q in sample]) for sample in samples],[.025,.975])
   pairs[rate][key]={'change':float(np.mean(list(delta.values()))),'ci95':ci.tolist(),'increased':sum(d>1e-9 for d in delta.values()),'decreased':sum(d< -1e-9 for d in delta.values()),'same':sum(abs(d)<=1e-9 for d in delta.values())}
 reviewed=set(p['reviewed_pilot_or_development_ids']);cohorts={label:{m:stats([r for r in rows if r['method']==m and (r['query_id'] in reviewed)==seen]) for m in names} for label,seen in [('previously_reviewed_28',True),('new_compression_2161',False)]}
 examples=[]
 for rate in ['25','50']:
  for direction in ['gain','loss']:
   candidates=[q for q in ids if (by[q,'reduced'+rate]['all_gold_exact']-by[q,'base'+rate]['all_gold_exact'])*(1 if direction=='gain' else -1)>0]
   if not candidates:continue
   q=candidates[0];a=by[q,'base'+rate];b=by[q,'reduced'+rate]
   facts=[{'title':x['title'],'fact':x['fact'],'before':x['exact_kept'],'after':y['exact_kept']} for x,y in zip(a['details']['evidence'],b['details']['evidence']) if x['exact_kept']!=y['exact_kept']]
   examples.append({'query_id':q,'rate':rate,'direction':direction,'before_tokens':a['prompt_tokens'],'after_tokens':b['prompt_tokens'],'changed_facts':facts})
 result={'n':len(ids),'methods':methods,'fixed':fixed,'controls':controls,'paired_changes':pairs,'cohorts':cohorts,'examples':examples,'timing':json.loads((R/'timing_summary.json').read_text()),'scope':'source-specific lexical evidence preservation; not answer accuracy','protocol_sha256':sha(FULL/'protocol.json')}
 writejson(R/'summary.json',result)
 fields=['query_id','question_type','method','prompt_tokens','coarse_documents','all_gold_exact','mean_gold_exact_recall','gold_token_coverage','record_origin','previously_reviewed']
 with (R/'per_query.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:r[k] for k in fields} for r in rows)
 writejson(R/'validation.json',{'status':'passed','questions':2189,'quality_pairs':8756,'timing_calls':384,'full_text_checks':2189,'all_fixed_k':40,'completed_at':now(),'input_and_code_hashes_locked':True})
 plots(result)

def plots(s):
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 from matplotlib import font_manager
 font_manager.fontManager.addfont('/Users/kangtaeyeong/Library/Fonts/Pretendard-Regular.otf')
 plt.rcParams.update({'font.family':'Pretendard','figure.facecolor':'#172126','axes.facecolor':'#172126','axes.edgecolor':'#50636d','axes.labelcolor':'#c1cdd2','text.color':'#f5f7f4','xtick.color':'#c1cdd2','ytick.color':'#c1cdd2','grid.color':'#50636d','axes.unicode_minus':False,'savefig.facecolor':'#172126','legend.facecolor':'#22323a','legend.edgecolor':'#50636d'})
 dest=OUT/'LongLLMLingua/자료';dest.mkdir(parents=True,exist_ok=True)
 def save(fig,n):fig.tight_layout();fig.savefig(dest/(n+'.png'),dpi=160,bbox_inches='tight');fig.savefig(dest/(n+'.svg'),bbox_inches='tight');plt.close(fig)
 fig,axs=plt.subplots(1,2,figsize=(13,5))
 for ax,metric,title in zip(axs,['all_gold_exact','mean_gold_exact_recall'],['모든 근거 원문 보존','평균 근거 원문 보존']):
  f=s['fixed'];ax.plot([f[str(k)]['prompt_tokens'] for k in range(1,41)],[100*f[str(k)][metric] for k in range(1,41)],color='#99aabb',label='고정 Top-1~40')
  for k in [5,10,20,40]:ax.annotate('Top-'+str(k),(f[str(k)]['prompt_tokens'],100*f[str(k)][metric]),xytext=(0,8),textcoords='offset points',fontsize=9)
  for i,(name,v) in enumerate(s['methods'].items()):
   c='#65dcc0' if name.startswith('base') else '#ffad76';ax.scatter(v['prompt_tokens'],v[metric]*100,color=c,marker='o' if name.startswith('base') else 'X',s=65,label=LABEL[name]);ax.annotate(LABEL[name],(v['prompt_tokens'],v[metric]*100),xytext=(4,12+12*(i%2)),textcoords='offset points',fontsize=8,color=c,arrowprops={'arrowstyle':'-','color':c})
  ax.set(xlabel='평균 실제 입력 토큰',ylabel='비율 (%)',title=title);ax.grid(alpha=.2)
 axs[0].legend(fontsize=8);save(fig,'tradeoff')
 fig,axs=plt.subplots(1,2,figsize=(12,4.5))
 for ax,rate in zip(axs,['25','50']):
  for name in ['base'+rate,'reduced'+rate]:
   d=s['methods'][name]['count_distribution'];c='#65dcc0' if name.startswith('base') else '#ffad76';ax.plot(list(d),list(d.values()),'o-',color=c,label=LABEL[name])
  ax.set(xlim=(0,41),xlabel='토큰 삭제 전 선택 문서 수',ylabel='질문 수',title=rate+'% 목표');ax.legend();ax.grid(alpha=.2)
 save(fig,'counts')
 fig,ax=plt.subplots(figsize=(9,4.5));names=list(s['methods']);tm=s['timing']['methods'];ax.bar(range(4),[tm[n]['mean_seconds'] for n in names],color=['#65dcc0','#ffad76']*2)
 ax.scatter(range(4),[tm[n]['p95_seconds'] for n in names],color='white',marker='_',s=200,label='p95');ax.set_xticks(range(4),[LABEL[n] for n in names]);ax.set(ylabel='초',title='동일 32질문 · 3회 중앙값 · CPU 1스레드');ax.legend();save(fig,'timing')
