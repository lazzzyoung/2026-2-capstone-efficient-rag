from pathlib import Path
import json,os
H=Path(__file__).parent;R=H.parents[1];O=H/'results';OUT=R/'output/2026-10-29/공통24질문답변평가';OUT.mkdir(exist_ok=True)
os.environ['MPLCONFIGDIR']=str(H/'.mplconfig');os.environ['XDG_CACHE_HOME']=str(H/'.cache')
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
LABEL={'car_raw':'CAR 기본','taak_wide':'TAA-k 범위 확장','recomp_dedup5746':'RECOMP 중복 제거','long_reduced50':'LongLLMLingua 수정'}
COLOR={'car_raw':'#65dbc4','taak_wide':'#78bbfa','recomp_dedup5746':'#ffad77','long_reduced50':'#bdacf2'}
plt.rcParams.update({'font.family':'Pretendard','axes.unicode_minus':False,'figure.facecolor':'#172126','axes.facecolor':'#172126','text.color':'#e9f2f3','axes.labelcolor':'#c5d0d4','xtick.color':'#c5d0d4','ytick.color':'#c5d0d4','axes.edgecolor':'#40535c','grid.color':'#40535c','font.size':11,'savefig.facecolor':'#172126'})
def save(fig,name):
 fig.tight_layout();fig.savefig(OUT/(name+'.png'),dpi=170,bbox_inches='tight');fig.savefig(OUT/(name+'.svg'),bbox_inches='tight');plt.close(fig)
def main():
 result=json.loads((O/'summary.json').read_text());cfg=json.loads((H/'protocol.json').read_text());s=result['methods'];fixed=[f'top{k}' for k in cfg['fixed_controls']]
 fig,ax=plt.subplots(figsize=(10,6));ax.plot([s[m]['input_tokens']['mean'] for m in fixed],[100*s[m]['em']['mean'] for m in fixed],'-o',color='#a9bac4',label='고정 Top-k · 실제 평가한 지점')
 for k in [5,10,20,40]:
  m=f'top{k}';ax.annotate(m.replace('top','Top-'),(s[m]['input_tokens']['mean'],100*s[m]['em']['mean']),xytext=(5,-17),textcoords='offset points',color='#e9f2f3')
 for i,m in enumerate(LABEL):
  x=s[m]['input_tokens']['mean'];y=s[m]['em']['mean']*100;lo,hi=s[m]['em']['bootstrap_mean_ci95'];ax.errorbar(x,y,yerr=[[y-lo*100],[hi*100-y]],fmt='o',color=COLOR[m],capsize=4,label=LABEL[m],markersize=7)
 ax.set(xlabel='평균 실제 Llama 입력 토큰',ylabel='답변 EM (%)',ylim=(-3,103),title='입력량과 답변 정확도 · 같은 24질문');ax.grid(alpha=.35);ax.legend(fontsize=9,loc='best');fig.text(.5,.005,'오차막대: 질문 유형별 대응 bootstrap 95% 범위 · 단일 생성 모델의 소규모 탐색 평가',ha='center',fontsize=9);save(fig,'tokens_answers')
 methods=['top5','top10','top20','top40']+list(LABEL);labels=[LABEL.get(m,m.replace('top','Top-')) for m in methods]
 fig,ax=plt.subplots(figsize=(10,6));left=np.zeros(len(methods))
 for key,label,color in [('preprocess_seconds','선택·압축·입력 구성','#65dbc4'),('model_load_seconds','모델 로딩','#91a4b0'),('prefill_seconds','LLM 입력 처리','#ffad77'),('decode_seconds','LLM 답변 생성','#bdacf2')]:
  v=np.array([result['timing_common'][m][key]['mean'] for m in methods]);ax.barh(labels,v,left=left,label=label,color=color);left+=v
 ax.invert_yaxis();ax.set(xlabel='평균 측정 구간 시간 (초)',title='전처리와 생성 시간 · 시간 기록이 일치한 공통 22질문');ax.legend(fontsize=9);ax.grid(axis='x',alpha=.3);fig.text(.5,.005,'시간 불일치 2질문은 모든 방법에서 함께 제외 · 별도 시점 구간 합 · 검색·오프라인 준비 제외',ha='center',fontsize=9);save(fig,'time_components')
 trend=json.loads((O/'fixed_trend.json').read_text());fig,axes=plt.subplots(1,2,figsize=(12,5))
 for ax,metric,title in zip(axes,['all_evidence','fact_recall'],['모든 지정 근거를 남긴 질문','평균 지정 근거 보존']):
  xs=[];ys=[]
  for k in range(1,41):
   rr=[r for r in trend if r['method']==f'top{k}'];xs.append(np.mean([r['expected_prompt_tokens'] for r in rr]));ys.append(100*np.mean([r[metric] for r in rr]))
  ax.plot(xs,ys,color='#a9bac4',label='고정 Top-1~40')
  for k in [5,10,20,40]:ax.scatter(xs[k-1],ys[k-1],s=20,c='white');ax.annotate(str(k),(xs[k-1],ys[k-1]),xytext=(3,6),textcoords='offset points',fontsize=9)
  for m in LABEL:ax.scatter(s[m]['input_tokens']['mean'],100*s[m][metric]['mean'],color=COLOR[m],s=55,label=LABEL[m])
  ax.set(xlabel='평균 실제 Llama 입력 토큰',ylabel='%',title=title,ylim=(-3,103));ax.grid(alpha=.3)
 axes[1].legend(fontsize=8,loc='upper left');fig.suptitle('선택·압축 후 근거 보존 · 답변 정확도와 별도 지표');save(fig,'tokens_evidence')
 fig,ax=plt.subplots(figsize=(10,4.8));labs=[];wins=[];losses=[]
 for m,c in cfg['comparators'].items():
  ks=[c['token_lower_k'],c['token_upper_k']];k=min(ks,key=lambda k:abs(s[f'top{k}']['input_tokens']['mean']-s[m]['input_tokens']['mean']));p=result['paired_comparisons'][m][f'top{k}'];labs.append(LABEL[m]+f' / Top-{k}');wins.append(len(p['em_wins']));losses.append(-len(p['em_losses']))
 ax.barh(labs,wins,color='#65dbc4',label='고정 방식 오답 → 해당 기법 정답');ax.barh(labs,losses,color='#ffad77',label='고정 방식 정답 → 해당 기법 오답');ax.axvline(0,color='#c5d0d4');ax.invert_yaxis();ax.set(xlabel='질문 수 · 왼쪽은 정답을 잃은 경우',title='입력 토큰이 가장 가까운 고정 방식과 질문별 비교');ax.legend(fontsize=9);ax.grid(axis='x',alpha=.3);save(fig,'paired_changes')
 print('4 plot families generated')
if __name__=='__main__':main()
