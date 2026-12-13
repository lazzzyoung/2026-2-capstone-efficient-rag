"""Explain frozen selector results; do not run another modification experiment."""
import os,json,statistics,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results';os.environ['MPLCONFIGDIR']=str(ROOT/'.mplconfig')
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
plt.rcParams.update({'font.family':'AppleGothic','axes.unicode_minus':False,'figure.facecolor':'#172126','axes.facecolor':'#172126','savefig.facecolor':'#172126','text.color':'#f5f7f4','axes.labelcolor':'#bdc9cf','xtick.color':'#bdc9cf','ytick.color':'#bdc9cf','axes.edgecolor':'#53656f','font.size':12,'svg.fonttype':'none'})
MINT='#65dcc0';ORANGE='#ffad76';GREY='#53656f';BLUE='#85a9ff';WHITE='#f5f7f4'
def save(fig,name):
 for ext in ['png','svg']:fig.savefig(OUT/f'{name}.{ext}',dpi=160,bbox_inches='tight')
 plt.close(fig)
s=json.loads((OUT/'summary.json').read_text());traces={x['query_id']:x for x in map(json.loads,(OUT/'traces.jsonl').read_text().splitlines())}
stats={}
for key,color,name in [('taak_official',MINT,'원래 TAA-k'),('taak_wide',ORANGE,'검사 범위를 넓힌 방식')]:
 h=s['methods'][key]['cutoff_histogram'];counts=np.array([h.get(str(k),0) for k in range(1,41)]);vals=np.repeat(np.arange(1,41),counts)
 stats[key]=dict(min=int(vals.min()),max=int(vals.max()),mean=float(vals.mean()),median=float(np.median(vals)),mode=int(counts.argmax()+1),over20=int((vals>20).sum()),selected35=int((vals==35).sum()),histogram=h)
 fig,ax=plt.subplots(figsize=(12,4.6),layout='constrained');ax.bar(np.arange(1,41),counts/len(vals)*100,color=color,width=.76)
 ax.axvline(vals.mean(),color=WHITE,ls='--',lw=1.3,label=f'평균 {vals.mean():.2f}개')
 ax.set(title=f'{name}: 최소 {vals.min()}개 · 중앙값 {np.median(vals):g}개 · 최대 {vals.max()}개',xlabel='최종으로 남긴 문서 조각 수 k',ylabel='질문 비율 (%)',xlim=(.3,40.7),ylim=(0,14),xticks=[1,5,10,15,20,25,30,35,40]);ax.grid(axis='y',alpha=.15);ax.legend(facecolor='#22323a',labelcolor='white',loc='upper right')
 mode=int(counts.argmax()+1);ax.text(mode,counts[mode-1]/len(vals)*100+.4,f'최빈값 {mode}개\n{counts[mode-1]}질문',ha='center',fontsize=11)
 save(fig,'distribution_'+key)
fig,ax=plt.subplots(figsize=(12,4.8),layout='constrained')
for j,k in enumerate([8,10,12]):
 y=2-j
 for rank in range(1,41):ax.add_patch(Rectangle((rank-.42,y-.18),.84,.36,color=MINT if rank<=k else ORANGE))
 ax.text(41,y,f'뒤쪽 점수 {40-k}개로\n통계값 한 번 계산',va='center',fontsize=11,color=ORANGE)
 ax.text(-.5,y,f'k={k} 시험',va='center',ha='right',fontsize=12)
ax.set(xlim=(-6,49),ylim=(-.55,2.8),yticks=[],xticks=[1,10,20,30,40],xlabel='동일한 검색 결과 40개의 순위',title='10개는 미리 정한 답이 아니라, 시험하는 절단 위치 중 하나')
ax.text(20,2.52,'민트: 이 k를 선택하면 전달할 부분    주황: 분포를 맞춰 보는 뒤쪽 점수',ha='center',fontsize=12)
for spine in ax.spines.values():spine.set_visible(False)
save(fig,'candidate_tail_trials')
fig,ax=plt.subplots(figsize=(12,5.1),layout='constrained');examples=[]
for j,qid in enumerate([2,6,360,65]):
 t=traces[qid];w=t['original_window'];lo=max(1,w['window_min']);hi=t['original_max'];m=hi-lo+1;y=3-j
 for k in range(1,41):ax.add_patch(Rectangle((k-.39,y-.15),.78,.3,color=MINT if lo<=k<=hi else GREY,alpha=1 if lo<=k<=hi else .32))
 ax.scatter([t['raw_cutoff']],[y],s=110,facecolors='none',edgecolors=ORANGE,lw=2.3,zorder=3)
 ax.scatter([w['knee']],[y+.31],color=BLUE,marker='v',s=65,zorder=3)
 ax.text(-.6,y,f'질문 #{qid}',ha='right',va='center');ax.text(41,y,f'{m}곳 시험 → {t["raw_cutoff"]}개 보존',va='center',fontsize=11)
 examples.append(dict(query_id=qid,knee=w['knee'],lower=lo,upper=hi,tested=m,selected=t['raw_cutoff']))
ax.set(xlim=(-6,53),ylim=(-.45,3.75),xticks=[1,5,10,15,20,25,30,35,40],yticks=[],xlabel='시험하는 절단 위치 k',title='검사한 위치 수와, 최종으로 남긴 문서 수는 다릅니다')
ax.text(20,3.5,'민트: 시험한 위치    파란 삼각형: 꺾임 위치    주황 원: 선택한 위치',ha='center',fontsize=12)
for spine in ax.spines.values():spine.set_visible(False)
save(fig,'actual_window_examples')
q=next(q for q in map(json.loads,(ROOT.parent/'car/results/multihop_top40/retrievals.jsonl').read_text().splitlines()) if q['query_id']==360)
y=np.array([x['score'] for x in q['top40']],dtype=np.float32).astype(float);y=(y-y[-1])/(y[0]-y[-1]);rr=np.arange(1,41);line=1-(rr-1)/39;knee=int(np.argmax(y-line)+1);assert knee==27
fig,ax=plt.subplots(figsize=(11.7,4.8),layout='constrained');ax.axvspan(19,35,color=MINT,alpha=.12,label='시험할 절단 위치 19~35');ax.plot(rr,y,'o-',color=MINT,ms=3,label='정규화한 검색 점수');ax.plot(rr,line,'--',color=GREY,label='첫 점과 끝 점을 잇는 기준선');ax.plot([27,27],[line[26],y[26]],color=BLUE,lw=3,label='기준선 위 차이가 가장 큰 위치 27');ax.axvline(35,color=ORANGE,ls=':',label='분포 비교 뒤 최종 선택 k=35');ax.set(title='실제 질문 #360: 10을 지정하지 않아도 꺾임 위치 27이 계산됩니다',xlabel='검색 순위',ylabel='정규화한 검색 점수',xlim=(1,40));ax.legend(facecolor='#22323a',labelcolor='white',fontsize=10,loc='lower left');ax.grid(alpha=.12);save(fig,'knee_from_scores_query360')
fixed=json.loads((OUT/'fixed_topk_summary.json').read_text());windows=[t['original_max']-max(1,t['original_window']['window_min'])+1 for t in traces.values()]
meta=dict(n=2189,stats=stats,window_count=dict(min=min(windows),max=max(windows),mean=statistics.mean(windows)),real_examples=examples,wide_token_saving_vs_top40=1-s['methods']['taak_wide']['prompt_tokens']/fixed[39]['prompt_tokens'],sources_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [OUT/'summary.json',OUT/'traces.jsonl',OUT/'fixed_topk_summary.json']},scope='Existing results summarized and visualized; illustrative candidate-tail rows are not a new experiment.')
(OUT/'explanation_data.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in meta.items() if k!='stats'},ensure_ascii=False,indent=2))
