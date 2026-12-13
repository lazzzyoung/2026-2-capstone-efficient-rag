"""Analysis of the prospectively frozen 24-query CPU compression study."""
from common import *
import math,collections
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
OUT=PROJECT/'output/2026-10-15/LongLLMLingua/자료'
OUT.mkdir(parents=True,exist_ok=True)
LABEL={'base25':'기본 · 25% 목표','reduced25':'수정 · 25% 목표','base50':'기본 · 50% 목표','reduced50':'수정 · 50% 목표'}
COLOR={'base25':'#65dcc0','reduced25':'#ffad76','base50':'#65dcc0','reduced50':'#ffad76'}
METHODS=list(LABEL)
METRICS=['prompt_tokens','compression_seconds','coarse_documents','coarse_all_gold','coarse_fact_recall','all_gold_exact','mean_gold_exact_recall','gold_token_coverage']
def wilson(x,n):
 z=1.96;p=x/n;den=1+z*z/n;mid=(p+z*z/(2*n))/den;half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
 return [mid-half,mid+half]
def aggregate(rows):
 n=len(rows);out={'n':n}
 for k in METRICS:
  if k in rows[0]:out[k]=float(np.mean([r[k] for r in rows]))
 out['successes']=sum(r['all_gold_exact'] for r in rows)
 out['success_wilson95']=wilson(out['successes'],n)
 for k in ['prompt_tokens','compression_seconds','coarse_documents']:
  vals=[r[k] for r in rows];out[k+'_min']=min(vals);out[k+'_max']=max(vals);out[k+'_p95']=float(np.percentile(vals,95))
 return out

def main():
 protocol=json.loads((ROOT/'protocol.json').read_text());manifest=json.loads((ROOT/'evaluation/manifest.json').read_text());rows=readlines(ROOT/'evaluation/details.jsonl');fixed=json.loads((ROOT/'evaluation/fixed_topk.json').read_text())
 ids=protocol['sampling']['evaluation_ids'];assert len(rows)==4*len(ids)==96
 assert not set(ids)&set(protocol['sampling']['development_ids'])
 assert manifest['protocol_sha256']==sha(ROOT/'protocol.json')
 for rel,h in protocol['provenance'].items():assert sha(PROJECT/rel)==h
 assert json.loads((ROOT/'pilot/trace_audit.json').read_text())['exact_native_output_match']
 assert json.loads((ROOT/'pilot/variant_audit.json').read_text())['native_equals_instrumented']
 assert json.loads((ROOT/'pilot/metric_checks.json').read_text())['status']=='passed'
 assert json.loads((ROOT/'pilot/metric_checks.json').read_text())['full_pool_checked']==len(ids)
 for r in rows:
  assert r['all_gold_exact']<=r['coarse_all_gold']<=r['top40_all_gold']
  assert 0<=r['mean_gold_exact_recall']<=r['coarse_fact_recall']+1e-9
  assert 0<=r['gold_token_coverage']<=r['coarse_fact_recall']+1e-9
  assert 1<=r['coarse_documents']<=40
  assert r['compression_seconds']>0 and r['prompt_tokens']>0
 for q in ids:
  rr=sorted([r for r in fixed if r['query_id']==q],key=lambda r:r['k'])
  assert len(rr)==40
  for a,b in zip(rr,rr[1:]):
   assert a['all_gold_exact']<=b['all_gold_exact'] and a['mean_gold_exact_recall']<=b['mean_gold_exact_recall']
 s={m:aggregate([r for r in rows if r['method']==m]) for m in METHODS}
 fs={str(k):aggregate([r for r in fixed if r['k']==k]) for k in range(1,41)}
 # Prefix slicing in the collection file is not a matched timing benchmark; exclude it from conclusions.
 for v in fs.values():
  for k in list(v):
   if k.startswith('compression_seconds'):del v[k]
 pair={};rng=np.random.default_rng(20261015)
 by={(r['query_id'],r['method']):r for r in rows};types={q:by[(q,'base25')]['question_type'] for q in ids}
 strata=[[q for q in ids if types[q]==t] for t in sorted(set(types.values()))]
 samples=[np.concatenate([rng.choice(g,len(g),replace=True) for g in strata]).tolist() for _ in range(2000)]
 for rate in [25,50]:
  a,b='base'+str(rate),'reduced'+str(rate);d={}
  for metric in ['prompt_tokens','compression_seconds','coarse_documents','coarse_fact_recall','mean_gold_exact_recall','gold_token_coverage','all_gold_exact']:
   delta={q:by[(q,b)][metric]-by[(q,a)][metric] for q in ids}
   boots=[np.mean([delta[q] for q in sample]) for sample in samples]
   d[metric]={'change':float(np.mean(list(delta.values()))),'paired_bootstrap95':np.quantile(boots,[.025,.975]).tolist(),'increased_questions':sum(v>1e-9 for v in delta.values()),'decreased_questions':sum(v< -1e-9 for v in delta.values()),'unchanged_questions':sum(abs(v)<=1e-9 for v in delta.values())}
  pair[str(rate)]=d
 controls={}
 for m,v in s.items():
  count=v['coarse_documents'];tok=v['prompt_tokens']
  below=[k for k in range(1,41) if fs[str(k)]['prompt_tokens']<=tok];above=[k for k in range(1,41) if fs[str(k)]['prompt_tokens']>=tok]
  controls[m]={'coarse_count_floor':math.floor(count),'coarse_count_ceil':math.ceil(count),'coarse_count_nearest':int(math.floor(count+.5)),'token_below':max(below) if below else None,'token_above':min(above) if above else None}
  v['token_saving_vs_top40']=1-tok/fs['40']['prompt_tokens']
  v['success_retained_vs_top40']=v['successes']/fs['40']['successes'] if fs['40']['successes'] else None
 result=dict(methods=s,fixed=fs,paired_changes=pair,controls=controls,protocol_sha256=sha(ROOT/'protocol.json'),sample_size=len(ids),disclaimer='Exact fact matching is a strict lexical preservation diagnostic, not semantic sufficiency or answer accuracy; partial token survival is also not accuracy.')
 provenance={'python_version':sys.version,'model_files':{x.name:sha(x) for x in (ROOT/'model').iterdir() if x.is_file()},'study_files':{name:sha(ROOT/name) for name in ['common.py','traced.py','run_study.py','analyze.py','check_metrics.py','protocol.json']}}
 (ROOT/'evaluation/artifact_hashes.json').write_text(json.dumps(provenance,indent=2))
 (ROOT/'evaluation/summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 (ROOT/'evaluation/validation.json').write_text(json.dumps(dict(status='passed',rows=len(rows),queries=len(ids),provenance_verified=True,native_output_equivalence=['base50/query0','reduced50/query0'],metric_bounds=True,fixed_monotonic=True,evaluation_development_disjoint=True),indent=2))
 font_manager.fontManager.addfont('/Users/kangtaeyeong/Library/Fonts/Pretendard-Regular.otf')
 plt.rcParams.update({'font.family':'Pretendard','figure.facecolor':'#172126','axes.facecolor':'#172126','axes.edgecolor':'#50636d','axes.labelcolor':'#c1cdd2','text.color':'#f5f7f4','xtick.color':'#c1cdd2','ytick.color':'#c1cdd2','grid.color':'#50636d','font.size':12,'axes.unicode_minus':False,'legend.facecolor':'#22323a','legend.edgecolor':'#50636d','savefig.facecolor':'#172126'})
 def save(fig,name):
  fig.savefig(OUT/(name+'.png'),dpi=170,bbox_inches='tight');fig.savefig(OUT/(name+'.svg'),bbox_inches='tight');plt.close(fig)
 fig,axs=plt.subplots(1,2,figsize=(13,5.2))
 for ax,metric,title in zip(axs,['all_gold_exact','mean_gold_exact_recall'],['모든 지정 근거 원문이 남은 질문','질문별 지정 근거 원문 보존 비율']):
  ax.plot([fs[str(k)]['prompt_tokens'] for k in range(1,41)],[100*fs[str(k)][metric] for k in range(1,41)],color='#94a8b4',label='고정 Top-1~40',zorder=1)
  for k in [5,10,20,40]:
   v=fs[str(k)];ax.scatter(v['prompt_tokens'],v[metric]*100,color='#d5dfe5',s=22);ax.annotate(f'Top-{k}',(v['prompt_tokens'],100*v[metric]),xytext=(0,8),textcoords='offset points',fontsize=10)
  for i,m in enumerate(METHODS):
   v=s[m];ax.scatter(v['prompt_tokens'],100*v[metric],s=95,color=COLOR[m],marker='o' if m.startswith('base') else 'X',label=LABEL[m],zorder=4)
   ax.annotate(LABEL[m],(v['prompt_tokens'],100*v[metric]),xytext=(5,12+(i%2)*14),textcoords='offset points',fontsize=9,color=COLOR[m],arrowprops=dict(arrowstyle='-',color=COLOR[m],lw=.7))
  ax.set(xlabel='평균 입력 토큰 · 실제 측정',ylabel='비율 (%)',title=title);ax.grid(alpha=.22);ax.set_ylim(bottom=-3)
 axs[0].legend(fontsize=8,loc='upper left');fig.suptitle('동일 24질문 · 같은 입력량에서의 근거 원문 보존',fontsize=17);fig.tight_layout();save(fig,'tradeoff')
 fig,ax=plt.subplots(figsize=(11,5.5));names=['top40']+METHODS;y=np.arange(len(names))
 for i,m in enumerate(names):
  total=fs['40']['mean_gold_exact_recall'];v=s.get(m);coarse=v['coarse_fact_recall'] if v else total;exact=v['mean_gold_exact_recall'] if v else total
  pieces=[exact,coarse-exact,total-coarse,1-total];left=0
  for val,c,lab in zip(pieces,['#65dcc0','#ffad76','#ac8ad1','#4b5b65'],['근거 원문 보존','토큰 삭제 후 원문 불일치','문서 선택 때 제외','Top-40 검색에 없음']):
   ax.barh(i,val*100,left=left*100,color=c,height=.62,label=lab if i==0 else None)
   if val>.08:ax.text((left+val/2)*100,i,f'{val*100:.1f}%',ha='center',va='center',color=('#f5f7f4' if c=='#4b5b65' else '#172126'),fontsize=11)
   left+=val
 ax.set_yticks(y,['고정 Top-40']+[LABEL[m] for m in METHODS]);ax.invert_yaxis();ax.set(xlim=(0,100),xlabel='질문별 근거 보존 비율의 평균 (%)',title='근거 원문이 어느 단계에서 사라졌나?')
 ax.legend(loc='upper center',bbox_to_anchor=(.5,-.16),ncol=2,fontsize=10);fig.tight_layout();save(fig,'loss_stages')
 fig,axs=plt.subplots(1,2,figsize=(12,5))
 for ax,rate in zip(axs,[25,50]):
  for m in ['base'+str(rate),'reduced'+str(rate)]:
   rr=[r for r in rows if r['method']==m];x=[r['coarse_documents'] for r in rr];cnt=collections.Counter(x)
   ax.scatter(list(cnt),list(cnt.values()),s=75,color=COLOR[m],marker='o' if m.startswith('base') else 'X',label=f'{LABEL[m]} / 평균 {np.mean(x):.1f}, {min(x)}~{max(x)}개')
   ax.vlines(list(cnt),0,list(cnt.values()),colors=COLOR[m],alpha=.55)
  ax.set(xlim=(0,42),ylim=(0,len(ids)+1),xlabel='토큰 삭제 전 고른 문서 조각 수',ylabel='질문 수',title=f'입력 {rate}% 목표');ax.grid(alpha=.2);ax.legend(fontsize=9)
 fig.suptitle('문서 수 분포 · 최종 온전한 문서 수가 아님',fontsize=17);fig.tight_layout();save(fig,'counts')
 fig,axs=plt.subplots(1,2,figsize=(12,5.5))
 for ax,key,title in zip(axs,['compression_seconds','gold_token_coverage'],['CPU 압축 시간 · 질문별 1회 측정','지정 근거 토큰의 생존 비율 · 의미 보존 점수 아님']):
  for i,m in enumerate(METHODS):
   vals=[r[key]*(100 if key=='gold_token_coverage' else 1) for r in rows if r['method']==m]
   jitter=np.linspace(-.12,.12,len(vals));ax.scatter(i+jitter,vals,s=18,alpha=.6,color=COLOR[m]);ax.plot([i-.22,i+.22],[np.mean(vals)]*2,color='white',lw=2)
  ax.set_xticks(range(4),[LABEL[m].replace(' · ','\n') for m in METHODS]);ax.set_ylabel('초' if key=='compression_seconds' else '%');ax.set_title(title,fontsize=12);ax.grid(axis='y',alpha=.2)
 fig.tight_layout();save(fig,'time_coverage')
 print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
