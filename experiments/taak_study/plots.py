import os,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results';os.environ['MPLCONFIGDIR']=str(ROOT/'.mplconfig')
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
s=json.loads((OUT/'summary.json').read_text());fixed=json.loads((OUT/'fixed_topk_summary.json').read_text());examples=json.loads((OUT/'examples.json').read_text())
plt.rcParams.update({'font.family':'AppleGothic','axes.unicode_minus':False,'figure.facecolor':'#172126','axes.facecolor':'#172126','savefig.facecolor':'#172126','text.color':'#f5f7f4','axes.labelcolor':'#bdc9cf','xtick.color':'#bdc9cf','ytick.color':'#bdc9cf','axes.edgecolor':'#53656f','font.size':11,'svg.fonttype':'none'})
MINT='#65dcc0';ORANGE='#ffa567';GREY='#8c9fa9'
def save(fig,name):
 fig.savefig(OUT/(name+'.png'),dpi=160,bbox_inches='tight');fig.savefig(OUT/(name+'.svg'),bbox_inches='tight');plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(13,4.6),layout='constrained')
for method,color,label in [('taak_official',MINT,'원래 검사 범위'),('taak_wide',ORANGE,'넓힌 검사 범위')]:
 h=s['methods'][method]['cutoff_histogram'];axs[0].plot([int(k) for k in h],[x/2189*100 for x in h.values()],'-o',ms=3,color=color,label=label)
axs[0].set(title='질문별로 남긴 문서 수',xlabel='남긴 문서 조각 수',ylabel='질문 비율 (%)',xlim=(0,40));axs[0].legend(facecolor='#22323a',labelcolor='white',fontsize=9);axs[0].grid(alpha=.15)
axs[1].plot([x['prompt_tokens'] for x in fixed],[x['all_evidence']*100 for x in fixed],color=GREY,label='항상 1~40개를 남기는 비교 방식')
for method,color,label in [('taak_official',MINT,'원래 방식'),('taak_wide',ORANGE,'범위를 넓힌 방식')]:
 r=s['methods'][method];axs[1].scatter(r['prompt_tokens'],r['all_evidence']*100,color=color,s=85,zorder=3);axs[1].annotate(label,(r['prompt_tokens'],r['all_evidence']*100),xytext=(8,-18),textcoords='offset points',color=color)
axs[1].set(title='입력량 대비 근거 보존',xlabel='평균 입력 토큰',ylabel='모든 근거가 남은 질문 (%)');axs[1].grid(alpha=.15)
save(fig,'selection_and_cost')
for e in examples[:2]:
 fig,ax=plt.subplots(figsize=(10,4),layout='constrained');w=e['original_window'];ax.axvspan(max(1,w['window_min']),min(35,w['window_max']),color=MINT,alpha=.14,label='원래 검사 범위');trace=[r for r in e['trace'] if r.get('statistic') is not None];ax.plot([r['k'] for r in trace],[r['statistic'] for r in trace],'-o',ms=3,color=GREY)
 for k,color,label in [(e['original_cutoff'],MINT,'원래 남긴 개수'),(e['wide_cutoff'],ORANGE,'수정 후 남긴 개수')]:ax.axvline(k,color=color,ls='--',label=f'{label}: {k}')
 if e['required_cutoff']<=40:ax.axvline(e['required_cutoff'],color='#ffe184',ls=':',label='모든 근거를 남기는 데 필요한 최소 개수')
 ax.set(title=f'Question #{e["query_id"]}: 통계 점수가 근거 보존을 보장하지는 않음',xlabel='검사한 절단 위치 (남길 문서 개수)',ylabel='통계 점수 (낮은 위치를 선택)',xlim=(.5,40.5));ax.legend(facecolor='#22323a',labelcolor='white',fontsize=8);ax.grid(alpha=.15);save(fig,'case_'+e['label'])
print('Plots saved')
