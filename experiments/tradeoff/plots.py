from pathlib import Path
import os,json
ROOT=Path(__file__).parent;os.environ['MPLCONFIGDIR']=str(ROOT.parent/'car_study/.mplconfig')
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
s=json.loads((ROOT/'results/summary.json').read_text());m=s['methods'];bg='#172126';fg='#c1cdd2';mint='#65dcc0';orange='#ffad76'
plt.rcParams.update({'font.family':'AppleGothic','axes.unicode_minus':False,'figure.facecolor':bg,'axes.facecolor':bg,'text.color':fg,'axes.labelcolor':fg,'xtick.color':fg,'ytick.color':fg,'font.size':13,'axes.edgecolor':'#526570'})
for paper,methods in [('CAR',['car_raw','car_normalized']),('TAA-k',['taak_official','taak_wide'])]:
 fig,ax=plt.subplots(figsize=(12,6.5));ks=list(range(1,41));ax.plot([m[f'top{k}']['prompt_tokens'] for k in ks],[m[f'top{k}']['all_evidence']*100 for k in ks],c='#8a9aa3',label='고정 Top-1~40 실제 결과',zorder=1)
 for k in sorted(set([5,10,20,40]+[s['comparisons'][name]['matched_k'] for name in methods])):
  z=m[f'top{k}'];ax.scatter(z['prompt_tokens'],z['all_evidence']*100,c='white',s=48);ax.annotate(f'Top-{k}',(z['prompt_tokens'],z['all_evidence']*100),xytext=(6,9),textcoords='offset points',color='white',fontsize=11)
 names={'car_raw':'CAR 기본','car_normalized':'정규화 CAR','taak_official':'원래 TAA-k','taak_wide':'확대 TAA-k'}
 for name,color,offset in zip(methods,[mint,orange],[(30,-35),(-120,-48)]):
  offset={'car_raw':(30,-35),'car_normalized':(25,-45),'taak_official':(25,-35),'taak_wide':(30,35)}[name]
  z=m[name];ax.scatter(z['prompt_tokens'],z['all_evidence']*100,c=color,s=115,marker='D',label=names[name],zorder=5);ax.annotate(names[name],(z['prompt_tokens'],z['all_evidence']*100),xytext=offset,textcoords='offset points',color=color,arrowprops={'arrowstyle':'-','color':color})
 ax.set(xlim=(0,12500),ylim=(0,45),xlabel='평균 입력 토큰 · 왼쪽일수록 적게 사용',ylabel='모든 근거를 남긴 질문 (%) · 위쪽일수록 더 보존',title=f'{paper}: 같은 입력량의 고정 방식보다 위에 있는가?');ax.grid(alpha=.15);ax.legend(loc='upper left',facecolor=bg,labelcolor=fg)
 fig.tight_layout();fig.savefig(ROOT/f'results/{paper}_tradeoff.png',dpi=160);fig.savefig(ROOT/f'results/{paper}_tradeoff.svg');plt.close(fig)
