"""Visualize existing CAR results; no experiment or parameter search is rerun."""
import os,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results'
os.environ['MPLCONFIGDIR']=str(ROOT.parent/'taak_study/.mplconfig')
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'AppleGothic','axes.unicode_minus':False,'figure.facecolor':'#172126','axes.facecolor':'#172126','savefig.facecolor':'#172126','text.color':'#f5f7f4','axes.labelcolor':'#bdc9cf','xtick.color':'#bdc9cf','ytick.color':'#bdc9cf','axes.edgecolor':'#53656f','font.size':12,'svg.fonttype':'none'})
MINT='#65dcc0';ORANGE='#ffad76';GOLD='#ffe184';GREY='#91a3ad'
def save(fig,name):
 for ext in ['png','svg']:fig.savefig(OUT/(name+'.'+ext),dpi=170,bbox_inches='tight')
 plt.close(fig)
r=np.arange(1,41);rn=(r-1)/39
fig,axs=plt.subplots(2,1,figsize=(12,5.9),height_ratios=[2,1.2],layout='constrained')
ax=axs[0]
ax.scatter(r,np.ones(40),s=35,color=MINT,zorder=3);ax.scatter(rn,np.zeros(40),s=18,color=ORANGE,zorder=3)
ax.hlines([1,0],[1,0],[40,1],color=[MINT,ORANGE],lw=2)
for y,x1,x2,color,label in [(1.22,1,40,MINT,'전체 폭 39'),(.23,0,1,ORANGE,'전체 폭 1')]:
 ax.annotate('',xy=(x2,y),xytext=(x1,y),arrowprops=dict(arrowstyle='<->',color=color));ax.text((x1+x2)/2 if y>1 else 3,y+.07,label,color=color,ha='center' if y>1 else 'left')
ax.set(xlim=(-.6,41),ylim=(-.3,1.75),yticks=[0,1],yticklabels=['정규화 후 0~1','정규화 전 1~40'],xlabel='같은 숫자 눈금으로 비교한 순위 좌표',title='순위 축의 거리는 1/39로 줄어듭니다');ax.set_xticks([0,1,10,20,30,40]);ax.grid(axis='x',alpha=.18)
ax=axs[1];ax.scatter(rn,np.zeros(40),color=ORANGE,s=28);ax.hlines(0,0,1,color=ORANGE);ax.annotate('',xy=(rn[16],.17),xytext=(rn[15],.17),arrowprops=dict(arrowstyle='<->',color=GOLD));ax.text(.5,.28,'확대해서 보면 40개 점과 순서는 그대로 · 이웃 간격 1 → 0.025641',ha='center',color=GOLD)
ax.set(xlim=(-.015,1.015),ylim=(-.18,.45),yticks=[],xlabel='정규화 후만 확대: (검색 순위 - 1) / 39');ax.set_xticks([0,.25,.5,.75,1],labels=['0 (1위)','0.25','0.50','0.75','1 (40위)']);ax.grid(axis='x',alpha=.12)
save(fig,'rank_scale_comparison')
queries=ROOT.parent/'car/results/multihop_top40/retrievals.jsonl';details=OUT/'details.jsonl'
q=next(x for x in map(json.loads,queries.read_text().splitlines()) if x['query_id']==2)
x=next(x for x in map(json.loads,details.read_text().splitlines()) if x['query_id']==2)
d=(1-np.array([z['score'] for z in q['top40']],dtype=np.float32)).astype(float);d=(d-d.min())/np.ptp(d)
fig,axs=plt.subplots(1,2,figsize=(12.5,5.5),layout='constrained',sharey=True)
for ax,key,xx,title in zip(axs,['raw','normalized'],[r,rn],['정규화 전 · 순위 1~40','정규화 후 · 순위 0~1']):
 v=x[key];labels=v['labels'];ordered=list(dict.fromkeys(labels));palette={label:col for label,col in zip(ordered,[MINT,ORANGE,'#85a9ff','#f3a2d2'])}
 ax.plot(xx,d,color=GREY,lw=.8,alpha=.6)
 for label in ordered:
  mask=np.array(labels)==label;ax.scatter(xx[mask],d[mask],color=palette[label],s=44,label=f'군집 {ordered.index(label)+1}',zorder=3)
 cut=v['cutoff'];mid=(xx[cut-1]+xx[cut])/2;ax.axvline(mid,color=GOLD,ls='--',lw=1.8,label=f'{cut}개 보존 / 이후 제외')
 for rank in [13,17]:
  ax.scatter([xx[rank-1]],[d[rank-1]],s=145,facecolors='none',edgecolors=GOLD,lw=1.7,zorder=4)
  ax.annotate(f'{rank}위 근거',(xx[rank-1],d[rank-1]),xytext=(-45,-50) if rank==13 else (15,26),textcoords='offset points',color=GOLD,fontsize=11,arrowprops=dict(arrowstyle='->',color=GOLD,lw=.9),bbox=dict(facecolor='#172126',edgecolor='none',alpha=.8,pad=2))
 ax.set(title=title,xlabel='검색 순위' if key=='raw' else '정규화한 순위')
 ax.grid(alpha=.14);ax.legend(loc='upper left',facecolor='#22323a',labelcolor='white',fontsize=10)
axs[0].set_ylabel('질문과의 거리 (두 방식에서 동일한 0~1 값)')
fig.suptitle('경계 위치 비교용 확대: 실제 질문 #2 · 전달 20개 → 16개',fontsize=16)
save(fig,'normalization_clusters_query2')
s=json.loads((OUT/'summary.json').read_text());fig,axs=plt.subplots(2,1,figsize=(12,6.5),layout='constrained',sharex=True)
for ax,key,color,title in zip(axs,['car_raw','car_normalized'],[MINT,ORANGE],['기본 CAR: 20개를 선택한 질문 98.22%','정규화 CAR: 평균 15.95개 / 가장 흔한 선택은 18개']):
 vals=[s['methods'][key]['cutoff_histogram'].get(str(k),0)/2189*100 for k in range(1,41)]
 ax.bar(r,vals,color=color,width=.75);ax.set(title=title,ylabel='질문 비율 (%)',ylim=(0,103 if key=='car_raw' else 20));ax.grid(axis='y',alpha=.15)
 for k in ([20] if key=='car_raw' else [16,18,20]):ax.text(k,vals[k-1]+(.9 if key=='car_raw' else .3),f'{vals[k-1]:.2f}%',ha='center',fontsize=10)
axs[1].set(xlabel='최종으로 남긴 문서 조각 수',xticks=[1,5,10,16,18,20,25,30,35,40],xlim=(.3,40.7))
save(fig,'normalization_selection_distribution')
meta=dict(query_id=2,n=40,rank_range_before=[1,40],rank_range_after=[0,1],adjacent_gap_before=1,adjacent_gap_after=1/39,squared_rank_weight_ratio=1/1521,distance_coordinates_unchanged=True,raw_cutoff=x['raw']['cutoff'],normalized_cutoff=x['normalized']['cutoff'],raw_rank=r.tolist(),normalized_rank=rn.tolist(),distance=d.tolist(),raw_labels=x['raw']['labels'],normalized_labels=x['normalized']['labels'],source_sha256={str(p.relative_to(ROOT.parent.parent)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [queries,details,OUT/'summary.json']},note='Cluster panels use different horizontal axis limits to show labels clearly; compare physical compression using the shared-ruler figure. Histogram panels use separate vertical scales, explicitly labeled.')
(OUT/'normalization_visual_data.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2));print('Saved 3 paired PNG/SVG figures and source-coordinate record.')

# Equal-unit geometry. One unit has the same x/y length inside each panel.
# The normalized panel is enlarged isotropically; its zoom factor is measured below.
fig=plt.figure(figsize=(12,8.2))
fig.suptitle('축의 1단위를 같은 길이로 그리면: 긴 띠 → 정사각형 범위',fontsize=18,y=.97)
fig.text(.08,.90,'정규화 전 · 가로 범위 39 / 세로 범위 1',fontsize=15,color=MINT)
rawax=fig.add_axes([.08,.72,.84,.14]);rawax.set(xlim=(.5,40.5),ylim=(-.08,1.08));rawax.set_aspect('equal',adjustable='box')
rawax.plot(r,d,color=GREY,lw=.7)
rawax.scatter(r,d,c=[MINT if label==x['raw']['labels'][0] else ORANGE for label in x['raw']['labels']],s=15,zorder=3)
rawax.axvline(x['raw']['cutoff']+.5,color=GOLD,ls='--',lw=1)
rawax.set(xticks=[1,10,20,30,40],yticks=[],xlabel='검색 순위 · 1~40');rawax.tick_params(labelsize=11)
fig.text(.08,.66,'점들이 얇고 긴 띠처럼 놓임: 순위 축의 차이가 군집 거리를 크게 좌우',fontsize=13,color=GREY)
fig.text(.08,.57,'정규화 후 · 가로 범위 1 / 세로 범위 1',fontsize=15,color=ORANGE)
normalax=fig.add_axes([.08,.12,.39,.40]);normalax.set(xlim=(-.04,1.04),ylim=(-.04,1.04));normalax.set_aspect('equal',adjustable='box')
normalax.plot(rn,d,color=GREY,lw=.7)
normalax.scatter(rn,d,c=[MINT if label==x['normalized']['labels'][0] else ORANGE for label in x['normalized']['labels']],s=25,zorder=3)
normalax.axvline((rn[x['normalized']['cutoff']-1]+rn[x['normalized']['cutoff']])/2,color=GOLD,ls='--',lw=1)
normalax.set(xlabel='정규화한 순위 · 0~1',ylabel='질문과의 거리 · 0~1',xticks=[0,.5,1],yticks=[0,.5,1]);normalax.grid(alpha=.15)
fig.canvas.draw()
scale=(normalax.transData.transform((1,0))[0]-normalax.transData.transform((0,0))[0])/(rawax.transData.transform((1,0))[0]-rawax.transData.transform((0,0))[0])
fig.text(.55,.47,'왜 정규화를 시험했나?',fontsize=17,color='white')
fig.text(.55,.41,'정규화 전: 순위 차이 39 vs 질문 거리 차이 최대 1\n정규화 후: 두 축 모두 전체 범위 1\n\n질문 거리 값과 검색 순서는 그대로 유지.\n두 축의 상대적인 영향력만 변경.',fontsize=13,va='top',linespacing=1.8,color=GREY)
fig.text(.55,.17,f'아래 패널은 가로·세로를 함께 약 {scale:.1f}배 확대.\n각 패널 안에서는 가로 1 = 세로 1.\n실제 질문 #2 · 색은 저장된 군집 · 점선은 절단점.',fontsize=11,color=GREY,linespacing=1.7,va='top')
save(fig,'normalization_equal_units')

import csv,collections
rows=list(csv.DictReader((OUT/'per_query.csv').open()));hist={}
for name in ['car_raw','car_normalized']:
 values=[int(z['clusters']) for z in rows if z['method']==name];assert len(values)==2189;hist[name]=collections.Counter(values)
fig,ax=plt.subplots(figsize=(12,6.3));ks=np.arange(2,8);width=.36
for name,off,color,label in [('car_raw',-width/2,MINT,'기본 구현'),('car_normalized',width/2,ORANGE,'순위 정규화')]:
 vals=[hist[name][int(k)]/2189*100 for k in ks];ax.bar(ks+off,vals,width=width,color=color,label=label)
 for k,v in zip(ks,vals):
  count=hist[name][int(k)]
  if count:ax.text(k+off,v+1.4,f'{count:,}개\n{v:.2f}%',ha='center',va='bottom',fontsize=11)
ax.set(xticks=ks,xticklabels=[f'{k}군집' for k in ks],ylim=(0,116),yticks=[0,20,40,60,80,100],ylabel='전체 2,189질문 중 비율 (%)',xlabel='선택된 군집 수 K · 최종 전달 문서 수 C와 다름',title='군집 수: 기본 구현은 모두 2개, 정규화 후에는 2~7개')
ax.legend(loc='upper right',facecolor='#22323a',labelcolor='white');ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
fig.text(.13,.015,'두 방식 모두 K=2~20을 비교. K=8~20은 선택된 질문이 0개여서 생략.',fontsize=11,color=GREY)
fig.tight_layout(rect=(0,.035,1,1));save(fig,'normalization_cluster_counts')
meta.update(equal_units_normalized_panel_zoom=scale,equal_units_note='Equal x/y unit length in each panel; normalized panel enlarged isotropically.',cluster_counts={k:dict(sorted(v.items())) for k,v in hist.items()},cluster_count_source_sha256=hashlib.sha256((OUT/'per_query.csv').read_bytes()).hexdigest())
(OUT/'normalization_visual_data.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
print('Saved equal-unit geometry and cluster-count figures; counts verified for all 2189 queries.')
