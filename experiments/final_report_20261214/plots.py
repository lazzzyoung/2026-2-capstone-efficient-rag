from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
W=Path(__file__).parent
(W/'figures').mkdir(exist_ok=True)
font_manager.fontManager.addfont('/Users/kangtaeyeong/Library/Fonts/Pretendard-Regular.otf')
plt.rcParams.update({'font.family':'Pretendard','font.size':16,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'savefig.facecolor':'white'})
def chart(name,labels,series,ylabel,ylim=100):
    import numpy as np
    fig,ax=plt.subplots(figsize=(6.4,3.7))
    xx=np.arange(len(labels)); width=.75/len(series)
    for j,(label,values) in enumerate(series):
        bars=ax.bar(xx+(j-(len(series)-1)/2)*width,values,width,label=label,color=['#939FA6','#318278','#D28D47'][j])
        for b,v in zip(bars,values):ax.text(b.get_x()+b.get_width()/2,v+1.2,f'{v:g}',ha='center',fontsize=15)
    ax.set_xticks(xx,labels);ax.set_ylim(0,ylim);ax.set_ylabel(ylabel);ax.grid(axis='y',alpha=.17);ax.set_axisbelow(True)
    if len(series)>1: ax.legend(loc='upper left',ncol=len(series),frameon=False,fontsize=13)
    fig.tight_layout();p=W/'figures'/f'{name}.png';fig.savefig(p,dpi=220);plt.close(fig);return p
figA=chart('a200',['기존 답변','조건 JSON','근거 번호','기사 정보'],[('',[37.5,62.5,71.5,69])],'EM 정답률 (%)')
figC=chart('transfer',['Top-10','RECOMP','LongLLMLingua'],[('기존 답변',[32,35,42]),('조건 JSON',[59,61,65]),('근거 번호',[68,59,66])],'EM 정답률 (%)')
figType=chart('answer_type',['Yes 또는 No\n61질문','그 외 정답\n39질문'],[('기존 답변',[5,27]),('번호 없는 조건 JSON',[38,28])],'EM 정답 수 (개)',70)
figFactor=chart('factor',['기본 JSON','조건 확인','근거 요구','조건과 근거'],[('',[68,73,48,70])],'EM 정답률 (%)')

import json
D=json.loads((W.parent/'final_story_20261213/build/data.json').read_text())
fig,ax=plt.subplots(figsize=(7,3.5))
ks=list(range(1,41))
for key,label,color in [('all_evidence','모든 지정 근거','#318278'),('fact_recall','평균 지정 근거','#D28D47')]:
 vals=[sum(next(r[key] for r in q['rows'] if r['k']==k and r['mode']=='direct') for q in D['trend']) for k in ks]
 ax.plot(ks,vals,label=label,color=color,linewidth=2.2)
ax.set_ylim(0,100);ax.set_xlim(1,40);ax.set_xlabel('고정 문서 조각 수 k');ax.set_ylabel('근거 보존 (%)');ax.legend(frameon=False,fontsize=13);ax.grid(alpha=.15);fig.tight_layout();fig.savefig(W/'figures/fixed_trend.png',dpi=220);plt.close(fig)
