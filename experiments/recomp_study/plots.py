from pathlib import Path
import os,json
HERE=Path(__file__).parent;os.environ['MPLCONFIGDIR']=str(HERE.parent/'car_study/.mplconfig')
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
s=json.loads((HERE/'results/summary.json').read_text());fixed=json.loads((HERE.parent/'car_study/results/fixed_topk_summary.json').read_text());m=s['methods'];bg='#172126';fg='#c1cdd2';mint='#65dcc0';orange='#ffad76'
plt.rcParams.update({'font.family':'AppleGothic','axes.unicode_minus':False,'figure.facecolor':bg,'axes.facecolor':bg,'text.color':fg,'axes.labelcolor':fg,'xtick.color':fg,'ytick.color':fg,'font.size':12,'axes.edgecolor':'#526570'})
fig,ax=plt.subplots(figsize=(12,6.5));ax.plot([x['prompt_tokens'] for x in fixed],[x['all_evidence']*100 for x in fixed],c='#8a9aa3',label='고정 Top-1~40 문서 조각')
for k in [5,10,20,40]:
 f=fixed[k-1];ax.scatter(f['prompt_tokens'],f['all_evidence']*100,c='white',s=45);ax.annotate(f'Top-{k}',(f['prompt_tokens'],f['all_evidence']*100),xytext=(5,10),textcoords='offset points',color='white')
for prefix,color,label in [('recomp',mint,'중복 허용'),('dedup',orange,'같은 출처 중복 제거')]:
 names=[prefix+'_s2',prefix+'_s4',prefix+'_s8',prefix+'_s16',prefix+'_budget2905',prefix+'_budget5746'];ax.scatter([m[n]['prompt_tokens'] for n in names],[m[n]['all_evidence']*100 for n in names],color=color,marker='o' if prefix=='recomp' else 'x',s=70,label=label,zorder=4)
for name,text,offset in [('dedup_budget2905','2,905토큰 한도',(20,-35)),('dedup_budget5746','5,746토큰 한도',(20,-40)),('recomp_s2','2문장',(15,15))]:
 z=m[name];ax.annotate(text,(z['prompt_tokens'],z['all_evidence']*100),xytext=offset,textcoords='offset points',color=orange,arrowprops={'arrowstyle':'-','color':orange})
ax.set(xlim=(0,12500),ylim=(-1,45),xlabel='평균 입력 토큰',ylabel='모든 근거를 남긴 질문 (%)',title='RECOMP: 압축 전후도 같은 토큰의 고정 방식과 비교');ax.grid(alpha=.15);ax.legend(loc='upper left',facecolor=bg,labelcolor=fg);fig.tight_layout();fig.savefig(HERE/'results/tradeoff.png',dpi=160);fig.savefig(HERE/'results/tradeoff.svg');plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(12,5),sharey=True)
for ax,budget in zip(axs,[2905,5746]):
 for prefix,color,label in [('recomp',mint,'중복 허용'),('dedup',orange,'중복 제거')]:
  z=m[f'{prefix}_budget{budget}'];h=z['sentence_histogram'];x=sorted(map(int,h));ax.plot(x,[h[str(k)]/s['n']*100 for k in x],color=color,label=f'{label} · 평균 {z["sentences"]:.2f}')
 ax.set(title=f'{budget:,}토큰 한도',xlabel='최종 선택 문장 수');ax.grid(alpha=.15);ax.legend(facecolor=bg,labelcolor=fg,fontsize=10)
axs[0].set_ylabel('질문 비율 (%)');fig.tight_layout();fig.savefig(HERE/'results/sentence_distribution.png',dpi=160);fig.savefig(HERE/'results/sentence_distribution.svg');plt.close(fig)
