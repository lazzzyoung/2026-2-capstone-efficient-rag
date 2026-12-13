from pathlib import Path
import json,os
os.environ['MPLCONFIGDIR']=str(Path(__file__).resolve().parent/'.mplcache')
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
P=Path(__file__).resolve().parent;R=P/'results';s=json.load(open(R/'summary.json'))
plt.rcParams.update({'font.family':'AppleGothic','axes.unicode_minus':False,'figure.facecolor':'#172126','axes.facecolor':'#172126','text.color':'#edf5f3','axes.labelcolor':'#bbcbd0','xtick.color':'#bbcbd0','ytick.color':'#bbcbd0','axes.edgecolor':'#4c6069','font.size':12,'svg.fonttype':'none'})
colors=['#a5b3cb','#65dcc0','#ffad76'];labels=['A · 무검색','B · 1회 검색','C · 반복 검색']
def save(fig,name):
 fig.savefig(R/(name+'.svg'),bbox_inches='tight');fig.savefig(R/(name+'.png'),dpi=150,bbox_inches='tight');plt.close(fig)
fig,ax=plt.subplots(figsize=(10,5.4))
y=['공개 3,000질문 · 기본','공개 3,000질문 · 수정','MultiHop-RAG · 기본','MultiHop-RAG · 수정']
x=[list(s['methods'][k]['route_counts'].values()) for k in ['router','fallback']]+[list(s['multihop_route_only'][k].values()) for k in ['baseline','fallback']]
x=np.array(x,float);p=x/x.sum(1,keepdims=True)*100;left=np.zeros(4)
for j in range(3):
 ax.barh(np.arange(4),p[:,j],left=left,color=colors[j],label=labels[j],height=.58)
 for i in range(4):
  if p[i,j]>=5:ax.text(left[i]+p[i,j]/2,i,f'{p[i,j]:.1f}%',ha='center',va='center',color='#172126',fontweight='bold')
 left+=p[:,j]
ax.set_yticks(range(4),y);ax.invert_yaxis();ax.set_xlim(0,100);ax.set_xlabel('질문 비율 (%)');ax.legend(loc='upper center',bbox_to_anchor=(.5,-.14),ncol=3,frameon=False,labelcolor='#edf5f3');ax.set_title('질문마다 어떤 처리 경로를 골랐나?',pad=20);save(fig,'route-distribution')
fig,ax=plt.subplots(figsize=(9,5.3))
fixed=[s['methods'][k] for k in ['all_A','all_B','all_C']];ax.plot([v['steps'] for v in fixed],[v['f1']*100 for v in fixed],color='#92a3ad',linestyle='--',label='고정 경로 간 무작위 혼합의 기대값')
for k,label,color,off in [('all_A','항상 무검색','#a5b3cb',(10,-12)),('all_B','항상 1회 검색','#a5b3cb',(10,-18)),('all_C','항상 반복 검색','#a5b3cb',(-95,-18)),('router','기본 분류기','#65dcc0',(8,-22)),('fallback','확신 낮으면 C','#ffad76',(8,12))]:
 v=s['methods'][k];ax.scatter(v['steps'],100*v['f1'],color=color,s=90,zorder=4);ax.annotate(label,(v['steps'],100*v['f1']),xytext=off,textcoords='offset points',color=color)
ax.set_xlabel('질문당 검색·생성 단계 (공개 기록)');ax.set_ylabel('저장 답변 F1 (%)');ax.grid(alpha=.17);ax.set_title('같은 기록에서 품질과 검색 단계를 함께 비교',pad=18);ax.legend(loc='lower right',frameon=False,labelcolor='#bbcbd0',fontsize=10);save(fig,'tradeoff')
fig,axes=plt.subplots(1,2,figsize=(10,4.6))
for ax,k,title in zip(axes,['router','fallback'],['기본 분류기','확신 낮으면 반복 검색']):
 cm=np.array(s['labelled_subset'][k]['confusion']);pct=cm/cm.sum(1,keepdims=True)*100;ax.imshow(pct,cmap='Blues',vmin=0,vmax=100)
 for i in range(3):
  for j in range(3):ax.text(j,i,f'{cm[i,j]}개\n{pct[i,j]:.1f}%',ha='center',va='center',color='white' if pct[i,j]>50 else '#172126')
 ax.set_xticks(range(3),['A','B','C']);ax.set_yticks(range(3),['A','B','C']);ax.set_xlabel('분류기가 고른 경로');ax.set_ylabel('가장 싼 성공 경로');ax.set_title(title)
fig.suptitle('공개 실행에서 하나 이상 맞힌 1,350질문만 평가',y=1.02);fig.tight_layout();save(fig,'confusion')
