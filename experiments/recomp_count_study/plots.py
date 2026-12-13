from pathlib import Path
import os,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];os.environ['MPLCONFIGDIR']=str(ROOT/'experiments/car_study/.mplconfig')
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
m=json.loads((HERE/'results/summary.json').read_text())['methods'];fixed=json.loads((ROOT/'experiments/car_study/results/fixed_topk_summary.json').read_text());tm=json.loads((ROOT/'experiments/tradeoff/results/summary.json').read_text())['methods'];ad=json.loads((ROOT/'experiments/adaptive_rag/results/summary.json').read_text())['methods']
bg='#172126';fg='#c1cdd2';mint='#65dcc0';orange='#ffad76';blue='#85bafa'
plt.rcParams.update({'font.family':'AppleGothic','axes.unicode_minus':False,'figure.facecolor':bg,'axes.facecolor':bg,'text.color':fg,'axes.labelcolor':fg,'xtick.color':fg,'ytick.color':fg,'font.size':12,'axes.edgecolor':'#526570'})
def base():
 fig,ax=plt.subplots(figsize=(12,7));ax.plot([z['prompt_tokens'] for z in fixed],[z['all_evidence']*100 for z in fixed],c='#8a9aa3',label='고정 Top-1~40 문서 조각')
 for k in [5,10,20,40]:
  z=fixed[k-1];ax.scatter(z['prompt_tokens'],z['all_evidence']*100,c='white',s=40);ax.annotate(f'Top-{k}',(z['prompt_tokens'],z['all_evidence']*100),xytext=(5,9),textcoords='offset points')
 ax.set(xlim=(0,12500),ylim=(-1,44),xlabel='평균 입력 토큰 · 적을수록 적은 입력',ylabel='모든 지정 근거를 남긴 질문 (%)');ax.grid(alpha=.15);return fig,ax
fig,ax=base()
for prefix,color,label,marker in [('raw',mint,'중복 허용','o'),('dedup',orange,'중복 제거','x')]:
 vals=[m[f'{prefix}_s{k}'] for k in [2,4,8,16,32,53,64,108,128]];ax.plot([z['prompt_tokens'] for z in vals],[z['all_evidence']*100 for z in vals],c=color,marker=marker,label=label)
for k,offset in [(2,(10,7)),(32,(8,-23)),(53,(8,-25)),(108,(8,-30)),(128,(8,-25))]:
 z=m[f'dedup_s{k}'];ax.annotate(f'{k}문장',(z['prompt_tokens'],z['all_evidence']*100),xytext=offset,textcoords='offset points',color=orange)
ax.set_title('RECOMP: 토큰 상한 없이 문장 수를 늘린 결과');ax.legend(loc='upper left',facecolor=bg,labelcolor=fg);fig.tight_layout();fig.savefig(HERE/'results/count_tradeoff.png',dpi=150);plt.close(fig)
out=ROOT/'output/2026-10-07/종합비교/자료';out.mkdir(parents=True,exist_ok=True)
fig,ax=base()
for name,color,marker,label in [('car_raw',mint,'o','CAR 기본 구현'),('car_normalized',mint,'x','CAR 순위 정규화'),('taak_official',orange,'x','TAA-k 기본 범위'),('taak_wide',orange,'^','TAA-k 넓힌 범위')]:
 z=tm[name];ax.scatter(z['prompt_tokens'],z['all_evidence']*100,c=color,marker=marker,s=95,label=label,zorder=5)
for prefix,color,label in [('raw','#a090c9','RECOMP 중복 허용 · 문장 수 변화'),('dedup',blue,'RECOMP 중복 제거 · 문장 수 변화')]:
 vals=[m[f'{prefix}_s{k}'] for k in [2,4,8,16,32,53,64,108,128]];ax.plot([z['prompt_tokens'] for z in vals],[z['all_evidence']*100 for z in vals],c=color,alpha=.75,marker='.' if prefix=='raw' else 'x',label=label)
z=m['dedup_s108'];ax.annotate('RECOMP 108문장',(z['prompt_tokens'],z['all_evidence']*100),xytext=(25,-35),textcoords='offset points',color=blue,arrowprops={'arrowstyle':'-','color':blue})
ax.axvspan(fixed[19]['prompt_tokens']*.95,fixed[19]['prompt_tokens']*1.05,color='white',alpha=.06)
ax.set_title('공통 Top-40: 입력량과 근거 보존의 교환 관계');ax.legend(loc='upper left',facecolor=bg,labelcolor=fg,fontsize=10);fig.tight_layout();fig.savefig(out/'overall_tradeoff.png',dpi=170);plt.close(fig)
fig,ax=plt.subplots(figsize=(10,5.5))
for name,label,color,offset in [('all_A','항상 무검색','#a4aeb3',(8,5)),('all_B','항상 한 번 검색','#a4aeb3',(8,5)),('all_C','항상 반복 검색','#a4aeb3',(-120,-23)),('router','기본 분류',mint,(-25,-28)),('fallback','낮은 확신 → 반복 검색',orange,(12,12))]:
 z=ad[name];ax.scatter(z['steps'],z['f1']*100,c=color,s=80);ax.annotate(label,(z['steps'],z['f1']*100),xytext=offset,textcoords='offset points',color=color)
ax.set(xlim=(-.25,5.6),ylim=(17,53),xlabel='평균 검색 단계 수 · 실제 토큰이나 초 단위 시간이 아님',ylabel='답변 F1 (%)',title='Adaptive-RAG: 별도 3,000질문의 공개 답변 기록 재평가');ax.grid(alpha=.15);fig.tight_layout();fig.savefig(out/'routing_tradeoff.png',dpi=160);plt.close(fig)
