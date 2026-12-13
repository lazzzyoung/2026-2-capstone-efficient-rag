"""Publish dated, plain-language reading pages without rerunning experiments."""
from pathlib import Path
import json,html,shutil,os,hashlib
ROOT=Path(__file__).resolve().parents[1]
DATE='2026-10-07';OUT=ROOT/'output'/DATE
E=lambda x:html.escape(str(x));pct=lambda x:f'{x*100:.2f}%'
CSS='''*{box-sizing:border-box}body{margin:0;background:#172126;color:#f5f7f4;font:18px/1.8 Arial,"Apple SD Gothic Neo",sans-serif}main{max-width:1080px;margin:auto;padding:36px 28px 80px}h1{font-size:clamp(30px,4vw,46px);line-height:1.3;letter-spacing:-.03em}h2{font-size:27px;line-height:1.4;margin-top:0}h3{font-size:20px;color:#65dcc0}p,li{color:#c1cdd2}strong,b{color:#fff}a{color:#65dcc0;text-underline-offset:4px}section{padding:32px 0;border-top:1px solid #3a4e58}.eyebrow{color:#65dcc0;font-size:14px;font-weight:bold}.lead{font-size:23px;color:#fff}.muted,.small{font-size:14px;color:#b4c3ca}.box,.card,details{background:#22323a;padding:23px;border-radius:12px;margin:18px 0}.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}.grid .card{margin:0}.big{font-size:32px;color:#65dcc0;font-weight:bold}.warn{color:#ffad76}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;font-size:16px}th,td{text-align:left;vertical-align:top;padding:13px 15px;border-bottom:1px solid #42555f;min-width:105px}th{color:#65dcc0}nav{display:flex;gap:10px 18px;flex-wrap:wrap;font-size:14px;margin:18px 0 26px}summary{cursor:pointer;font-weight:bold}details p:last-child{margin-bottom:0}.chips{display:grid;grid-template-columns:repeat(10,1fr);gap:6px;margin:12px 0}.chip{text-align:center;border-radius:5px;background:#254f4a;color:#90f0d9;border:2px solid transparent;padding:5px 0}.chip.gold{border-color:#ffe184}.chip.removed{background:#333c42;color:#7c8b93}.chip.lost{background:#573c2e;border-color:#ffad76;color:#ffcfad}.arrow{font-size:25px;color:#ffad76;text-align:center}.bar{height:27px;border-radius:5px;background:#65dcc0;min-width:2px}.bar.orange{background:#ffad76}.barrow{display:grid;grid-template-columns:155px 1fr 70px;gap:14px;align-items:center;margin:14px 0;font-size:16px}.bartrack{background:#31434c;border-radius:5px}code{color:#ffad76;overflow-wrap:anywhere}blockquote{border-left:4px solid #65dcc0;background:#22323a;padding:20px;margin:20px 0}img{max-width:100%}.status{display:inline-block;border:1px solid #536a75;padding:2px 9px;border-radius:30px;font-size:13px;color:#bdccd2}.card a.title{font-size:25px;font-weight:bold}.note{border-left:3px solid #ffad76;padding-left:16px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:15px}@media(max-width:700px){body{font-size:16px}main{padding:25px 17px}h2{font-size:23px}.grid{grid-template-columns:1fr}.barrow{grid-template-columns:115px 1fr 58px;gap:8px;font-size:14px}.box,.card,details{padding:18px}th,td{padding:10px}}'''
def table(headers,rows):return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def section(id,title,body):return f'<section id="{id}"><h2>{title}</h2>{body}</section>'
def page(title,body,home=True):return '<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+E(title)+'</title><style>'+CSS+'</style><main>'+('<a class="small" href="../index.html">← '+DATE+' 전체 자료</a>' if home else '')+body+'</main></html>'
def save(name,body):
 from oct23_report_updates import decorate
 folder=OUT/name;folder.mkdir(parents=True,exist_ok=True);(folder/'index.html').write_text(decorate(page(name+' 실험 보고서',body),folder/'index.html'))
def snapshot(name,src,extras=()):
 target=OUT/name/'자료';target.mkdir(parents=True,exist_ok=True)
 for p in src.iterdir():
  if p.is_file() and p.suffix in ['.json','.jsonl','.csv','.npz','.svg','.png'] and not p.name.startswith('report-'):shutil.copy2(p,target/p.name)
 for p in extras:shutil.copy2(p,target/p.name)
 return target

def car():
 from car_explanation_sections import implementation,environment,normalization,comparison,distribution
 from tradeoff_report import render as tradeoff_render
 src=ROOT/'experiments/car_study';s=json.loads((src/'results/summary.json').read_text());fixed=json.loads((src/'results/fixed_topk_summary.json').read_text());a=s['methods']['car_raw'];b=s['methods']['car_normalized'];audit=json.loads((src/'results/top20_audit.json').read_text())
 snapshot('CAR',src/'results',[src/'protocol.json',src/'README.md'])
 intro='<div class="eyebrow">CAR · '+DATE+' 정리 · 원래 방식과 수정한 방식 비교 완료</div><h1>CAR는 어떤 기술이고,<br>우리 실험에서도 효과가 있었을까?</h1><p class="lead">AI에게 자료를 주기 전에,<br><b>“검색한 문서를 몇 개까지 남길까?”</b>를 정하는 기술입니다.</p><nav><a href="#what">기술 이해</a><a href="#paper">논문 결과</a><a href="#environment">실험 환경</a><a href="#ours">우리 결과</a><a href="#compare">논문과 비교</a><a href="#change">바꿔 본 내용</a><a href="#normalization-visual">정규화 그림</a><a href="#car-distribution">선택 개수 분포</a><a href="#tradeoff">품질·비용 절충</a><a href="#meaning">프로젝트 적용</a></nav>'
 body=section('what','1. CAR는 무엇을 하는 기술인가?', '<p>질문에 답하려고 문서 40개를 찾았다고 해보겠습니다. 전부 AI에게 주면 입력이 길어집니다. 그렇다고 항상 5개만 주면 중요한 자료를 놓칠 수 있습니다.</p><div class="box"><b>CAR의 생각: 검색 점수가 비슷한 문서들을 묶어 보고,<br>“여기부터는 덜 필요한 것 같다”는 경계 앞까지만 남기자.</b></div><p>예를 들어 쉬운 질문에는 적게, 여러 자료가 필요한 질문에는 많이 남기려는 방식입니다. 이때 <b>군집</b>은 점들이 모인 묶음이고, <b>경계</b>는 묶음이 바뀌는 지점입니다. 최종적으로 남기는 문서 수는 질문마다 달라질 수 있습니다.</p><p class="small">CAR 자체가 답을 작성하는 것은 아닙니다. 답을 작성할 AI에게 넘길 자료를 먼저 고르는 역할입니다. <a href="https://arxiv.org/html/2511.14769v1#S4">CAR 논문 §4</a></p>')
 body+=section('paper','2. 논문에서는 어떻게 확인했고, 무엇이 좋아졌나?',table(['실험','이 자료로 확인하려던 것'],[['CDP 질문 600개','개발 문서에서 필요한 정답 문서를 잘 남기는지'],['MultiHop-RAG 질문 2,556개','뉴스 여러 개를 함께 봐야 하는 질문에도 쓸 수 있는지'],['CDP 실제 서비스 질문 1,400개','실제 답변의 관련성·입력량·처리 시간이 어떻게 달라지는지']])+'<p>핵심 결과는 <b>“모든 문서를 주는 것보다 적게 주면서, 답변의 관련성을 비슷하게 유지했다”</b>입니다. 아래는 논문의 실제 서비스 실험입니다.</p>'+table(['논문 속 방법','평균 문서 수','AI 입력량<br>토큰','답변 관련성<br>높을수록 좋음'],[['항상 40개 전달','40.00','34,472','0.90'],['CAR로 선택','15.57','13,477','0.89']])+'<p>입력량은 약 61% 줄었고, 답변 관련성 점수는 0.90에서 0.89로 바뀌었습니다. 다만 이 점수는 <b>정답률과 같은 뜻이 아닙니다.</b> 논문의 검색 실험에서도 필요한 자료를 찾는 정도와 남긴 문서 수를 함께 비교했습니다.</p><p class="small">출처: <a href="https://arxiv.org/html/2511.14769v1#S5">CAR 논문 §5·Table 1–3</a>. “토큰”은 AI가 읽는 텍스트 분량의 단위입니다. 보통 입력 토큰이 줄면 생성 비용을 낮출 여지가 생깁니다.</p>')
 body+=section('implementation','구현 출처: 공개 저장소와 실행 코드는 다릅니다',implementation(table))
 body+=section('environment','실험 환경을 이렇게 정하고 고정한 이유',environment(table))
 body+=section('ours','3. 우리는 무엇을 시험했고, 결과는 어땠나?', '<div class="box"><b>“CAR 기본 구현”의 의미</b><p>논문 Algorithm 1을 참고해 우리가 작성한 독립 구현입니다. 저자의 공식 코드를 그대로 실행한 것이 아닙니다. 질문과의 거리는 0~1로 맞추고, 검색 순위는 1~40으로 사용하는 버전입니다.</p><p>이후 수정 실험에서는 순위만 0~1로 바꿨습니다. 따라서 “기본 구현”은 우리 수정 전 버전이며, 원 논문과 동일한 전체 실험 환경을 재현했다는 뜻은 아닙니다. 논문의 순위 스케일 설명에는 모호한 부분이 있어 두 방식을 구분했습니다.</p></div><p>뉴스 여러 개를 함께 봐야 하는 <b>MultiHop-RAG 질문 2,189개</b>를 사용했습니다. 질문마다 검색 결과 40개를 고정하고, CAR가 그중 몇 개를 남기는지 확인했습니다. <b>CAR 기본 구현의 입력은 40개, 출력은 평균 약 20개입니다.</b> 40개를 모두 전달하는 Top-40은 별개의 비교 방법입니다.</p><div class="box"><b>이번에 센 것: “정답에 필요한 근거를 모두 남긴 질문이 몇 개인가?”</b><p>질문 하나에 필요한 근거가 두 개라면, 두 개가 모두 남아야 성공으로 셉니다. 근거 하나라도 빠지면 성공으로 세지 않습니다. 아직 AI에게 답변을 만들게 하지는 않았습니다.</p></div>'+table(['우리 실험의 방법','평균 입력 토큰','필요한 근거를 모두 남긴 질문'],[['40개 전부 전달',f"{fixed[39]['prompt_tokens']:,.3f}",'869개 / 2,189개 · 39.70%'],['항상 20개 전달',f"{fixed[19]['prompt_tokens']:,.3f}",'523개 / 2,189개 · 23.89%'],['항상 10개 전달',f"{fixed[9]['prompt_tokens']:,.3f}",f"{fixed[9]['all_evidence_count']}개 / 2,189개 · {pct(fixed[9]['all_evidence'])}"],['CAR 기본 구현',f"{a['prompt_tokens']:,.3f}",f"{a['all_evidence_count']}개 / 2,189개 · {pct(a['all_evidence'])}"]])+'<p>CAR는 입력량을 줄였습니다. 그런데 대부분의 질문에서 20개를 남겨, <b>항상 20개를 주는 방법보다 더 잘 골랐다는 결과는 얻지 못했습니다.</b></p><details><summary>왜 40개를 전부 줘도 모든 질문의 근거가 남지 않나요?</summary><p>검색 단계에서 필요한 자료를 못 찾은 질문이 있기 때문입니다. 2,189개 중 1,320개는 처음 40개 안에 모든 지정 근거가 들어 있지 않았습니다. CAR는 이미 찾은 40개 중에서 고르므로, 처음부터 없던 자료를 복구할 수 없습니다.</p></details>')
 body+=section('top20-audit','Top-20과 같은 숫자가 나온 이유', '<p><b>근거 보존 성공 수는 실제로 같지만, 선택 결과와 평균 토큰까지 같은 것은 아닙니다.</b> 평균 토큰을 정수로 반올림하면 두 방식 모두 5,746으로 보입니다.</p>'+table(['항목','항상 20개 전달','CAR 기본 구현'],[['평균 입력 토큰',f"{audit['top20_tokens_mean']:,.6f}",f"{audit['car_tokens_mean']:,.6f}"],['모든 근거를 남긴 질문',str(audit['top20_all_count'])+'개',str(audit['car_all_count'])+'개'],['모든 근거 보존 비율',f"{audit['top20_all_count']/audit['n']*100:.6f}%",f"{audit['car_all_count']/audit['n']*100:.6f}%"],['질문별 근거 보존 비율의 평균',f"{audit['top20_mean_fact_recall']*100:.6f}%",f"{audit['car_mean_fact_recall']*100:.6f}%"]])+'<p>CAR는 2,150질문에서 20개, 20질문에서 19개, 19질문에서 21개를 남겼습니다. Top-20과 선택 개수가 다른 질문은 39개입니다.</p><p>이 중 37개는 모든 근거를 남겼는지에 변화가 없었습니다. 나머지 두 질문에서는 <b>CAR만 성공한 1개와 Top-20만 성공한 1개가 상쇄</b>돼 총 성공 수가 523개로 같아졌습니다. 두 방식이 성공한 질문 집합까지 같은 것은 아닙니다.</p>'+table(['실제 질문','Top-20','CAR 기본 구현','차이'],[['#1026','20개 · 근거 1/2개','21개 · 근거 2/2개','21위 근거를 추가로 남겨 CAR만 성공'],['#2550','20개 · 근거 3/3개','19개 · 근거 2/3개','20위 근거를 제외해 Top-20만 성공']])+'<p>전체 입력 토큰은 CAR가 242개 적었습니다. 질문당 평균 차이는 약 0.111토큰이어서 정수로 반올림하면 둘 다 5,746으로 보입니다. 일부 근거까지 세는 평균 근거 보존 비율은 표에서 보듯 조금 다릅니다.</p><p class="small">전체 2,189질문의 근거 판정을 원자료에서 다시 계산했습니다. 선택 개수가 다른 39질문은 CAR 선택 연산을 재실행하고 두 방식의 입력 78개도 다시 조립해 토큰 수를 확인했습니다. <a href="자료/top20_audit.json">질문별 대조 기록</a> · <a href="../../../experiments/car_study/audit_top20.py">대조 코드</a></p>')
 body+=section('compare','4. 그러면 논문과 같은 결과가 나온 것인가?',table(['확인하려는 내용','우리 결과의 해석'],[['AI에게 주는 입력량을 줄였나?','<b>예. 이 방향은 같았습니다.</b>'],['질문마다 문서 수를 유동적으로 정했나?','<b>기본 구현에서는 거의 그렇지 않았습니다.</b> 98.2%의 질문에서 20개를 선택했습니다.'],['비슷한 양을 주는 고정 개수 방식보다 더 잘 골랐나?','<b>그 장점은 확인하지 못했습니다.</b> 항상 20개를 주는 방식과 모든 근거 보존의 총 성공 수가 같았습니다.'],['입력을 줄여도 답변 품질이 유지됐나?','<b>아직 모릅니다.</b> 답변 생성 시험을 하지 않았습니다.']])+'<p class="note"><b>실험 조건의 차이:</b> 검색 모델·문서 분할 방식·평가 기준이 원 논문과 다릅니다. 이번 조건에서는 논문이 보고한 장점을 모두 확인하지 못했습니다.</p>')
 body+=section('change','5. 왜 늘 20개쯤 남겼을까? 숫자 범위를 맞춰 봤다.', '<p>CAR는 문서마다 두 숫자를 함께 봅니다. <b>검색 순위</b>와 <b>질문과의 거리</b>입니다. 순위는 얼마나 관련 있어 보이는지 정렬한 순서이며 속도가 아닙니다.</p>'+table(['CAR가 보는 숫자','처음 구현','바꾼 뒤'],[['질문과의 거리','0~1','0~1로 유지'],['검색 순위','1~40','0~1로 바꿈']])+'<p>우리는 이렇게 예상했습니다. <b>“순위 숫자만 훨씬 커서 묶는 모양이 비슷해지는 것 아닐까? 두 숫자의 범위를 맞추면 질문마다 다르게 고를 수 있지 않을까?”</b></p><p>그래서 순위 숫자의 범위만 맞췄습니다. 이것을 <b>순위 정규화</b>라고 합니다. 검색 결과와 나머지 계산은 그대로 두었습니다.</p><details><summary>이 수정은 논문이 틀렸다는 뜻인가요?</summary><p>아닙니다. 논문의 알고리즘에는 원래 순위가 적혀 있고 다른 절에는 값을 조정한다는 표현이 있어, 어느 범위로 조정했는지 명확하지 않습니다. 우리는 두 해석의 차이를 확인했습니다. 논문의 오류를 고쳤다고 주장하는 실험은 아닙니다.</p></details>')
 body+=section('normalization-visual','정규화 전후: 무엇이 얼마나 달라졌나?',normalization(table))
 body+=section('changed','6. 바꿔 보니, 우리가 예상한 대로 됐나?', '<div class="grid"><div class="card"><h3>예상 ① 선택 개수가 달라질 것이다</h3><div class="big">예상한 변화가 나옴</div><p>20개 선택 비율이<br><b>98.2% → 7.2%</b>로 줄었습니다.<br>실제로 1~33개 사이에서 선택했습니다.</p></div><div class="card"><h3>예상 ② 필요한 근거를 지키며 더 잘 줄일 것이다</h3><div class="big warn">이 목표는 이루지 못함</div><p>입력은 약 20% 줄었지만,<br>근거를 모두 남긴 질문도<br><b>523개 → 422개</b>로 줄었습니다.</p></div></div>'+comparison(table,s,fixed)+section('car-distribution','수정 전후 선택 개수의 전체 분포',distribution(s,table))+'<p>항상 16개를 주는 방법과 입력량이 비슷한데도, 바꾼 CAR가 근거를 더 잘 남기지는 못했습니다.</p><div class="box"><b>여기서 “우리 예상이 맞았나?”와 “논문 결과와 같았나?”는 다른 질문입니다.</b><p>숫자 범위를 맞추면 선택량이 바뀐다는 <b>우리 예상</b>은 맞았습니다. 이것만으로 <b>논문의 성능을 재현했다</b>거나 <b>더 좋은 선택기를 만들었다</b>고 말할 수는 없습니다.</p></div>')
 body+=section('tradeoff','입력·근거·시간을 함께 보면 합당한 절충인가?',tradeoff_render(ROOT,OUT,'CAR',table))
 def chips(cut):return '<div class="chips">'+''.join(f'<span class="chip{(" gold" if i in (13,17) else "")}{(" removed" if i>cut else "")}{(" lost" if i==17 and i>cut else "")}">{i}</span>' for i in range(1,21))+'</div>'
 body+=section('why','7. 왜 더 잘 고르지는 못했을까?', '<p>실제 질문 #2에는 <b>검색 13위와 17위</b>에 필요한 근거가 있었습니다. 아래 숫자는 문서의 검색 순위이며, 테두리가 있는 칸이 필요한 근거입니다.</p><h3>CAR 기본 구현: 20개를 남겨 두 근거 모두 보존</h3>'+chips(20)+'<div class="arrow">↓ 숫자 범위를 맞춘 뒤</div><h3>바꾼 CAR: 16개만 남겨 17위 근거를 놓침</h3>'+chips(16)+'<p><b>묶음을 잘 나누는 것과, 정답에 필요한 자료를 잘 고르는 것은 같지 않았습니다.</b> 수정으로 자르는 위치는 달라졌지만, 뒤쪽의 연결 근거를 알아보는 능력이 새로 생긴 것은 아닙니다.</p><p>전체에서도 CAR 기본 구현만 근거를 모두 남긴 질문은 110개, 바꾼 CAR만 성공한 질문은 9개였습니다.</p>')
 body+=section('meaning','8. 우리 프로젝트에는 무엇을 가져오면 좋을까?', '<p><b>가져올 생각:</b> 모든 질문에 같은 양의 자료를 주지 않고, 질문에 맞춰 전달량을 조절하는 구조입니다.</p><p><b>이번에 확인한 주의점:</b> 숫자 범위에 따라 선택 결과가 크게 달라집니다. 하지만 범위만 맞춘다고 중요한 근거를 더 잘 남기는 것은 아닙니다.</p><p><b>현재 결정:</b> 바꾼 CAR를 “개선에 성공한 방식”으로 채택하지 않습니다. 원래 CAR와 수정한 CAR를 모두 비교 대상으로 보관하고, 다음 논문에서도 “입력은 줄이면서 필요한 근거는 남기는가?”를 확인합니다.</p>')
 body+=section('details','상세 수치·실행 조건', '<details><summary>실험 환경과 판정 기준</summary><p>같은 2,189질문·Top-40, MiniLM 검색, 256토큰 문서 조각, 32토큰 중복 구간을 사용했습니다. KMeans 군집 수 2~20을 비교하고 나머지 계산은 고정했습니다.</p><p>수정 전 목표는 입력 토큰 5% 이상 절감과 근거 보존율 하락 2%p 이내였습니다. 실제로는 약 20% 절감했지만 보존율이 4.61%p 하락했습니다. 질문을 다시 뽑아 계산한 95% 구간은 −5.57~−3.65%p였습니다.</p><p>이미 분석한 데이터를 사용한 추가 실험입니다. 아직 보지 않은 새 데이터에서 같은 결과가 나올지는 확인하지 않았습니다. 토큰은 공통 입력 형식으로 계산한 값이며 실제 API 청구량이 아닙니다.</p></details><details><summary>용어 정의</summary>'+table(['기존 용어','이 보고서에서의 뜻'],[['군집','점들이 모인 묶음'],['절단점·cutoff','몇 번째 문서까지 남길지 정한 위치'],['정규화','숫자의 범위를 맞추는 작업'],['gold fact','데이터셋에 지정된 정답 근거'],['근거 보존율','지정된 근거가 얼마나 남았는지'],['기준선','수정한 방법과 비교할 기존 방식']])+'</details><details><summary>그래프와 원자료</summary><p>고정 개수별 입력량과 근거 보존율의 관계입니다.</p><img src="자료/cutoff_and_efficiency.png" alt="수정 전후 선택 개수 분포와 고정 개수 방식 대비 결과"><p><a href="자료/summary.json">결과 숫자</a> · <a href="자료/per_query.csv">질문별 결과</a> · <a href="자료/protocol.json">실행 전 정한 기준</a> · <a href="자료/examples.json">사례 원문</a> · <a href="자료/validation.json">검증 기록</a></p></details>')
 save('CAR',intro+body)

def taak():
 src=ROOT/'experiments/taak/results/full';s=json.loads((src/'summary.json').read_text())['methods'];top10=json.loads((src/'top10_diagnostic.json').read_text());target=snapshot('TAA-k',src);shutil.copy2(src/'TAAk_CAR_비교분석.html',target/'기존_상세보고서.html')
 if taak_cycle_ready():
  from taak_cycle_report import render
  render(ROOT,OUT,table,section,save)
  return
 intro='<div class="eyebrow">TAA-k · '+DATE+' 정리 · 원래 방식 비교 완료 / 수정 실험 대기</div><h1>TAA-k는 무엇을 보고<br>문서를 그만 남길까?</h1><p class="lead">검색 점수가 내려가는 모양을 보고,<br><b>“여기부터는 덜 필요한 자료일 가능성이 크다”</b>는 위치를 찾는 기술입니다.</p>'
 body=section('what','1. 어떤 기술인가?', '<p>관련 있어 보이는 순서대로 문서를 줄 세운 뒤, 점수 곡선이 꺾이는 주변을 먼저 찾습니다. 그 주변의 여러 자르는 위치를 통계적으로 비교해 하나를 고릅니다. 후보 전체를 매번 자세히 검사하는 비용을 줄이려는 방식입니다. <a href="https://arxiv.org/html/2606.11907v1">TAA-k 논문</a></p>')
 body+=section('paper','2. 논문에서는 어떤 결과가 나왔나?', '<p>한 자료로 답할 수 있는 WebQuestions와 여러 자료가 필요한 2WikiMultiHopQA·MuSiQue를 사용했습니다. 검색 문서를 얼마나 정확하게 남겼는지와 필요한 자료를 얼마나 포함했는지 함께 평가했습니다.</p>'+table(['논문 데이터','TAA-k의 검색 F1','정답을 미리 아는 비교 방법의 F1'],[['WebQuestions','65.86','68.75'],['2WikiMultiHopQA','65.81','67.79'],['MuSiQue','66.34','68.38']])+'<p>논문에서는 필요한 자료를 고르는 성능이 이상적인 비교 방법에 가까웠다고 보고했습니다. <b>이 표의 F1은 검색 문서 선택 점수이며 답변 정답률이 아닙니다.</b> <a href="https://arxiv.org/html/2606.11907v1#S4">원문 Table 1</a></p>')
 body+=section('ours','3. 우리 실험에서도 같았나?', '<p>우리는 기존 CAR와 같은 MultiHop-RAG 2,189질문·Top-40에 공식 선택 코드를 적용했습니다.</p>'+table(['우리 방법','평균 입력 토큰','근거를 모두 남긴 질문'],[['CAR',f"{s['car_raw']['prompt_tokens']:,.0f}",'523개 · 23.89%'],['TAA-k',f"{s['taak_official']['prompt_tokens']:,.0f}",'257개 · 11.74%'],['항상 10개 전달',f"{top10['top10_tokens']:,.0f}",'281개 · 12.84%']])+'<p><b>현재 우리 조건에서는 더 잘 고른다는 장점을 확인하지 못했습니다.</b> 입력량은 줄었지만 근거도 더 많이 빠졌고, 비슷한 양을 주는 Top-10보다도 근거를 모두 남긴 질문이 적었습니다.</p><p>원 논문과 검색 모델·데이터·문서가 관련 있는지 판단하는 기준이 다릅니다. 논문 검색 F1과 우리의 근거 보존율 숫자를 직접 비교해 논문이 틀렸다고 판단할 수는 없습니다.</p>')
 body+=section('next','4. 다음에 바꿔 볼 부분은?', '<p>앞쪽에서 자르는 경우가 많았습니다. 다음 연구에서는 먼저 자르는 위치의 탐색 범위가 너무 좁았는지 확인할 예정입니다. <b>아직 이 수정 실험은 진행하지 않았습니다.</b></p><p>이후 “바꿨더니 더 많이 남겼다”에서 끝내지 않고, 같은 입력량에서도 더 잘 고르는지 확인하겠습니다.</p><details><summary>기존 전체 표와 원자료</summary><p><a href="자료/기존_상세보고서.html">기존 상세 보고서</a> · <a href="자료/summary.json">결과 숫자</a> · <a href="자료/per_query.csv">질문별 결과</a></p></details>')
 save('TAA-k',intro+body)

def recomp():
 validation=ROOT/'experiments/recomp_study/results/validation.json'
 if validation.exists() and json.loads(validation.read_text()).get('status')=='passed':
  from recomp_cycle_report import render
  render(ROOT,OUT,table,section,save)
  return
 src=ROOT/'experiments/recomp/results';s=json.loads((src/'summary.json').read_text())['methods'];target=snapshot('RECOMP',src);shutil.copy2(src/'RECOMP_CAR_TAAk_비교분석.html',target/'기존_상세보고서.html')
 intro='<div class="eyebrow">RECOMP · '+DATE+' 정리 · 문장 추출 방식 비교 완료 / 수정 실험 대기</div><h1>RECOMP는 문서 전체 대신<br>필요한 문장을 골라 줍니다.</h1><p class="lead">문서 열 페이지를 통째로 주는 대신,<br><b>답에 도움이 될 문장만 표시해 전달하는 방식</b>입니다.</p>'
 body=section('what','1. 어떤 기술인가?', '<p>RECOMP에는 원문에서 문장을 고르는 방식과 새 요약문을 만드는 방식이 있습니다. 우리는 <b>원문 문장을 고르는 방식</b>을 구현했습니다. 공개된 학습 모델로 질문과 문장을 비교해, 도움이 될 것으로 점수가 높은 문장을 남깁니다. <a href="https://arxiv.org/abs/2310.04408">RECOMP 논문</a></p>')
 body+=section('paper','2. 논문에서는 어떤 결과가 나왔나?', '<p>질의응답 자료인 NQ·TriviaQA·HotpotQA 등으로 확인했습니다. HotpotQA에서는 검색한 문서 5개에서 문장 2개를 골라 Flan-UL2가 답하게 했습니다.</p>'+table(['논문 HotpotQA 설정','근거 텍스트 토큰','정답 완전 일치율'],[['문서 5개를 그대로 사용','684','32.80%'],['RECOMP로 문장 2개 선택','75','30.40%']])+'<p>입력량을 크게 줄이면서 정답 완전 일치율은 2.4%p 낮아졌습니다. 즉, 무조건 더 정확해졌다는 결과가 아니라 <b>입력량과 답변 품질의 교환 관계</b>를 보여 줍니다. <a href="https://arxiv.org/pdf/2310.04408v1">논문 v1 Table 2</a></p>')
 body+=section('ours','3. 우리 실험에서도 같았나?', '<p>공식 HotpotQA용 모델을 MultiHop-RAG의 Top-40 문서 조각에 적용했습니다. 이번에는 답변을 만들지 않고, 선택한 문장 안에 지정된 근거가 남아 있는지 확인했습니다.</p>'+table(['우리 RECOMP 설정','평균 입력 토큰','근거를 모두 남긴 질문'],[['2문장',f"{s['recomp_s2']['prompt_tokens']:,.0f}",'5개 · 0.23%'],['입력 한도 2,905토큰',f"{s['recomp_budget2905']['prompt_tokens']:,.0f}",'246개 · 11.24%'],['입력 한도 5,746토큰',f"{s['recomp_budget5746']['prompt_tokens']:,.0f}",'462개 · 21.11%']])+'<p><b>입력량 감소는 확인했습니다. 답변 품질을 얼마나 유지하는지는 아직 모릅니다.</b> 위 표는 정답률이 아닙니다. 지정된 근거가 없어도 다른 문장으로 정답을 맞힐 수 있기 때문입니다.</p><p>같은 정도의 입력량에서 CAR는 523질문, RECOMP는 462질문의 모든 근거를 남겼습니다. 현재의 근거 보존 기준에서는 CAR보다 좋다는 결과를 얻지 못했습니다.</p><p class="small">논문은 근거 텍스트의 토큰을, 우리는 지시문·질문·제목까지 포함한 입력 토큰을 셌습니다. 두 표의 토큰 수를 직접 성능 차이로 해석하지 않습니다.</p>')
 body+=section('why','4. 무엇을 더 확인해야 하나?', '<p>우리 질문 중 1,068개는 필요한 근거 출처가 세 곳 이상입니다. 문장 두 개만으로는 최대 두 출처만 담을 수 있어, 처음부터 모든 지정 근거를 남기기 어려운 질문이 많습니다.</p><p>중복된 문장을 골라 자리를 낭비하는 경우도 있었습니다. 다음 연구에서는 같은 출처의 중복 문장을 줄이면 같은 입력량에서 더 많은 근거를 남기는지 확인할 수 있습니다. <b>이 수정 실험은 아직 진행하지 않았습니다.</b></p><details><summary>기존 전체 표와 원자료</summary><p><a href="자료/기존_상세보고서.html">기존 상세 보고서</a> · <a href="자료/summary.json">결과 숫자</a> · <a href="자료/per_query.csv">질문별 결과</a></p></details>')
 save('RECOMP',intro+body)

PENDING={'DPS':('문서들을 함께 보고 어떤 문서를 남길지 고르는 기술','https://arxiv.org/abs/2508.09497'),'LongLLMLingua':('AI에게 줄 긴 입력에서 덜 필요한 부분을 줄이는 기술','https://aclanthology.org/2024.acl-long.91/'),'Adaptive-RAG':('질문에 따라 무검색·한 번 검색·반복 검색 중 처리 방법을 고르는 기술','https://aclanthology.org/2024.naacl-long.389/')}
def pending():
 for name,(desc,url) in PENDING.items():
  if name=='Adaptive-RAG' and adaptive_ready():
   from adaptive_rag_report import render
   render(ROOT,OUT,table,section,save)
   continue
  save(name,f'<div class="eyebrow">{name} · {DATE} 실험 계획</div><h1>{E(name)}</h1><p class="lead">{E(desc)}</p><div class="box"><b>현재 상태: 이 순서의 구현·수정 검증은 아직 시작하지 않았습니다.</b></div><p>공통 평가: 고정 Top-40·20·10·5와 평균 선택량에 가까운 고정 기준, 실제 입력 토큰·근거 보존·평균/p95 처리 시간을 함께 비교합니다. 문장 압축·토큰 압축·처리 경로 선택은 단위를 구분하고, 경로 선택의 검색 및 LLM 호출 비용도 따로 기록합니다.</p><p><a href="{url}">논문 원문</a></p>')

def adaptive_ready():
 p=ROOT/'experiments/adaptive_rag/results/validation.json'
 return p.exists() and json.loads(p.read_text()).get('status')=='passed'

def taak_cycle_ready():
 p=ROOT/'experiments/taak_study/results/validation.json'
 return p.exists() and json.loads(p.read_text()).get('status')=='passed'

def index():
 items=[('CAR','수정 실험까지 완료','입력은 줄었지만, 이번 수정으로 더 잘 고르지는 못했습니다.'),('TAA-k','원래 방식 비교 완료','비슷한 입력량의 Top-10보다 근거 보존이 좋아지지는 않았습니다.'),('RECOMP','문장 추출 방식 비교 완료','입력량은 줄었습니다. 논문의 답변 품질 유지 효과는 아직 비교하지 않았습니다.')]+[(n,'차례 대기',d[0]) for n,d in PENDING.items()]
 if taak_cycle_ready():items[1]=('TAA-k','수정 실험까지 완료','검사 범위를 넓힌 효과와 늘어난 입력량·계산 시간을 함께 확인했습니다.')
 recomp_complete=(ROOT/'experiments/recomp_study/results/validation.json').exists()
 if recomp_complete:items[2]=('RECOMP','수정 실험까지 완료','동일 출처의 문장 중복을 줄인 효과를 확인하고 고정 개수·입력 토큰·처리 시간과 비교했습니다.')
 if adaptive_ready():items=[(n,'경로 분류·수정 검증 완료','T5-small 재학습과 공개 답변 기록으로 경로 선택의 품질·검색 단계를 비교했습니다.') if n=='Adaptive-RAG' else (n,status,desc) for n,status,desc in items]
 start='CAR 다음으로 TAA-k를 읽으면 됩니다.' if taak_cycle_ready() else 'CAR를 먼저 읽으면 됩니다.'
 if recomp_complete:start='CAR → TAA-k → RECOMP 순서로 읽으면 됩니다.'
 cards=''.join(f'<div class="card"><span class="status">{status}</span><p><a class="title" href="{name}/index.html">{name} →</a></p><p>{desc}</p></div>' for name,status,desc in items)
 body=f'<div class="eyebrow">졸업 프로젝트 · {DATE}</div><h1>RAG 선택·압축 기술 비교</h1><p class="lead">기술별 원리·실험 결과·비용 대비 근거 보존 분석</p><div class="box"><a href="종합비교/index.html"><b>종합 비교 현황 →</b></a><p>네 기술의 검증 범위 · 같은 입력량의 대표 설정 · 근거·토큰·시간 비교</p></div><div class="grid">{cards}</div>'+section('reading','연구 절차','<p>① 어떤 기술인가 → ② 논문에서 어떻게 시험했고 어떤 결과가 나왔나 → ③ 우리 결과도 같았나 → ④ 무엇을 바꿔 봤나 → ⑤ 예상한 변화가 나왔나 → ⑥ 프로젝트에 어떻게 쓸까</p><div class="box"><a href="공통기준/index.html"><b>공통 기준 →</b></a><p>데이터 선정 · Top-40 조건 · 품질과 비용 · 단계별 평가 · 현재 검증 범위</p></div><p>공통 비교 기준: 고정 Top-40·20·10·5와 평균 선택량에 가까운 고정 방식. 입력 토큰·근거 보존·선택 시간을 함께 보고, 같은 비용에서 이점이 있는지 판단합니다.</p><p>모든 방법의 선택·압축·처리 경로 검증을 정리한 뒤 LLM 답변 평가로 넘어갑니다. 지금까지의 근거 보존율은 답변 정답률이 아닙니다.</p>')
 OUT.mkdir(parents=True,exist_ok=True);(OUT/'index.html').write_text(__import__('oct23_report_updates').decorate(page(DATE+' 졸업 프로젝트 자료',body,False),OUT/'index.html'))

def compatibility():
 # Old conversation links lead to the same rewritten CAR content.
 old=ROOT/'experiments/car_study/results/CAR_분석_수정실험_가설검증.html';target=OUT/'CAR/index.html';rel=os.path.relpath(target,old.parent)
 old.write_text('<!doctype html><html lang="ko"><meta charset="utf-8"><meta http-equiv="refresh" content="0;url='+E(rel)+'"><title>CAR 보고서 위치 안내</title><p>CAR 실험 보고서</p><p><a href="'+E(rel)+'">CAR 실험 보고서 열기</a></p></html>')

def build():
 car();taak();recomp();pending();index();compatibility()
 from common_criteria_report import render as common_render
 common_render(ROOT,OUT,table,section,save)
 from overall_report import render as overall_render
 overall_render(ROOT,OUT,table,section,save)
 manifest={'date':DATE,'kind':'readable reports with validated experiment results','comparison':'종합비교/index.html','entry':'index.html','papers':['CAR','TAA-k','RECOMP',*PENDING],'source_results':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'experiments/car_study/results/summary.json',ROOT/'experiments/taak/results/full/summary.json',ROOT/'experiments/recomp/results/summary.json']}}
 manifest['completed_modification_cycles']=['CAR']+(['TAA-k'] if taak_cycle_ready() else [])
 if (ROOT/'experiments/recomp_study/results/validation.json').exists():manifest['completed_modification_cycles'].append('RECOMP')
 if adaptive_ready():
  manifest['completed_modification_cycles'].append('Adaptive-RAG')
  manifest['Adaptive-RAG_scope']='T5-small route classifier and cached-answer replay; not full original reproduction or new MultiHop-RAG answers'
  p=ROOT/'experiments/adaptive_rag/results/summary.json';manifest['source_results'][str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
 if taak_cycle_ready():
  p=ROOT/'experiments/taak_study/results/summary.json';manifest['source_results'][str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
 for relative in ['experiments/tradeoff/results/summary.json','experiments/recomp_study/results/summary.json','experiments/recomp_count_study/results/summary.json']:
  p=ROOT/relative
  if p.exists():manifest['source_results'][relative]=hashlib.sha256(p.read_bytes()).hexdigest()
 (OUT/'자료목록.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));print(OUT/'index.html')
if __name__=='__main__':build()
