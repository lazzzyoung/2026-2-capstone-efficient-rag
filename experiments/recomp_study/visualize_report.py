"""Audience-facing figures derived from existing frozen results; no experiment rerun."""
from pathlib import Path
import os,json,csv,hashlib
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];OUT=HERE/'visuals';OUT.mkdir(exist_ok=True)
os.environ['MPLCONFIGDIR']=str(ROOT/'experiments/car_study/.mplconfig')
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
bg='#172126';fg='#c1cdd2';mint='#65dcc0';orange='#ffad76';gray='#73838e';blue='#86b9e7'
plt.rcParams.update({'font.family':'AppleGothic','axes.unicode_minus':False,'figure.facecolor':bg,'axes.facecolor':bg,'text.color':fg,'axes.labelcolor':fg,'xtick.color':fg,'ytick.color':fg,'font.size':13,'axes.edgecolor':'#526570','savefig.facecolor':bg})
paths=[ROOT/'experiments/recomp_count_study/results/per_query.csv',HERE/'results/per_query.csv',ROOT/'experiments/car_study/results/fixed_topk.npz',ROOT/'experiments/recomp_count_study/results/timing.json']
countrows=list(csv.DictReader(paths[0].open()));budgetrows=list(csv.DictReader(paths[1].open()));f=np.load(paths[2]);ids=f['query_ids'];n=len(ids);top40=f['all_evidence'][:,39].astype(bool);timing=json.loads(paths[3].read_text())['summary'];cs=json.loads((ROOT/'experiments/recomp_count_study/results/summary.json').read_text());bs=json.loads((HERE/'results/summary.json').read_text())
def values(rows,name,key='all_evidence'):
 d={int(x['query_id']):float(x[key]) for x in rows if x['method']==name};assert set(d)==set(ids);return np.array([d[int(q)] for q in ids])
def save(fig,name):
 fig.savefig(OUT/(name+'.png'),dpi=160,bbox_inches='tight');fig.savefig(OUT/(name+'.svg'),bbox_inches='tight');plt.close(fig)
# Paper measurements use separate zero-based scales; no mixed local/paper score.
fig,axs=plt.subplots(1,3,figsize=(12,4.3));fig.suptitle('논문 HotpotQA: 입력은 크게 줄고, 답변 점수는 일부 하락',fontsize=17,y=1.03)
for ax,title,vals,limit,suffix in zip(axs,['근거 텍스트 토큰','답변 EM (%)','답변 F1'],[[684,75],[32.8,30.4],[43.90,40.14]],[800,100,100],['','%','']):
 ax.barh([1,0],vals,color=[gray,mint],height=.5)
 for y,v in zip([1,0],vals):ax.text(v+limit*.02,y,f'{v:g}{suffix}',va='center')
 ax.set(yticks=[1,0],yticklabels=['문서 5개','추출 2문장'],xlim=(0,limit),title=title);ax.grid(axis='x',alpha=.12);ax.set_axisbelow(True)
fig.tight_layout();save(fig,'paper_tradeoff')
# Per-question transition matrices: every question counted once, cell labels carry exact counts.
fig,axs=plt.subplots(1,3,figsize=(13,5.1));fig.suptitle('중복을 제거한 뒤, 어떤 질문의 결과가 바뀌었나?',fontsize=18,y=1.02)
matrices={}
for ax,(rows,raw,new,label) in zip(axs,[(countrows,'raw_s108','dedup_s108','108문장 · 토큰 상한 없음'),(budgetrows,'recomp_budget2905','dedup_budget2905','2,905토큰 상한'),(budgetrows,'recomp_budget5746','dedup_budget5746','5,746토큰 상한')]):
 a=values(rows,raw).astype(bool);b=values(rows,new).astype(bool);mat=np.array([[(a&b).sum(),(a&~b).sum()],[(~a&b).sum(),(~a&~b).sum()]]);assert mat.sum()==n;matrices[new]=mat.tolist()
 # Colors encode transition type, not magnitude; stated in caption.
 ax.imshow(np.array([[[.22,.44,.42],[.36,.26,.23]],[[.31,.53,.48],[.20,.25,.28]]]))
 labels=[['계속 모두 보존','근거를 잃음'],['새로 모두 보존','계속 일부 누락']]
 for i in range(2):
  for j in range(2):ax.text(j,i,f'{labels[i][j]}\n{mat[i,j]:,}질문\n{mat[i,j]/n*100:.2f}%',ha='center',va='center',color='white',fontsize=12,linespacing=1.6)
 ax.set(xticks=[0,1],xticklabels=['모두 보존','일부 누락'],yticks=[0,1],yticklabels=['모두 보존','일부 누락'],xlabel='중복 제거 후',ylabel='중복 제거 전',title=label)
fig.tight_layout(w_pad=2);save(fig,'outcome_transition')
# Fixed-count effects, no artificial conversion of sentence counts to chunks.
fig,axs=plt.subplots(1,2,figsize=(12,5.5));ks=[2,4,8,16,32,53,64,108,128];y=np.arange(len(ks));gain=[cs['comparisons'][str(k)]['wins']-cs['comparisons'][str(k)]['losses'] for k in ks]
axs[0].barh(y,gain,color=mint,height=.56)
for iy,g in zip(y,gain):axs[0].text(g+.15,iy,f'+{g}질문',va='center')
axs[0].set(yticks=y,yticklabels=[f'{k}문장' for k in ks],xlim=(0,10),title='모든 근거를 남긴 질문의 증가',xlabel='중복 제거 후 - 전 (질문 수)')
for iy,k in zip(y,ks):
 c=cs['comparisons'][str(k)];lo,hi=c['ci95_pp'];d=c['delta_pp'];axs[1].errorbar(d,iy,xerr=[[d-lo],[hi-d]],fmt='o',color=orange,capsize=4)
axs[1].axvline(0,color=gray,ls='--');axs[1].set(yticks=y,yticklabels=[f'{k}문장' for k in ks],xlim=(-.025,.72),title='개선 폭과 질문 재표집 95% 구간',xlabel='모든 근거 보존 비율 차이 (%p)')
for ax in axs:ax.invert_yaxis();ax.grid(axis='x',alpha=.13);ax.set_axisbelow(True)
fig.tight_layout();save(fig,'count_gains')
# Attribute absence to retrieval vs selection; verify no selected success outside retrieved success.
series=[(f'Top-{k}',f['all_evidence'][:,k-1].astype(bool)) for k in [40,20,10,5]]+[('RECOMP · 중복 허용 108문장',values(countrows,'raw_s108').astype(bool)),('RECOMP · 중복 제거 108문장',values(countrows,'dedup_s108').astype(bool))]
fig,ax=plt.subplots(figsize=(12,6));losses={}
for y,(label,a) in enumerate(series):
 assert not (a&~top40).any(),label
 vals=[int(a.sum()),int((top40&~a).sum()),int((~top40).sum())];losses[label]=vals;left=0
 for v,col in zip(vals,[mint,orange,gray]):
  width=v/n*100;ax.barh(y,width,left=left,color=col,height=.62)
  if width>7:ax.text(left+width/2,y,f'{v:,}개\n{width:.1f}%',ha='center',va='center',fontsize=11,color=bg if col!=gray else 'white')
  left+=width
ax.set(yticks=range(len(series)),yticklabels=[x[0] for x in series],xlim=(0,100),xlabel='전체 2,189질문 중 비율 (%)',title='근거가 없는 이유: 검색에서 없었나, 선택하면서 놓쳤나?');ax.invert_yaxis();ax.legend(handles=[Patch(color=mint,label='모든 근거 보존'),Patch(color=orange,label='Top-40에는 있었으나 선택 후 누락'),Patch(color=gray,label='Top-40부터 일부 근거 누락')],loc='upper center',bbox_to_anchor=(.4,-.17),ncol=1,frameon=False,fontsize=12);save(fig,'evidence_loss')
# Matched repeat measurements only; mean/p95 clearly distinct, zero based axes.
fig,axs=plt.subplots(1,2,figsize=(11,3.7));fig.suptitle('108문장 선택: 중복 제거 전후의 온라인 처리 시간',fontsize=17,y=1.03)
for ax,key,title in zip(axs,['mean_ms','p95_ms'],['평균 시간','느린 쪽 5% 경계 · p95']):
 vals=[timing[x][key] for x in ['raw_s108','dedup_s108']];ax.barh([1,0],vals,color=[gray,mint],height=.45)
 for y,v in zip([1,0],vals):ax.text(v+.7,y,f'{v:.2f}ms',va='center')
 ax.set(yticks=[1,0],yticklabels=['중복 허용','중복 제거'],xlim=(0,55),xlabel='밀리초 (ms)',title=title);ax.grid(axis='x',alpha=.12);ax.set_axisbelow(True)
fig.tight_layout();save(fig,'timing_108')
(OUT/'figure_data.json').write_text(json.dumps({'n':n,'transitions':matrices,'evidence_loss_counts':losses,'count_comparisons':cs['comparisons'],'timing_108':timing,'paper_source':'https://arxiv.org/html/2310.04408v1#S5.T2','source_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}},ensure_ascii=False,indent=2))
(OUT/'validation.json').write_text(json.dumps({'status':'passed','all_query_ids_aligned':True,'transition_totals':n,'retained_evidence_subset_of_top40':True,'new_experiments':False,'figures':5},indent=2));print(json.dumps(matrices));print(OUT)
