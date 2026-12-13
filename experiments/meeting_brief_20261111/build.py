"""Professor-facing, offline research presentation; reads completed experiment artifacts."""
from pathlib import Path
import json, html, shutil, base64, hashlib, re
import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/grade-project-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/2026-11-11/발표자료'
STARTER = Path('/Users/kangtaeyeong/.codex/skills/ai-lecture-motion/assets/starter')
OUT.mkdir(parents=True, exist_ok=True)
shutil.copytree(STARTER, OUT, dirs_exist_ok=True)
def read(p): return json.loads((ROOT/p).read_text())
A = read('output/2026-11-10/질문확대분석/analysis.json')
S = A['summaries']
T = read('experiments/answer_eval200_20261110/results/summary.json')
O = read('experiments/recomp_order_20261110/results/summary.json')
P = read('output/2026-11-10/RECOMP문장배치실험/OpenAI사례/proof.json')
D = read('experiments/car/multihop_data/MultiHopRAG.json')
METHODS = ['top5','top10','top20','top40','car_raw','taak_wide','recomp_dedup5746','long_reduced50']
NAMES = dict(zip(METHODS,['고정 Top-5','고정 Top-10','고정 Top-20','고정 Top-40','CAR 기본','TAA-k 범위 확대','RECOMP 중복 제거','LongLLMLingua 수정']))
for k in [18,19,21,22,23]: NAMES[f'top{k}']=f'고정 Top-{k}'
e = html.escape
slides=[]
def table(headers, rows, cls=''):
    return '<table class="'+cls+'"><thead><tr>'+''.join('<th>'+x+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(c)+'</td>' for c in r)+'</tr>' for r in rows)+'</tbody></table>'
def slide(tag,title,body,takeaway,note='',cls=''):
    slides.append(f'<section class="{cls}" data-takeaway="{e(takeaway,quote=True)}"><p class="eyebrow">{tag}</p><h1>{title}</h1><div class="body">{body}</div><p class="takeaway"></p><aside class="notes">{e(note)}</aside></section>')
def small(s): return '<p class="small">'+s+'</p>'
def box(title,text,orange=False): return f'<div class="box {"warn" if orange else ""}"><h2>{title}</h2><p>{text}</p></div>'
def hi(s,warn=False): return f'<strong class="{"orange" if warn else "mint"}">{s}</strong>'
def delta(v): return hi(f'{v:+.1f}',True) if v<0 else hi(f'{v:+.1f}') if v>0 else f'{v:+.1f}'
def metric(n,label,warn=False): return f'<div class="metric {"warn" if warn else ""}"><b>{n}</b><span>{label}</span></div>'
def pct(v): return f'{v*100:.1f}%'
def score(c,m):
    x=S[c][m];v=pct(x['em'])
    if c=='누적200' and m=='recomp_dedup5746':v=hi(v)
    return f'{v}<small>{x["correct"]}/{x["n"]}</small>'

font_manager.fontManager.addfont('/System/Library/Fonts/AppleSDGothicNeo.ttc')
plt.rcParams.update({'font.family':'Apple SD Gothic Neo','font.size':15,'text.color':'#f4f7f7','axes.labelcolor':'#c0ccd1','xtick.color':'#c0ccd1','ytick.color':'#c0ccd1','axes.edgecolor':'#40535c','axes.unicode_minus':False})
fig,axes=plt.subplots(1,2,figsize=(12,4.1),sharey=True,facecolor='#172126')
for ax,ms in zip(axes,[['long_reduced50','taak_wide'],['recomp_dedup5746','top20']]):
    ax.set_facecolor('#172126')
    for m,color in zip(ms,['#65dcc0','#ffad78']):
        vals=[100*S[c][m]['em'] for c in ['최초24','추가76','신규100']]
        ax.plot(range(3),vals,marker='o',lw=2.5,color=color,label=NAMES[m])
        for i,v in enumerate(vals): ax.annotate(f'{v:.1f}',(i,v),xytext=(0,12 if color=='#65dcc0' else -23),textcoords='offset points',ha='center',color=color,fontsize=14)
    ax.set_xticks(range(3),['최초 24','추가 76','신규 100']);ax.set_ylim(0,60);ax.set_yticks(range(0,61,10));ax.grid(axis='y',alpha=.2);ax.legend(loc='lower center',frameon=False,labelcolor='#f4f7f7',fontsize=13);ax.set_xlim(-.2,2.2)
axes[0].set_ylabel('답변 EM (%)');fig.tight_layout(pad=1.5);fig.savefig(OUT/'cohort_trend.png',dpi=150,facecolor=fig.get_facecolor());plt.close(fig)
chart_uri='data:image/png;base64,'+base64.b64encode((OUT/'cohort_trend.png').read_bytes()).decode()

slide('연구 진행 보고 · 2026.11.12','질문 확대와 문장 배치 실험',
 '<p class="lead">정답률 상승의 원인과 RECOMP 입력 순서의 영향을 확인</p><div class="cols">'+
 box('실험 ① 질문 확대','24 → 100에서 오른 정답률이<br>새로운 100질문에서도 이어지는가?')+
 box('실험 ② RECOMP 배치','같은 문장을 기사별 원문 순서로<br>모으면 답변이 더 정확해지는가?')+'</div>',
 '질문 구성의 영향과 입력 배치의 영향을 나누어 분석',
 '질문 확대는 누적 200질문, 문장 배치 변경은 기존 100질문에서 별도로 평가했다.')

slide('01 / 질문 확대 · 실험 배경','상승이 반복되는지, 새 질문에서 확인',
 '<p>교수님 검토 사항: 추가 질문이 더 쉬웠는가? 방법마다 상승폭이 다른 이유는 무엇인가?</p>'+
 '<div class="flow">'+metric('24','최초 평가')+'<b>＋</b>'+metric('76','첫 확장')+'<b>＋</b>'+metric('100','이번 신규 평가')+'<b>＝</b>'+metric('200','누적 평가')+'</div>'+
 '<div class="cols compact">'+box('방법 간 동일 조건','각 방법에 같은 질문과 기존 검색 Top-40을 제공<br>생성 모델·프롬프트·생성 설정 유지')+box('신규 100질문','기존 100개·개발용 4개 제외 후 유형별 추출<br>비교 33 · 추론 34 · 시간 33')+'</div>',
 '새 질문 100개의 결과와 누적 200개의 결과를 함께 비교',
 'MultiHop-RAG 공통 실험 대상 2,189질문에서 추출. 기존 100결과를 재사용하고 신규 100답변을 생성했다. 질문 ID는 겹치지 않지만 기사·주제는 공유할 수 있다. 모델을 추가 학습한 실험이 아니다.')

rows=[]
for m in METHODS:
    x,y,z=S['최초24'][m],S['누적100'][m],S['누적200'][m]
    rows.append([NAMES[m],score('최초24',m),score('누적100',m),score('신규100',m),score('누적200',m),delta(100*(y['em']-x['em'])),delta(100*(z['em']-y['em']))])
slide('02 / 질문 확대 · 전체 결과','100개에서의 상승이 그대로 이어지지는 않음',
 table(['방법','최초 24','누적 100','신규 100','누적 200','24→100','100→200'],rows,'dense')+
 small('정답률은 EM · 작은 수는 정답 수/질문 수 · 변화량은 %p<br>색상은 주요 수치와 증감을 강조하며, 통계적 유의성을 뜻하지 않음.'),
 'RECOMP는 42% 유지, TAA-k·LongLLMLingua는 누적 정답률 하락',
 'EM은 정규화한 답이 정답과 일치하는지 평가한다. 입력이 같은 경우 생성 결과를 공유했다. CAR와 Top-20의 200답변은 모두 같았으나 입력 2건은 달랐다.')

rows=[]
for m in ['top20','top40','taak_wide','recomp_dedup5746','long_reduced50']:
    rows.append([NAMES[m]]+[score(c,m) for c in ['최초24','추가76','신규100']])
slide('03 / 질문 확대 · 서로 겹치지 않는 묶음','처음 추가한 76개에서 상승폭이 특히 컸음',
 table(['방법','최초 24개','추가 76개','신규 100개'],rows)+
 '<div class="callout">LongLLMLingua: 29.2% → <b class="mint">46.1%</b> → <b class="orange">39.0%</b><br>RECOMP: 37.5% → <b class="mint">43.4%</b> → 42.0%</div>',
 '평가 질문 수 증가 자체를 기법의 성능 개선으로 해석할 수 없음',
 '세 묶음은 질문 ID 기준으로 겹치지 않는다. 누적100은 앞의24+76, 누적200은24+76+100의 가중 평균이다. 최초24는 한 문제 차이가 약4.17%p다.')

slide('03 / 질문 확대 · 경향 비교','첫 상승폭이 큰 방법도 신규 질문에서는 낮아짐',
 '<img class="chart" src="'+chart_uri+'" alt="서로 겹치지 않는 최초24, 추가76, 신규100질문의 EM 비교. LongLLMLingua 29.2,46.1,39.0; TAA-k29.2,43.4,37.0; RECOMP37.5,43.4,42.0; Top-20 33.3,38.2,42.0.">'+small('각 점은 서로 다른 질문 묶음의 평균. 선은 묶음 간 변화를 나타내며, 학습 과정이나 질문별 난이도 변화가 아님.'),
 '큰 첫 상승폭이 이후에도 유지된다는 근거는 얻지 못함',
 '그래프 원자료는 앞 표와 동일하다. 세 묶음은 질문 ID 기준으로 분리되며 표본 수가24,76,100으로 다르다. 불확실성은 별도 결론 및 실험 상세에 기재했다.')

slide('04 / 질문 확대 · 원인 검토 ①','추가 질문의 검색 근거가 더 풍부했는가?',
 table(['관찰 항목','최초 24','추가 76','신규 100'],[
 ['Top-40에 모든 지정 근거 포함','11/24 · 45.8%','29/76 · 38.2%','39/100 · 39.0%'],
 ['Top-20에 모든 지정 근거 포함','7/24 · 29.2%','19/76 · 25.0%','18/100 · 18.0%'],
 ['질문당 지정 근거 수','2.50','2.62','2.72'],
 ['비교 / 추론 / 시간 질문 수','8 / 8 / 8','26 / 25 / 25','33 / 34 / 33']])+
 '<div class="callout">유형 비율은 비슷했고, 모든 근거가 검색된 비율은 높아지지 않았음.</div>',
 '“검색이 더 쉬운 질문이라서 정답률이 올랐다”는 설명은 부족',
 '검색 근거 포함률은 난이도의 한 측면이다. 고유한 난이도 정답표가 없으므로 추가 질문이 본질적으로 더 쉽거나 어렵다고 단정하지 않는다.')

slide('질문 확대 · 난이도 해석','“쉬워서 올랐다”는 가능성은 있지만 미검증',
 '<div class="cols">'+box('확인한 사실','방법·모델을 바꾸지 않아도<br>질문 묶음에 따라 정답률이 달라짐.<br><br>최초 24질문은 <b class="mint">1문제 ≈ 4.17%p</b><br>몇 문제 차이도 상승폭에 크게 반영.')+
 box('추가로 필요한 근거','정답률 상승을 근거로 “쉽다”고 정하고,<br>다시 “쉬워서 올랐다”고 하면 설명이 순환.<br><br>필요 정보 수·연결 단계·표현의 모호함을<br>결과와 별도로 확인해야 함.',True)+'</div>'+
 small('검색 근거가 더 풍부하지 않았다는 사실만으로, 추가 질문의 모든 측면이 더 어려웠다고 결론낼 수도 없음.'),
 '질문 난이도는 유효한 가설 · 상승률만으로는 원인을 입증하지 못함',
 '유형 안에서도 세부 주제, 관계의 복잡성, 답변 형식이 다르다. 질문 수 확대는 모델을 학습하거나 개선한 작업이 아니라 평가 표본을 넓힌 작업이다.')

rows=[]
types=[('comparison_query','비교'),('inference_query','추론'),('temporal_query','시간')]
for m in ['top20','taak_wide','recomp_dedup5746','long_reduced50']:
    r=[NAMES[m]]
    for key,label in types:
        v=S['누적200'][m]['by_type'][key];r.append(f'{round(v["em"]*v["n"])}/{v["n"]}<small>{pct(v["em"])}</small>')
    rows.append(r)
slide('05 / 질문 확대 · 원인 검토 ②','방법마다 잘 맞히는 질문 유형이 다름',
 table(['누적 200질문','비교 · 67개','추론 · 67개','시간 · 66개'],rows)+
 '<div class="cols compact">'+box('LongLLMLingua의 첫 상승','추가 76개 중 추론 질문 <b class="mint">25/25 정답</b><br>신규 100개에서는 <b class="orange">30/34 정답</b>')+box('RECOMP의 현재 차이','Top-20보다 총 <b class="mint">5개</b> 더 정답<br>유형별 순차이는 비교 질문에서 <b class="mint">+5개</b>')+'</div>',
 '전체 평균 뒤에는 질문 유형과 개별 질문에 대한 반응 차이가 있음',
 '유형별 순차이는 개선·악화 건수의 차이이며 모든 개선 질문이 한 유형에만 있다는 뜻은 아니다. 유형만으로 난이도나 원인을 확정할 수 없다.')

q=D[229]
facts=[q['evidence_list'][1]['fact'],q['evidence_list'][2]['fact']]
slide('06 / 질문 확대 · 실제 사례 #229','근거가 들어 있어도 답으로 연결하지 못한 사례',
 '<p class="question">질문 요약: 11월 6일과 12월 15일 기사에서 Google의 반경쟁 행위에 대한 보도가 일관되는가?</p>'+
 '<div class="cols compact"><div class="quote"><b>11월 6일 기사 · 실제 입력 발췌</b><p class="english">'+e(facts[0])+'</p><p class="translation">Google이 앱 배포·결제 처리 시장의 경쟁을 제한한다는 주장을 다룸.</p></div>'+
 '<div class="quote"><b>12월 15일 기사 · 실제 입력 발췌</b><p class="english">'+e(facts[1])+'</p><p class="translation">반경쟁적 수단으로 뉴스 콘텐츠·독자·광고 수익을 가져간다는 주장을 다룸.</p></div></div>'+
 '<p class="result">지정 근거 <b class="mint">3/3 보존</b> · 정답 <b class="mint">Yes</b> · RECOMP 답변 <b class="orange">Unknown</b></p>',
 '근거 누락만으로 모든 오답을 설명할 수 없음',
 '영문은 실제 RECOMP 입력에 포함된 지정 근거 원문이며, 한글은 요약 번역이다. 전체 질문에는 The Verge 근거도 포함된다. 비교·시간 관계 해석의 어려움은 원인 후보이며 한 사례로 일반화하지 않는다.')

slide('질문 확대 · Unknown의 해석','근거를 전달한 것과 활용한 것은 다름',
 '<p class="question">실제 지시문: “If evidence is insufficient, return unknown.”</p>'+
 '<div class="cols compact">'+box('관찰','사례 #229: 지정 근거 <b class="mint">3/3</b>이 입력에 존재.<br>그런데 답변은 <b class="orange">Unknown</b>.<br><br>Unknown은 모델의 응답이며,<br>실제 근거 부재를 보증하지 않음.')+
 box('원인 후보 · 아직 미확정','① 기사 사이의 관계 판단 실패<br>② 주변의 다른 정보가 판단을 방해<br>③ 대명사·배경 설명 등 주변 문맥 손실<br>④ 직접 단서의 위치 영향',True)+'</div>'+
 small('진단 후보: 지정 근거만 / 현재 RECOMP 입력 / 지정 근거와 주변 문맥을 비교. 정답 근거를 이용한 조건은 진단용으로만 구분.'),
 '지정 근거의 원문 보존은 이해하기 충분한 문맥의 보존과 다를 수 있음',
 '후보 원인은 아직 분리 검증하지 않았다. 정답 근거만 제공하는 조건은 실제 검색·선택 성능 평가가 아니며, 실제 서비스의 결과로 보고하지 않는다.')

slide('07 / 질문 확대 · 해석의 범위','답변 형식과 반복 주제도 함께 살펴볼 필요',
 '<div class="cols">'+box('관찰 · 특정 인물·회사명 반복','추론 67질문의 정답 중<br><b class="mint">SBF 21개 + Google 18개 = 39개</b><br><br><span class="definition">SBF = Sam Bankman-Fried<br>샘 뱅크먼프리드 · FTX 관련 인물</span><br>사례 #93도 이 인물을 묻는 질문.')+
 box('관찰 · 시간 질문의 답변 보류','RECOMP 시간 질문 66개 중<br><b class="orange">49개에서 Unknown 출력</b><br><br>정답 <b class="mint">7개</b>, 그 외 오답 10개<br>근거가 모두 있는 #229도 답변 보류',True)+'</div>'+
 small('해석 후보: 짧은 이름 식별과 여러 기사 사이의 관계 판단은 모델에 요구하는 처리가 다를 수 있음.'),
 'EM만으로 모든 연결 근거를 실제 활용했는지는 확인할 수 없음',
 'SBF는 Sam Bankman-Fried. 이름 반복은 데이터 구성의 관찰이며, 모델이 암기나 단서만으로 답했다고 입증한 결과가 아니다. #93은 질문의 요약이다.')

slide('08 / 질문 확대 · 결론','상승폭은 표본 구성에 따라 달라졌음',
 '<div class="numbered"><p><b>1</b> 100개에서 컸던 상승은 신규 100개에서 일관되게 반복되지 않음.</p><p><b>2</b> 검색 근거의 풍부함보다 질문별·유형별 반응 차이가 함께 관찰됨.</p><p><b>3</b> RECOMP가 현재 가장 높지만, 우월성을 확정할 정도의 차이는 아님.</p></div>'+
 '<div class="callout">RECOMP <b class="mint">84/200</b> vs Top-20 <b>79/200</b><br><span class="mint">개선 15건</span> · <span class="orange">악화 10건</span> / 차이 <b class="mint">+2.5%p</b> / 95% 구간 <b class="orange">−2.5~+7.5%p</b></div>',
 '“왜 올랐는가”는 단일 원인보다 표본·유형·실제 실패 사례로 설명',
 '질문 유형을 유지한 대응 bootstrap 10,000회. 기사·주제 의존성과 생성 반복 변동을 반영하지 않은 탐색적 구간이다. 신규100은 질문 ID가 분리되지만 주제 독립 평가가 아니다.')

slide('09 / RECOMP 문장 배치 · 가설','기사의 문장 흐름을 복원하면 도움이 될까?',
 '<p>기존에는 질문 관련성 점수순으로 문장을 배치하여 서로 다른 기사가 섞일 수 있었음.</p>'+
 '<div class="cols">'+box('기존 · 점수순','기사 A의 뒤쪽 문장<br>→ 기사 B의 문장<br>→ 기사 A의 앞쪽 문장')+box('수정 · 기사별 원문 순서','기사 A의 선택 문장들을 원문 순서로<br>→ 기사 B의 선택 문장들을 원문 순서로<br><br>기사 순서는 각 기사 최고 점수 기준')+'</div>'+
 small('같은 100질문 · 선택 문장·제목 블록·토큰 수·근거 보존을 질문별로 동일하게 유지. 기본 방식도 새로 생성해 비교.'),
 '문맥 연결의 이득과 핵심 문장 위치 변화의 손실을 함께 확인',
 'RECOMP 공식 HotpotQA 추출 모델을 사용한 기존 중복 제거·토큰 예산 설정에서, 자체 배치 규칙만 추가했다. 기사 전체를 복원한 것이 아니라 이미 선택한 문장들만 재정렬했다.')

slide('10 / RECOMP 문장 배치 · 결과','같은 정보를 줬지만 정답은 42개 → 39개',
 '<div class="flow">'+metric('42/100','기존 점수순')+'<b>→</b>'+metric('39/100','기사별 원문 순서',True)+'</div>'+
 table(['변화','질문 수','함께 고정·측정한 항목'],[
 ['오답 → 정답',hi('2개'),'평균 입력 토큰: 두 방식 모두 '+hi('5,772.19')],
 ['정답 → 오답',hi('5개',True),'모든 지정 근거 보존: 두 방식 모두 25/100'],
 ['정오답 유지','93개','평균 준비+생성 시간: 21.69초 → 21.88초']])+
 small('EM 차이 '+hi('−3%p',True)+' · 95% 대응 bootstrap 구간 '+hi('−8~+2%p',True)+' · 각 조건 1회 생성 · 기존 100질문의 탐색 실험'),
 '배치 변경의 일관된 이득은 확인하지 못함',
 '93개는 정오답 상태가 같은 질문 수이며 출력 문자열이 모두 동일하다는 뜻은 아니다. 기존 방식 재실행의 답변은 과거100개 답변과 모두 같았다. 선택 문장·토큰·지정 근거 동일성은100개 모두 확인했다.')

slide('11 / RECOMP 문장 배치 · 실제 사례 #773','OpenAI를 묻는 질문에서 Microsoft로 바뀜',
 '<p class="question large">2015년 말 설립되었으며,<br>GPT-4 비전 기능을 Turbo API와 함께 제공하려는 조직은?</p>'+
 '<div class="flow">'+metric('OpenAI','정답 / 기존 답변')+'<b>→</b>'+metric('Microsoft','배치 변경 후 답변',True)+'</div>'+
 '<div class="callout">이 질문에서는 <b class="mint">116문장</b>을 선택해 순서만 변경.<br>직접 단서 문장은 <b class="orange">2번째 → 31번째</b>로 이동. 입력 토큰은 <b class="mint">6,086개</b>로 동일.</div>',
 '세 문장만 바꾼 것이 아니라, 선택된 116문장 전체를 재배치',
 D[773]['query']+' / 질문은 화면에서 요약했다. 5,746은 선택 예산의 o200k 토큰 기준이며 Llama 실제 입력 토큰과 다르다. 이 사례의 o200k 입력은5,737이다.')

translations_before=[
 '일부 엔지니어가 “Apple GPT”라고 부르는 챗봇을 만들었지만, Apple은 소비자 공개 전략을 아직 정하지 않았다.',
 'OpenAI는 GPT-4 비전 기능을 곧 출시할 GPT-4 Turbo API와 함께 제공할 예정이라고 발표했다.',
 '이것은 OpenAI, ChatGPT와 그 밖의 목표에 어떤 의미가 있을까?']
translations_after=[
 'OpenAI의 DALL-E 3는 ChatGPT-4와 Bing Chat에 먼저 도입된 뒤, 이제 API로도 이용할 수 있다.',
 translations_before[1],
 'OpenAI의 챗봇 앱은 모바일 다운로드에서 크게 앞서지만, 매출 기준으로는 1위 AI 앱이 아니다.']
for before in [True,False]:
    neighbors=P['before_neighbors' if before else 'after_neighbors'];tr=translations_before if before else translations_after
    start=1 if before else 30
    body='<div class="sentences">'+''.join(f'<div class="sentence {"target" if i==1 else ""}"><b>{start+i}</b><div><p>{tr[i]}</p><p class="english">{e(v["text"])}</p></div></div>' for i,v in enumerate(neighbors))+'</div>'
    slide('12 / 실제 입력의 앞뒤 문장' if before else '13 / 실제 입력의 앞뒤 문장',
      '변경 전 · 관련성 점수순' if before else '변경 후 · 기사별 원문 순서',body,
      '직접 답을 가리키는 문장이 입력의 두 번째에 위치' if before else '같은 문장이 기사 안의 원문 위치에 따라 31번째로 이동',
      '영문은 실제 입력 원문, 한글은 이해를 위한 번역·축약이다. 화면의 앞뒤3문장은 모두 같은 기사48에서 선택되었다. 번호는 전체116개 선택 문장 중 입력 순번이다.')

slide('14 / RECOMP 문장 배치 · 이동 경로','왜 하필 31번째였는가?',
 '<p>기사 A가 먼저 배치됨: 해당 기사에서 점수가 가장 높은 문장이 전체 1위였기 때문.</p>'+
 '<div class="articlebar"><div style="flex:83">기사 A · 83문장</div><div style="flex:21">기사 B<br>21문장</div><div style="flex:12">기사 C<br>12문장</div></div>'+
 '<div class="positionbar"><div style="flex:30">원문에서 먼저 나오는<br>선택 문장 30개</div><b>핵심 문장</b><div style="flex:52">원문에서 뒤에 나오는<br>선택 문장 52개</div></div>'+
 '<p class="formula">앞선 기사 0개 문장 ＋ 같은 기사 앞쪽 30문장 ＋ 본문 1 = <strong>31번째</strong></p>'+
 small('기사 A: ChatGPT: Everything you need to know about the AI-powered chatbot<br>핵심 문장 원문 시작 위치: 13,537번째 문자 · 선택 문장들의 원문 위치와 대조 확인'),
 '관련성 점수가 내려간 것이 아니라, 정렬 기준이 바뀐 결과',
 '문자 위치는0부터 센 값이다. 기사 전체의31번째 문장이라는 뜻이 아니라, 선택된 문장 중31번째다. 30+1+52=83,83+21+12=116.')

slide('15 / RECOMP 문장 배치 · 해석','문맥 연결과 핵심 단서 노출 사이의 절충',
 '<div class="cols">'+box('확인한 사실','같은 문장·같은 토큰에서 답이 바뀜.<br>OpenAI 단서는 2 → 31번째로 이동.<br>정답 2건 회복, 5건 손실.')+
 box('아직 확인하지 못한 원인','앞쪽 핵심 단서의 영향이 줄었을 가능성.<br>다른 문장·기사의 위치도 함께 바뀌었으므로<br><b>이 한 문장의 이동만 원인이라고 단정 불가.</b>',True)+'</div>'+
 '<div class="callout">반대 사례 #1178: <b>Unknown → Yes</b><br>같은 기사의 Gemini 관련 문장 두 개가 <b>1·9번째 → 64·65번째</b>로 인접.<br><span class="muted">문장 연결이 도움을 줬을 가능성도 있으나, 이 역시 분리 검증이 필요.</span></div>',
 '기사별 배치 전체를 채택하기보다, 도움이 된 요소를 분리할 필요',
 'OpenAI 사례만으로 모든 악화 원인을 설명하지 않는다. #1178의 인접성 효과도 다른 위치 변경을 통제한 인과 결과가 아니다.')

slide('후속 후보 ① · 미실행','기사 묶음과 내부 정렬을 따로 비교하는 이유',
 '<p>이번에는 <b class="mint">기사로 묶기</b>와 <b class="orange">원문 순서로 바꾸기</b>를 동시에 적용했음.</p>'+
 table(['조건','예시: 같은 세 문장을 배치','분리하려는 효과'],[
 ['A · 기존 점수순','A기사 뒤쪽 → B기사 문장 → A기사 앞쪽','기존 기준'],
 ['B · 기사별 묶음 + 내부 점수순','A기사 뒤쪽 → A기사 앞쪽 → B기사 문장','A↔B: 기사로 묶는 효과'],
 ['C · 기사별 묶음 + 내부 원문순','A기사 앞쪽 → A기사 뒤쪽 → B기사 문장','B↔C: 내부 정렬 효과']],'wrap')+
 '<div class="callout">선택 문장·입력 토큰은 동일하게 유지.<br>별도 사례 실험에서는 #773의 단서 <b class="orange">한 문장만</b> 이동해 위치 영향을 확인.</div>',
 '42 → 39의 변화가 어느 변경에서 생겼는지 구분하는 실험',
 'B 조건은 아직 미실행이다. 예시의 세 문장은 정렬 규칙 설명용이며 실제 선택 문장 수를 의미하지 않는다. 단서 한 문장 이동 실험은 다른 문장의 상대 순서를 유지하는 진단용 후보다.')

slide('후속 후보 ② · 설계안 / 미실행','추가 검색 전에 근거가 빠진 위치를 확인',
 table(['현재 상태','대응 후보'],[
 ['Top-40에 근거가 있었지만 RECOMP가 제외','같은 Top-40 안에서 문장 재선택'],
 ['선택 입력에서 필요한 정보의 근거를 찾지 못함','원래 Top-40을 점검한 뒤 외부 후보 추가 검색'],
 ['필요한 근거가 입력에 있지만 Unknown','문맥·문장 위치·관계 해석을 먼저 진단']],'wrap')+
 '<div class="callout">운영 시점에는 정답 근거를 모름.<br>질문의 정보 요구별로 <b class="mint">뒷받침 문장 ID</b>를 찾는 점검을 시도하고,<br>이 판정이 실제 누락을 얼마나 잘 찾는지 별도 평가.</div>',
 'Unknown만으로 검색 부족을 단정하지 않음',
 '표의 실제 근거 상태는 사후 분석으로 구분한다. 실행 시점에는 정답 근거를 사용할 수 없으므로 모델 기반 점검도 오류가 있는 판정기로 평가해야 한다. 정답 근거는 사후 채점에만 사용한다.')

slide('후속 후보 ② · 설계안 / 미실행','연결 대상을 유지한 2차 검색어 구성',
 '<p class="question">설명용 질문: “A회사 창업자가 태어난 도시는?”</p>'+
 '<div class="cols compact">'+box('확인된 정보','“김민수는 A회사를 창업했다.”<br><br>연결 대상: <b class="mint">김민수</b><br>아직 찾지 못한 정보: <b class="orange">출생지</b>')+
 box('2차 검색어 후보','<b class="mint">“김민수 출생지”</b><br><br>확인된 대상 + 부족한 관계를 결합.<br>대상 자체가 미확인이라면 먼저 창업자를 검색.')+'</div>'+
 '<p class="process">원래 Top-40 점검 → 전체 자료에서 검색 <b class="mint">최대 1회</b><br>→ 기존·새 후보 통합 → 중복 제거 → <b class="mint">같은 최종 입력 예산</b>으로 재선택</p>'+
 small('Adaptive-RAG의 경로 선택 아이디어를 참고한 자체 설계안. 공식 구현을 그대로 결합한 결과가 아님. <a href="https://aclanthology.org/2024.naacl-long.389/">논문</a>'),
 '검색을 반복하는 것보다, 무엇을 더 찾아야 하는지 구체화',
 '인물과 회사는 가상 예시다. 확인된 대상도 잘못 추출될 수 있으므로 근거 문장과 대조해야 한다. 후보 수·검색 방식·점검 기준은 개발용 질문에서 정하고 평가 질문에서는 고정한다.')

slide('후속 후보 ② · 평가 설계 / 미실행','더 검색한 효과와 조건 판단의 효과를 분리',
 table(['조건','확인할 내용'],[
 ['추가 검색 없음','기존 RECOMP 기준'],
 ['항상 한 번 추가 검색','검색 기회를 늘렸을 때의 품질·비용'],
 ['필요하다고 판단할 때만 추가 검색','조건 판단이 유용한 질문을 골랐는지']],'wrap')+
 '<div class="cols compact">'+box('품질','EM/F1 · 오답 회복 건수<br>기존 정답을 망친 건수<br>추가 검색이 실제 누락 근거를 찾은 비율')+
 box('비용','점검·검색어 생성·2차 검색·재선택<br>전체 호출·토큰·평균/p95 시간<br>최종 입력 예산과 모델 조건 고정',True)+'</div>',
 '우선 기존 기록으로 누락 위치를 분석한 뒤, 소수 질문에서 작동을 검증',
 '조건부와 항상 검색 조건에 동일한 점검·검색어 구성 절차를 적용해 검색 허용 조건의 차이를 비교한다. 추가 계산을 포함한 비교가 필요하다. 허용할 품질 손실이나 보편적 효용 점수는 가정하지 않는다.')

# Appendices retain quality/cost controls without interrupting the main narrative.
controls=['top5','top10','top18','top19','top20','top21','top22','top40','car_raw','taak_wide','recomp_dedup5746','long_reduced50']
rows=[]
for m in controls:
    x=S['누적200'][m]
    rows.append([NAMES[m],hi(f'{x["correct"]}/200') if m=='recomp_dedup5746' else f'{x["correct"]}/200',hi(pct(x['em'])) if m=='recomp_dedup5746' else pct(x['em']),f'{100*x["f1"]:.2f}',f'{x["input_tokens"]:,.1f}',pct(x['all_gold']),pct(x['fact_recall'])])
slide('부록 A / 누적 200 · 품질과 입력량','근접한 고정 개수 기준까지 함께 비교',
 table(['방법','EM 정답','EM','F1','입력 토큰','모든 근거','평균 근거'],rows,'tiny')+
 small('F1은 0~100 · 모든 근거=지정 근거 전체 보존 비율 · 평균 근거=질문별 근거 보존 비율의 평균'),
 '근거 보존과 실제 정답률은 서로 다른 평가 지표',
 'Top-18~22는 실제 입력 토큰과 선택 개수의 근접 비교 기준이다. Top-23은 신규100에서만 평가해 누적200 답변 결과는 없다. LongLLMLingua는 원문 보존 지표가 답변 가능성을 완전히 대변하지 못한다.')

rows=[]
for m in controls+['top23']:
    x=T['methods'][m]
    pre=x['preprocess_seconds']['mean']
    pretext=f'{pre:.3f}' if pre>=.001 else '&lt;0.001'
    timetext=f'{x["measured_sum_seconds"]["mean"]:.2f} / {x["measured_sum_seconds"]["p95"]:.2f}'
    rows.append([NAMES[m],f'{x["em"]["mean"]*100:.1f}%',f'{x["input_tokens"]["mean"]:,.0f}',f'{x["selector_seconds"]["mean"]:.4g} / {x["selector_seconds"]["p95"]:.4g}',hi(pretext,True) if m=='long_reduced50' else pretext,hi(timetext,True) if m in ['top40','long_reduced50'] else hi(timetext) if m in ['top20','recomp_dedup5746'] else timetext])
slide('부록 B / 신규 100 · 같은 표본의 시간','前처리와 답변 생성 비용을 함께 비교'.replace('前','전'),
 table(['방법','EM','입력 토큰','선택 평균 / p95 초','준비 평균 초','준비+생성 평균 / p95 초'],rows,'tiny')+
 small('준비=질문 인코딩·선택/압축·입력 구성. 생성=모델 로딩·입력 처리·출력 생성 등 실제 요청 시간.'),
 '검색과 오프라인 문장 벡터화는 제외 · 미측정 비용은 0이 아님',
 '모두 신규100의 동일 질문을 사용했다. 선택 시간은 구현별 기록 경계이며 입력 준비 전체와 구분한다. 초기 검색과 사전 문장 벡터 생성은 기존 결과·캐시를 사용했다. CPU 압축 및 로컬 생성 환경의 관찰로, 다른 하드웨어 성능으로 일반화하지 않는다.')

rows=[]
base=T['methods']['top40']
for m in ['top20','car_raw','taak_wide','recomp_dedup5746','long_reduced50']:
    x=T['methods'][m]
    rows.append([NAMES[m],hi(f'{(1-x["input_tokens"]["mean"]/base["input_tokens"]["mean"])*100:.1f}%'),delta((x['all_evidence']['mean']-base['all_evidence']['mean'])*100)+'%p',delta((x['em']['mean']-base['em']['mean'])*100)+'%p',hi(f'{x["measured_sum_seconds"]["mean"]:.2f}초',m=='long_reduced50')])
slide('부록 C / 신규 100 · 절감과 품질의 절충','입력을 줄인 효과와 선택의 이점을 구분',
 table(['방법','Top-40 대비 토큰 절감','모든 근거 변화','EM 변화','준비+생성'],rows)+
 '<p class="small">비슷한 입력량의 Top-20과 RECOMP는 신규 100질문에서 모두 EM 42%.<br>동일 정답 수가 동일 정답 질문을 의미하지 않으며, 누적 200에서는 RECOMP의 개선 15건·악화 10건.<br>LongLLMLingua는 토큰을 줄였지만, CPU 압축 비용을 합치면 Top-20보다 오래 걸림.</p>',
 '허용 가능한 품질 손실을 정하지 않았으므로 단일 효용 순위는 제시하지 않음',
 '표의 모든근거 변화는 원문 보존 평가이며 실제 정답률과 다르다. 상대 비교는 같은 신규100에서만 수행했다.')

slide('부록 D / 실험 범위와 재현 조건','공통 조건과 해석의 한계',
 table(['항목','조건'],[
 ['데이터','MultiHop-RAG · 고정 검색 Top-40 · 누적 200질문'],
 ['생성 모델','Ollama 0.33.3 · Llama 3.2 3.2B Q4_K_M · 동일 모델 digest'],
 ['생성 설정','temperature 0 · seed 20261029 · context 16,384 · 최대 출력 64토큰'],
 ['기법 설정','CAR 기본 / TAA-k 범위 확대 / RECOMP 중복 제거 / LongLLMLingua 수정'],
 ['재현 범위','공통 데이터에 적용한 실험 · 원 논문 전체 성능의 재현이 아님'],
 ['통계·제약','기존100 재사용 · 주제 공유 가능 · 조건별1회 생성 · 출력 제한 사례 유지']])+small('RECOMP 공식 추출 모델 사용. LongLLMLingua 공식 알고리즘에 CPU용 GPT-2 대체 모델 적용.<br>CAR·TAA-k의 출처 및 이식 범위는 논문별 상세 실험 기록을 따름. 기사별 배치 변경은 자체 수정.'),
 '관찰 결과 · 원인 후보 · 후속 검증을 구분하여 보고',
 '질문확대분석/analysis.json, 신규100/results/summary.json, RECOMP문장배치실험/summary.json 및 OpenAI사례/proof.json을 읽어 생성했다. 답변 EM/F1은 정답 비교, 근거 지표는 지정 원문 보존 기준이다.')

fixed=read('experiments/answer_eval200_20261110/results/fixed_trend.json')
xs=[];ys=[]
for k in range(1,41):
    rr=[r for r in fixed if r['method']==f'top{k}']
    assert len(rr)==100
    xs.append(sum(r['expected_prompt_tokens'] for r in rr)/100)
    ys.append(sum(r['all_evidence'] for r in rr))
fig,ax=plt.subplots(figsize=(12,4.1),facecolor='#172126');ax.set_facecolor('#172126')
ax.plot(xs,ys,color='#8fa4af',lw=2,label='고정 Top-1~40')
for k in [5,10,20,40]:
    ax.scatter(xs[k-1],ys[k-1],c='#f4f7f7',s=32);ax.annotate(f'Top-{k}',(xs[k-1],ys[k-1]),xytext=(9,5),textcoords='offset points',fontsize=12)
for m,color,marker in [('car_raw','#a9b7cf','s'),('taak_wide','#ffad78','^'),('recomp_dedup5746','#65dcc0','o'),('long_reduced50','#b5a3ed','X')]:
    v=T['methods'][m];ax.scatter(v['input_tokens']['mean'],v['all_evidence']['mean']*100,c=color,marker=marker,s=90,label=NAMES[m],zorder=5)
ax.set_xlabel('평균 실제 LLM 입력 토큰');ax.set_ylabel('모든 지정 근거 보존 (%)');ax.set_ylim(0,45);ax.set_xlim(0,12500);ax.grid(alpha=.15);ax.legend(loc='upper left',fontsize=12,frameon=False,labelcolor='#f4f7f7');fig.tight_layout(pad=1.4);fig.savefig(OUT/'fixed_trend.png',dpi=150,facecolor=fig.get_facecolor());plt.close(fig)
uri='data:image/png;base64,'+base64.b64encode((OUT/'fixed_trend.png').read_bytes()).decode()
slide('부록 E / 신규 100 · 고정 개수 전체 경향','Top-1~40의 입력량·근거 보존 관계',
 '<img class="chart" src="'+uri+'" alt="신규100의 고정 Top-1부터40까지 입력 토큰과 모든 지정 근거 보존 비율, 네 선택 압축 방법을 비교한 그래프">'+small('고정 Top-1~40의 입력·근거 지표는 모두 계산. 답변 생성은 평가한 대표 설정에 한정하며 곡선은 답변 EM이 아님.'),
 '입력 증가에 따른 근거 보존 추세와 유사 입력량의 선택 결과를 비교',
 'expected_prompt_tokens는 생성 모델 토크나이저로 계산한 입력 길이이며 평가한 설정에서는 실제 토큰과 대조했다. LongLLMLingua의 원문 보존은 압축 의미 보존과 다를 수 있다.')

slide('부록 F / 시간 지표','평균과 p95는 서로 다른 기다림을 나타냄',
 '<div class="cols compact">'+box('평균 시간','전체 처리 시간의 평균.<br><br>보통 어느 정도의 처리 비용이 드는지<br>요약하는 지표.')+
 box('p95 시간','처리 시간의 <b class="orange">95백분위값</b>.<br><br>대략 95%의 질문이 이 시간 이내에 끝남.<br>느린 질문에서의 대기 시간을 확인.',True)+'</div>'+
 '<div class="callout">실측 · 신규 100질문 Top-20의 입력 준비+생성<br>평균 <b class="mint">21.35초</b> / p95 <b class="orange">25.93초</b></div>'+
 small('p95는 최댓값·정답률·신뢰구간이 아님. 표본 백분위 계산법에 따라 경계값을 보간할 수 있음.'),
 '평균이 비슷해도 느린 질문에서의 지연은 다를 수 있음',
 '같은 질문과 같은 측정 경계에서 비교해야 한다. 해당 수치는 초기 검색과 사전 문장 벡터화를 제외한 입력 준비 및 실제 생성 요청의 합이다.')

slide('부록 G / 미팅 질문 · 현재 구현','멀티홉 질문을 평가했지만 질문 분해는 하지 않음',
 '<p class="process">질문 전체를 인코딩 → Top-40의 각 문장과 내적 점수 계산<br>→ 전체 순위 → 같은 기사·동일 문장 제거 → 예산 내 선택</p>'+
 table(['교수님 질문','현재 확인한 범위'],[
 ['각 질문은 몇 홉인가?','별도 홉 라벨 없음. 지정 근거 수 2개: 96질문 / 3개: 77 / 4개: 27'],
 ['싱글홉도 평가했는가?','현재 공통 평가는 MultiHop-RAG. 별도 싱글홉 실험은 미진행'],
 ['홉별로 검색·문장 선택을 하는가?','질문 전체로 점수를 계산. 하위 질문 분해·홉별 검색은 없음'],
 ['연결 근거는 어디에서 빠지는가?','검색 Top-40 → 선택 문장 → 최종 답변을 사례별로 추적할 필요']],'wrap')+
 small('후속 분석 후보: 순차 연결과 병렬 비교를 구분하고 각 근거의 역할을 표시. 지정 근거 개수를 추론 단계 수로 바로 환산하지 않음.'),
 '근거 개수·홉 수·검색 횟수를 구분',
 '200질문의 evidence_list를 집계한 수치다. 코드에서 질문 전체 인코딩과 동일 기사·동일 문장 문자열 중복 제거를 확인했다. 현재 중복은 검색 조각의 겹치는 문장에서도 발생하며 홉별 결과를 합쳐서 생긴 중복이 아니다.')

css='''
:root{--bg:#172126;--mint:#65dcc0;--orange:#ffad78;--panel:#203139;--r-background-color:#172126}
.reveal-viewport{--r-background-color:#172126}.reveal .slides{text-align:left}
.reveal .eyebrow{top:30px;left:54px;width:1172px;font-size:20px;color:var(--mint)}
.reveal h1{top:72px;left:54px;width:1172px;font-size:40px;line-height:1.25}
.reveal .body{position:absolute;top:144px;left:54px;width:1172px;height:452px}
.reveal .body p{font-size:23px;line-height:1.55}.reveal .body .lead{font-size:29px;margin-bottom:32px}
.reveal .takeaway{top:632px;left:54px;width:1172px;font-size:27px;border-top:1px solid var(--line);padding-top:18px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:28px;margin-top:24px}.cols.compact{gap:20px;margin-top:18px}
.box{background:var(--panel);border-top:3px solid var(--mint);padding:26px 28px;min-height:220px}
.box.warn{border-color:var(--orange)}.reveal .box h2{font-size:27px;color:var(--mint);margin-bottom:20px}
.box.warn h2{color:var(--orange)}.reveal .box p{font-size:24px;line-height:1.7}.compact .box{min-height:150px;padding:20px}.reveal .compact .box p{font-size:21px}.reveal .compact .box h2{margin-bottom:10px;font-size:24px}
.flow{display:flex;align-items:center;justify-content:center;gap:28px;margin:30px 0}.flow>b{font-size:34px;color:var(--muted)}
.metric{min-width:160px;text-align:center}.metric b{display:block;font-size:58px;color:var(--mint)}.metric span{font-size:22px;color:var(--muted)}
.reveal table{width:100%;border-collapse:collapse;font-size:23px;font-variant-numeric:tabular-nums;margin:0}
.reveal th{color:var(--mint);font-weight:650;font-size:21px}.reveal td,.reveal th{padding:15px 12px;border-bottom:1px solid #40535c;text-align:left;vertical-align:middle;white-space:nowrap}
.reveal td:first-child,.reveal th:first-child{padding-left:0}.reveal td small{display:block;font-size:15px;color:var(--muted);line-height:1.2;margin-top:2px}
.reveal table.dense{font-size:21px}.reveal table.dense td,.reveal table.dense th{padding:7px 11px}.reveal table.dense th{font-size:18px}
.reveal table.tiny{font-size:18px}.reveal table.tiny td,.reveal table.tiny th{padding:6px 10px}.reveal table.tiny th{font-size:17px}
.reveal .body .small{font-size:18px;color:var(--muted);line-height:1.5;margin-top:15px}.callout{margin-top:24px;padding:18px 22px;border-left:4px solid var(--mint);font-size:25px;line-height:1.55;background:#203139}
.muted{color:var(--muted)}.numbered p{margin-bottom:20px!important}.numbered b{display:inline-block;color:var(--mint);font-size:30px;margin-right:16px}
.reveal .question{font-size:26px;padding:16px 20px;background:var(--panel)}.reveal .question.large{font-size:31px;text-align:center;padding:25px}.quote{border-left:3px solid var(--mint);padding:16px 20px;background:var(--panel)}.quote>b{font-size:19px;color:var(--mint)}
.reveal .body .english{font-size:18px;line-height:1.45;color:#c0ccd1;margin-top:8px;word-break:normal;overflow-wrap:normal}.reveal .body .translation{font-size:21px;margin-top:13px}
.reveal .body .result{margin-top:22px;font-size:27px}.sentences{display:grid;gap:16px}.sentence{display:grid;grid-template-columns:56px 1fr;gap:18px;padding:18px;background:var(--panel);border-left:4px solid transparent}.sentence>b{color:var(--muted);font-size:30px}.sentence.target{border-color:var(--mint)}.sentence.target>b{color:var(--mint)}.reveal .sentence p{font-size:24px;line-height:1.45}
.articlebar,.positionbar{display:flex;gap:5px;margin-top:30px;height:82px;text-align:center}.articlebar>div{background:#31474f;display:flex;align-items:center;justify-content:center;font-size:21px;min-width:100px}.articlebar>div:first-child{background:#296657}.positionbar{height:110px;margin-top:24px}.positionbar>div{display:grid;place-items:center;background:#263c44;font-size:23px}.positionbar>b{background:var(--mint);color:var(--bg);display:grid;place-items:center;padding:0 22px;font-size:25px}
.reveal .body .formula{font-size:28px;text-align:center;margin-top:24px}.formula strong{color:var(--mint)}
@media print{.reveal .slides section{break-after:page}.reveal .takeaway{color:#f4f7f7}}
.reveal table{line-height:1.2}.reveal td,.reveal th{padding:12px 10px}
.reveal td small{display:inline;font-size:15px;margin-left:7px;line-height:1.1;vertical-align:baseline}
.reveal table.dense{font-size:20px;line-height:1.1}.reveal table.dense td,.reveal table.dense th{padding:9px 8px}.reveal table.dense td small{display:block;margin:3px 0 0;font-size:14px;line-height:1.1}
.compact .box{padding:16px;min-height:140px}.reveal .compact .box p{line-height:1.5}
.reveal .chart{display:block;width:1172px;height:400px;object-fit:contain;margin:0}
.reveal table.dense td small{display:inline;margin:0 0 0 6px;font-size:13px}
.reveal table.tiny{line-height:1.1}.reveal table.tiny td,.reveal table.tiny th{padding:4px 9px}
.reveal strong.mint,.reveal b.mint{color:var(--mint);font-weight:780}.reveal strong.orange,.reveal b.orange,.metric.warn b{color:var(--orange);font-weight:780}
.reveal .body .definition{font-size:20px;color:#c0ccd1}.reveal .body .process{font-size:26px;line-height:1.7;margin-top:18px}
.reveal table.wrap{font-size:21px;margin-top:18px}.reveal table.wrap td,.reveal table.wrap th{white-space:normal;line-height:1.4;padding:11px 12px}
.reveal table.wrap td:first-child{width:29%}.reveal .body a{color:var(--mint)}
.reveal table.wrap td:first-child:nth-last-child(2){width:44%}
'''
(OUT/'theme.css').write_text((OUT/'theme.css').read_text()+css)
starter=(STARTER/'index.html').read_text()
start=starter.index('    <div class="slides">')+len('    <div class="slides">')
end=starter.index('\n    </div>\n  </main>')
page=starter[:start]+'\n'+ '\n'.join(slides)+starter[end:]
page=page.replace('AI 업무 자동화 | 강의 샘플','질문 확대와 RECOMP 문장 배치 실험').replace('AI 업무 자동화 강의','연구 진행 보고')
page=page.replace('발표 노트','실험 상세').replace('노트 닫기','상세 닫기')
(OUT/'index.html').write_text(page)
# Single-file version bundles local licensed runtime and font for email/offline viewing.
single=page
for href in ['vendor/reveal.css','theme.css']:
    content=(OUT/href).read_text()
    if href=='theme.css':
        font=base64.b64encode((OUT/'vendor/PretendardVariable.woff2').read_bytes()).decode()
        content=content.replace("vendor/PretendardVariable.woff2",'data:font/woff2;base64,'+font)
    single=single.replace(f'<link rel="stylesheet" href="{href}">','<style>'+content+'</style>')
for src in ['vendor/reveal.js','vendor/lucide.min.js','deck.js']:
    code=(OUT/src).read_text().replace('</script','<\\/script')
    single=single.replace(f'<script src="{src}"></script>','<script>'+code+'</script>')
licenses='\n'.join((OUT/'vendor'/f).read_text() for f in ['THIRD-PARTY.md','Pretendard-LICENSE','reveal-LICENSE','lucide-LICENSE'])
single=single.replace('</body>','<script type="text/plain" id="third-party-licenses">'+licenses.replace('</script','<\\/script')+'</script></body>')
(OUT/'연구진행보고_단일파일.html').write_text(single)
sources=['output/2026-11-10/질문확대분석/analysis.json','experiments/answer_eval200_20261110/results/summary.json','experiments/recomp_order_20261110/results/summary.json','output/2026-11-10/RECOMP문장배치실험/OpenAI사례/proof.json','experiments/answer_eval200_20261110/results/fixed_trend.json','experiments/result_interpretation_20261111/paired200.json']
(OUT/'sources.json').write_text(json.dumps({'slides':len(slides),'sources':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources}},indent=2,ensure_ascii=False))
print(json.dumps({'slides':len(slides),'single_file_bytes':len(single.encode()),'output':str(OUT)},ensure_ascii=False))
