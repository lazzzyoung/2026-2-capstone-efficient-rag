"""Final research report, using frozen measurements rather than new inference."""
from pathlib import Path
import json, hashlib, sys
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.section import WD_SECTION_START
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

R=Path(__file__).resolve().parents[2]
W=Path(__file__).parent
O=R/'output/2026-12-14/최종보고서'
O.mkdir(parents=True,exist_ok=True)
(W/'figures').mkdir(exist_ok=True)
D=json.loads((R/'experiments/final_story_20261213/build/data.json').read_text())
I=json.loads((R/'experiments/final_story_20261213/build/intermediate_data.json').read_text())
T=json.loads((R/'experiments/final_story_20261213/build/token_components.json').read_text())
for v in D['provenance'].values():
    assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256'],v['path']
A=D['a']['methods']; B=D['b']['methods']; C=D['c']['methods']
figA=W/'figures/a200.png'
figC=W/'figures/transfer.png'
figType=W/'figures/answer_type.png'
figFactor=W/'figures/factor.png'

doc=Document();sec=doc.sections[0]
sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.top_margin=Cm(2);sec.bottom_margin=Cm(1.8);sec.left_margin=Cm(1.8);sec.right_margin=Cm(1.8)
sec.header_distance=Cm(.7);sec.footer_distance=Cm(.7)
styles=doc.styles
for n in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3','Caption']:
    s=styles[n];s.font.name='Pretendard';s.font.color.rgb=RGBColor(0,0,0)
    s.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Pretendard')
styles['Normal'].font.size=Pt(10)
styles['Normal'].paragraph_format.line_spacing=1.22
styles['Normal'].paragraph_format.space_after=Pt(5)
for n,size in [('Title',19),('Subtitle',11),('Heading 1',12),('Heading 2',10.5),('Heading 3',10),('Caption',8.5)]:
    styles[n].font.size=Pt(size)
    styles[n].paragraph_format.space_before=Pt(8)
    styles[n].paragraph_format.space_after=Pt(5)
styles['Title'].paragraph_format.space_before=Pt(0)
for n in ['Heading 1','Heading 2','Heading 3']:styles[n].font.bold=True
styles['Caption'].font.italic=False
footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)
manuscript=[]
appendix_mode=False
style=styles.add_style('Appendix Body',1);style.base_style=styles['Normal'];style.font.size=Pt(9)
style.paragraph_format.line_spacing=1.15;style.paragraph_format.space_after=Pt(4)
def para(t,style=None):
    p=doc.add_paragraph(t,style or ('Appendix Body' if appendix_mode else None));manuscript.append(t);return p
def h(t,level=1):
    manuscript.append('\n'+'#'*level+' '+t);return doc.add_heading(t,level)
def figure(p,caption):
    v=doc.add_paragraph();v.paragraph_format.keep_with_next=True;v.add_run().add_picture(str(p),width=Cm(8.3))
    c=para(caption,'Caption');c.paragraph_format.keep_with_next=False
def start_page(t):
    p=h(t);p.paragraph_format.page_break_before=True;return p
def cols(n,start=WD_SECTION_START.NEW_PAGE):
    s=doc.add_section(start);el=s._sectPr.find(qn('w:cols'));el.set(qn('w:num'),str(n));el.set(qn('w:space'),'340');return s
def table(headers,rows,widths=None,size=8.7):
    tb=doc.add_table(rows=1,cols=len(headers));tb.autofit=False
    width=17.4 if len(doc.sections)>1 and doc.sections[-1]._sectPr.find(qn('w:cols')).get(qn('w:num'))=='1' else 8.3
    widths=widths or [width/len(headers)]*len(headers)
    for c,w in zip(tb.columns,widths):c.width=Cm(w)
    for j,x in enumerate(headers):tb.rows[0].cells[j].text=str(x)
    for row in rows:
        cells=tb.add_row().cells
        for j,x in enumerate(row):cells[j].text=str(x)
    for ri,row in enumerate(tb.rows):
        pr=row._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
        if ri==0:pr.append(OxmlElement('w:tblHeader'))
        for j,c in enumerate(row.cells):
            c.width=Cm(widths[j]);cp=c._tc.get_or_add_tcPr()
            margins=OxmlElement('w:tcMar')
            for side in ['top','bottom','left','right']:
                e=OxmlElement('w:'+side);e.set(qn('w:w'),'65');e.set(qn('w:type'),'dxa');margins.append(e)
            cp.append(margins)
            sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E7E6E6' if ri==0 else ('F7F7F7' if ri%2==0 else 'FFFFFF'));cp.append(sh)
            for p in c.paragraphs:
                p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.08
                p.alignment=WD_ALIGN_PARAGRAPH.CENTER if j>0 else WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs:r.font.size=Pt(size);r.bold=ri==0;r.font.color.rgb=RGBColor(0,0,0)
    gap=doc.add_paragraph();gap.paragraph_format.space_after=Pt(3);gap.paragraph_format.space_before=Pt(0);gap.paragraph_format.line_spacing=1;gap.add_run('').font.size=Pt(1)
    gap.paragraph_format.line_spacing=Pt(1)
    manuscript.append('\n'+' | '.join(headers))
    manuscript.extend(' | '.join(map(str,r)) for r in rows)
    return tb
def note(t):
    p=para(t);p.paragraph_format.space_after=Pt(7)
    for r in p.runs:r.font.size=Pt(8.5)
def fmt(x,n=2):return f'{x:,.{n}f}'

p=para('RAG 입력 컨텍스트 최적화 기법의 비교와\n답변 생성 방식 개선','Title');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
p=para('Comparing Context Optimization Methods and Improving Answer Generation in RAG','Subtitle');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
p=para('2026학년도 2학기 졸업프로젝트 최종보고서\n강태영  |  경희대학교 컴퓨터공학부\n지도교수 이영구  |  tang0923@khu.ac.kr\n2026년 12월 14일');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
cols(2,WD_SECTION_START.CONTINUOUS)
h('요약')
para('본 프로젝트는 검색 증강 생성(RAG)에서 전달 자료의 양을 줄이면서 답변 품질을 유지하거나 개선할 수 있는지 검토하였다. CAR, TAA-k, DPS, RECOMP, LongLLMLingua, Adaptive-RAG를 조사하고, 실행 가능한 다섯 기법을 각자의 재현 범위에 맞게 평가하였다. MultiHop-RAG의 고정 검색 후보를 이용한 선택 및 압축 수정 실험에서는 비슷한 입력량의 고정 방식보다 일관된 우위를 확인하지 못하였다. 이후 동일 자료에 대한 질문 조건 확인 지시와 구조화된 답변 출력으로 평가 대상을 확장하였다.')
para('새 평가 질문 200개에서 기존 Top-10의 EM은 37.5%였으며, 조건을 확인하는 짧은 JSON 답변은 62.5%, 근거 번호를 함께 출력하는 방식은 71.5%였다. 별도 100질문의 적용 실험에서도 RECOMP는 35%에서 61%, LongLLMLingua는 42%에서 65%로 개선되었다. 다만 근거 출력이 항상 유리하지 않았고, 개선은 Yes/No 정답 질문에 집중되었다. 최종적으로 새로운 압축 알고리즘의 우위보다, 입력 선택과 답변 생성 조건을 함께 통제해야 품질과 비용을 올바르게 비교할 수 있다는 실험 결과와 재현 절차를 제시한다.')
note('핵심어  검색 증강 생성, 문맥 선택, 프롬프트 압축, 조건 확인, 답변 평가')
h('1 서론')
para('RAG는 외부 자료를 검색하여 생성 모델의 입력에 포함하는 방식이다. 대표적인 구성에서는 질문과 문서의 임베딩 유사도로 순위를 정하고 상위 k개 조각을 전달한다. 그러나 같은 수의 자료를 모든 질문에 제공하면 쉬운 질문에는 불필요한 입력이 늘고, 여러 기사의 정보를 연결해야 하는 질문에는 필요한 근거가 부족할 수 있다.')
para('초기 목표는 질문별 정보 요구량에 따라 전달 범위를 조절하는 것이었다. 기초보고서에서는 입력 컨텍스트 최적화 기법을 비교하고 적합한 방법을 조합하여 품질과 자원 효율을 개선하는 모듈을 제안하였다. 평균 입력 10% 절감과 EM/F1 손실 각 1점 이내는 당시의 검토 기준이었으며, 이를 모든 후속 실험의 확정 성공 기준으로 적용하지는 않았다.')
para('실험을 진행하면서 두 문제를 구분할 필요가 생겼다. 첫째는 필요한 정보를 입력에 남기는 문제이고, 둘째는 이미 포함된 정보를 모델이 올바른 대상과 관계로 해석하는 문제이다. 본 보고서는 선택과 압축의 수정 실험에서 얻은 결과, 답변 생성 단계로 평가를 확장한 근거, 후속 검증에서 확인된 개선과 한계를 순서대로 설명한다.')
h('2 관련 연구와 실행 범위')
h('2.1 문서 수와 검색 경로 선택',2)
para('CAR[1]는 검색 순위와 질문 거리를 이용해 후보를 군집화하고 경계에서 전달 범위를 결정한다. 본 프로젝트에서는 논문을 바탕으로 독립 구현하였다. TAA-k[2]는 검색 점수 곡선의 꺾임 주변을 검사하고 뒤쪽 점수 분포를 비교해 절단점을 정한다. 공식 선택 코드를 적용한 뒤 검사 범위 확대를 시험하였다.')
para('DPS[3]는 학습된 모델로 검색 후보 문서를 선택하는 접근이다. 필요한 학습 완료 선택 모델과 논문에 대응하는 실행 절차를 확보하지 못하여 문헌 조사에 한정하였다. 단순 규칙으로 대체한 결과를 DPS 재현으로 보고하지 않았다. Adaptive-RAG[6]는 무검색, 단일 검색, 반복 검색 경로를 선택한다. 이번 평가는 저자가 공개한 3,000질문의 저장 답변과 경로 결과를 재평가한 것으로, 공통 MultiHop-RAG 환경의 신규 답변 생성과 구분한다.')
h('2.2 문장 선택과 토큰 압축',2)
para('RECOMP[4]는 추출 또는 요약을 통해 검색 문맥을 압축한다. 본 프로젝트에서는 공개된 HotpotQA 추출형 인코더를 사용하여 문장 점수를 구하고, 로컬 코드에서 문장 선택과 동일 기사 중복 제거를 수행하였다. 인코더를 재학습하지 않았으며 생성형 압축기를 평가한 것은 아니다.')
para('LongLLMLingua[5]는 문서 선택과 내부 토큰 삭제를 함께 수행한다. 공식 알고리즘을 사용했지만 실행 자원을 고려하여 압축 모델을 CPU의 GPT-2로 대체하였다. 따라서 원 논문의 대형 압축 모델을 그대로 재현한 결과가 아니다. 여섯 논문을 동일 환경에서 모두 완전 재현했다고 주장할 수 없으며, 독립 구현, 공식 모델 활용, 대체 모델 적용, 저장 답변 재평가를 각각 구분한다.')
h('3 실험 환경과 평가 설계')
h('3.1 데이터와 고정 검색 후보',2)
para('공통 자료는 MultiHop-RAG[7]이다. 뉴스 기사 609개를 256토큰 조각으로 나누고 32토큰이 겹치도록 구성하여 6,464개 검색 조각을 만들었다. 전체 2,556질문 중 null query 301개와 지정 근거 문장을 매핑할 수 없는 66개를 제외한 2,189질문을 근거 보존 분석에 사용하였다. MiniLM 계열 검색기의 질문별 Top-40과 순위를 고정하였으며, 선택 및 압축 방법은 같은 후보를 받았다.')
para('Top-40에 모든 지정 근거가 포함된 질문은 869개(39.70%)였다. 따라서 선택과 압축만으로 처음 검색에 없는 근거를 복구할 수 없다. 이 수치는 답변 정답률의 상한이 아니다. 데이터셋이 지정한 근거 전체 없이도 대체 문장이나 모델의 사전 지식으로 정답 문자열을 낼 수 있기 때문이다.')
para('초기 답변 평가는 LongLLMLingua 실험에서 사용한 24질문을 재사용하였다. 비교, 추론, 시간 질문에서 각 8개를 추출해 고정했으며 모든 방법에 동일 목록을 제공하였다. 이후 76개를 추가한 누적 100개와 신규 100개를 구분해 누적 200개까지 살펴보았다. 개발용 질문은 설정 조정에 사용하고 평가 질문과 분리하였다.')
para('최종 생성 실험은 평가 A 200개, 평가 B 100개, 평가 C 100개로 구분한다. A는 기존 탐색 질문을 제외한 생성 방식 비교이며, B는 A와 분리한 요인 실험, C는 이전 질문을 제외한 입력 방식 간 적용 실험이다. A, B, C는 서로 겹치지 않지만, C의 후속 출력 상한 및 무문서 검사는 같은 C 질문을 재사용하였다. 이를 새로운 100개 평가로 더하지 않는다. 동일 코퍼스의 기사를 공유하므로 질문 ID 분리만으로 기사와 주제의 독립성을 보장하지 않는다.')
h('3.2 생성 모델과 측정 경계',2)
para('답변 생성에는 로컬 Ollama의 Llama 3.2 Instruct 3B 계열 모델(Q4_K_M)을 사용하였다. 저장된 모델 digest는 부록에 제시한다. temperature=0, seed=20261029, 문맥 상한 16,384토큰을 고정하였다. 기존 짧은 답변의 출력 상한은 64토큰이다. 구조화된 답변은 실험에 따라 64 또는 640토큰을 사용했으며, 출력 상한 효과는 별도 비교하였다. 설정마다 한 번 생성하고 정답에 맞춰 재시도하지 않았다.')
para('시간은 입력 준비와 생성 모델 로딩 및 답변 생성의 합으로 보고한다. 입력 준비에는 해당 방법의 온라인 선택 또는 압축과 프롬프트 구성이 포함된다. 최초 검색, 오프라인 문장 분할과 벡터화, 선택기 및 압축기의 초기 로딩은 구분하여 주 비교에서 제외하였다. 미측정 단계를 0으로 간주하지 않는다. 생성 전 모델을 내려 캐시 영향을 통제한 실행이므로, 모델이 상주하는 서비스의 지연 시간과도 다르다.')
para('응답 지연이나 절전 의심 기록으로 시간 비교에서 제외한 질문은 모든 방법에서 함께 제외하였다. A의 품질은 200개, 시간은 공통 194개이며 B는 각각 100개와 92개, C는 100개와 97개이다. 일부 후속 진단은 생성 시간만 측정하므로 전체 합산 시간과 직접 비교하지 않는다. 전처리는 CPU, 생성은 로컬 Ollama의 GPU 메모리 배치 조건에서 실행되었다. 장비와 실행 시점이 다른 실험 사이의 작은 시간 차이로 우열을 정하지 않는다.')
h('3.3 지표와 비교 원칙',2)
para('EM은 소문자, 구두점, 영문 관사, 공백을 정규화한 후 정답과 정확히 일치한 비율이다. F1은 답변 토큰의 겹침을 측정하며, JSON 응답은 answer 항목을 채점한다. 잘린 출력과 형식 오류는 실패로 처리한다. 전체 지정 근거 보존율은 필요한 근거를 모두 남긴 질문 비율, 평균 근거 보존은 질문별 지정 근거 회수 비율의 평균이다. 원문 일치 기반 압축 평가는 의미적 동등성을 판정하지 않는다.')
para('비용은 실제 입력과 출력 토큰, 선택 시간, 합산 시간의 평균과 p95를 사용한다. p95는 관측 질문의 약 95%가 그 시간 안에 처리된다는 뜻이며 평균이 가리는 느린 질문을 드러낸다. 고정 Top-5, 10, 20, 40에 더해 선택 개수의 내림과 올림, 실제 입력 토큰을 앞뒤에서 감싸는 고정 k를 비교하였다. 주요 차이는 질문 유형별 대응 bootstrap 4,000회와 McNemar 검정으로 분석하고 지정 비교에는 Holm 보정을 적용하였다. 이 불확실성은 모델 반복 실행이나 기사 간 의존성을 모두 반영하지 않는다.')
h('4 선택과 압축 수정 실험')
h('4.1 CAR와 TAA k',2)
para('CAR 기본 구현에서는 대부분의 질문에 20개 조각이 선택되었다. 검색 순위는 1~40이고 질문 거리는 0~1이므로 군집화에서 순위 축이 과도하게 작용할 수 있다고 가정하였다. 순위도 0~1로 정규화하자 평균 선택량은 약 16개로 변했지만, 모든 근거를 남긴 질문은 523개에서 422개로 줄었다. 비슷한 크기의 Top-16은 435개였다. 선택량 변화는 확인했으나 선택 품질 개선은 확인하지 못하였다.')
para('TAA-k에서는 점수 곡선의 꺾임이 앞쪽에 형성되어 1~9개를 남기는 경우만 검사하는 질문이 많았다. 17위에 필요한 자료가 있어도 이 범위로는 전달할 수 없다는 가설로 검사 구간을 1~35로 넓혔다. 전체 근거 보존 질문은 257개에서 528개로 늘었으나 입력량도 약 1.99배였다. Top-20의 523개와 차이가 작아, 범위 확대의 이득을 동일 비용에서의 선택 효율 개선으로 해석하지 않았다.')
h('4.2 RECOMP와 LongLLMLingua',2)
para('RECOMP에서는 기사 분할 구간이 겹치면서 같은 기사의 동일 문장이 서로 다른 조각에서 반복 선택되었다. 이를 제거한 뒤 다음 순위 문장을 채웠다. 예를 들어 선택 목록이 A, A, B라면 A, B, C로 구성하는 방식이다. 다른 기사에 있는 같은 문장이나 의미가 비슷한 문장까지 제거한 것은 아니다. 108문장 선택에서 전체 근거 보존은 468개에서 469개로 소폭 늘었지만 Top-20은 523개였다. 두 문장 고정 설정의 제약을 완화하는 효과와 중복 제거 자체의 효과를 별도로 분석하였다.')
para('LongLLMLingua는 문서를 선택한 뒤 날짜나 조건을 담은 토큰까지 삭제할 수 있었다. 입력의 50%를 남기는 목표를 유지하면서 문서 선택 예산을 줄이면 남긴 문서 안에서 삭제할 양이 감소할 것으로 보았다. 24질문의 모든 근거 원문 보존은 0개에서 2개로 늘었으나 비슷한 입력의 Top-18은 7개였다. 별도 32질문의 반복 압축 측정에서는 평균 66.89초에서 49.20초로 줄었다. 24질문 품질과 32질문 시간 측정은 같은 표본이 아니다.')
h('4.3 경로 수정과 표본 확대',2)
para('Adaptive-RAG에서는 최대 경로 점수가 0.60 미만이면 반복 검색으로 전환하였다. 저자의 3,000개 저장 답변에서 F1은 47.37에서 48.14로 증가하고 평균 검색 단계는 2.49에서 3.04로 늘었다. 같은 수의 질문을 무작위로 반복 검색에 보낸 대조군도 F1 48.13이었다. 추가 검색의 효과와 추가 검색 대상 선택의 효과를 구분해야 한다는 결과이다.')
para('초기 24개에서 누적 100개로 평가를 확대했을 때 여러 방법의 EM이 상승하였다. 그러나 신규 100개에서는 RECOMP가 42%로 유지된 반면 LongLLMLingua는 42%에서 39%, TAA-k는 40%에서 37%로 변했다. 최초 24개, 추가 76개, 신규 100개의 Top-40 전체 근거 포함률은 45.8%, 38.2%, 39.0%였다. 유형 비율도 비슷했다. 정답률 상승만으로 추가 질문이 쉬웠다고 설명할 수 없고, 표본 확대 자체가 알고리즘 개선을 의미하지도 않는다.')
h('4.4 문장 배치와 정보별 선택',2)
para('RECOMP가 선택한 문장을 기사별로 묶고 기사 내부 원문 순서로 재배치하였다. 문장 집합은 유지했으나 100질문의 정답이 42개에서 39개로 감소했다. 2개가 개선되고 5개가 악화되었다. 질문 773에서는 OpenAI 관련 핵심 문장이 2번째에서 31번째로 이동했고 답변은 OpenAI에서 Microsoft로 바뀌었다. 같은 기사에서 원래 앞에 있던 선택문 30개가 먼저 놓였기 때문이다. 문맥 연결과 핵심 문장 위치가 동시에 변하므로 위치만의 인과효과는 검증하지 못했다.')
para('이후 질문을 LLM으로 2~4개 정보 항목으로 나누고 전체 질문과 항목별 문장 관련성 순위를 각각 0~1로 변환하였다. 문장 선택 점수는 전체 질문 순위 점수 50%와 항목 점수 50%를 합하고, 반복 선택된 항목의 기여를 √(1+선택 횟수)로 나누어 줄였다. 동일 기사 동일 문장 제거는 두 방식 모두 적용했고, 입력 상한은 기존 RECOMP의 질문별 실제 토큰 수로 맞췄다. 선택 뒤에는 전체 질문 관련성 순서로 배열했다.')
para('개발 30질문의 정답은 기존 12개, 수정 13개였으나 규칙을 고정한 별도 100질문에서는 37개에서 36개로 줄었다. 개선 2개, 악화 3개였으며 평균 시간은 21.55초에서 26.97초로 늘었다. Top-20은 비슷한 5,770토큰으로 41개를 맞혔다. 관련성으로 정보 항목에 문장을 배정하는 것은 실제 조건이 충족됐음을 검사하는 것과 다르며, 이번 가중치와 감점 규칙의 이득은 확인하지 못하였다.')
h('4.5 기법 결합과 조건부 확대',2)
para('RECOMP가 높게 평가한 핵심 후보 문장을 기존 예산의 약 20% 범위에서 원문 그대로 보존하고 보조 자료를 LongLLMLingua로 압축하였다. 개발 30질문에서 결합은 14개를 맞혀 RECOMP 단독 12개보다 높았지만 LongLLMLingua 단독 및 Top-17도 14개였다. 평균 시간은 결합 43.70초, LongLLMLingua 47.11초, Top-17 16.00초였다. 결합과 LongLLMLingua는 1개씩 개선 및 악화가 교차했다. 개발 표본에서 고정 기준선보다 유리하다는 결과는 얻지 못하였다.')
para('다음으로 Top-10에서 답변 가능 여부를 판단하고 부족하면 20, 40으로 확대하였다. 새 검색을 수행한 것이 아니라 기존 Top-40의 전달 범위를 늘렸다. 출처 문장을 별도로 생성하고 입력 존재 여부를 검사하는 방식은 100개 중 94개가 Top-40까지 확대되었다. 정답은 41개로 고정 Top-40의 42개보다 적었으며 누적 입력은 약 82% 많았다. 판단 자체가 비싸고, 문장의 존재와 조건에 대한 지지가 같지 않다는 문제가 있었다.')
para('판단 호출을 없애고 첫 답변이 unknown일 때만 확대한 새 100질문에서는 Top-10 40개, 10→40과 10→20→40은 각각 42개를 맞혔다. 공통 96질문 평균 시간은 11.96초, 38.04초, 46.30초였다. 10→40은 고정 Top-40의 34개와 54.34초보다 나았으나, Top-10 대비 2개 정답을 얻는 비용이 컸다. 10→40의 p95 약 82초는 Top-40의 약 74초보다 길었다. 이에 문서 확대보다 현재 자료를 활용하는 답변 방식부터 검토하였다.')
h('5 질문 조건 확인과 구조화된 답변')
h('5.1 구현한 절차',2)
para('후속 방법은 검색기나 압축 모델을 재학습하지 않는다. 입력 본문과 문서 순서를 고정하고 질문이 요구하는 대상, 출처, 날짜, 관계, 부정을 확인하도록 지시한다. who/which 질문에는 관련 제품이 아니라 요구된 인물이나 조직을 답하고, Yes/No 질문에서는 반박 근거가 있으면 No를 답할 수 있도록 한다. 질문에 없는 요구 조건을 추가하지 않으며 충분한 자료가 없으면 unknown을 출력하도록 한다.')
para('구현 절차는 ① 고정 검색 결과를 직렬화하고, ② 선택된 설정에 따라 실제 전달 문장에 번호를 붙이며, ③ 조건 확인 지시와 질문을 결합하고, ④ JSON 스키마를 적용하여 한 번 생성한 후, ⑤ answer 값을 채점하는 순서이다. 짧은 방식은 {"answer":"..."}만 출력한다. 근거 방식은 answer, evidence, missing을 출력하며 evidence에는 2~4개 조건과 조건별 문장 번호를 담는다. 압축문 번호는 압축 후 전달 텍스트의 번호이다.')
para('이는 프롬프트로 수행하는 조건 확인 절차이며, 프로그램이 질문을 의미적으로 분해하거나 조건 충족을 보증하는 별도 알고리즘은 아니다. 또한 출력 스키마에서 answer가 먼저 나오므로 근거를 먼저 추론한 뒤 답했다는 주장은 하지 않는다. 관측 가능한 변화는 지시문, 문장 번호, 출력 제약과 실제 답변이다. 모델 내부의 판단 원인은 직접 관찰하지 못한다.')
h('5.2 평가 A에서의 개선',2)
para('소수 새 질문 30개에서 기존 Top-10은 13개, 답변과 근거 번호를 함께 출력한 방식은 23개를 맞혀 후속 비교를 진행하였다. 이 탐색 표본과 별도로 평가 A 200개를 선정하였다. A에서 기존 Top-10은 75개(37.5%), 조건 확인 JSON은 125개(62.5%), 근거 번호는 143개(71.5%), 기사 출처와 발행 시각 추가는 138개(69.0%)였다. 같은 본문과 순서를 제공했으므로 검색 결과의 변경으로 설명되는 차이는 아니다.')
figure(figA,'그림 1  평가 A의 EM 비교. 같은 200질문과 Top-10 본문을 사용하였다.')
para('조건 JSON의 차이는 +25.0%p였으며 95% 대응 bootstrap 구간은 18.0~32.0%p였다. 근거 번호는 +34.0%p, 구간 27.0~40.5%p였고 개선 70개와 악화 2개였다. 두 비교는 Holm 보정 후에도 작은 p값을 보였다. 그러나 지시문, 출력 형식, 번호 등이 함께 달라져 어느 한 요소가 전체 개선을 만들었다고 단정할 수 없다.')
para('공통 194질문 평균 시간은 기존 10.66초, 조건 JSON 11.64초, 근거 번호 19.45초였다. 비슷한 입력량의 Top-13은 3,795.99토큰으로 EM 39.0%였으므로 근거 방식의 상승을 입력 증가만으로 설명하기 어렵다. Top-40은 11,505.80토큰, EM 38.5%, 평균 49.75초였다. 단, Top-40의 낮은 정확도가 잡음이나 위치 때문이라는 가설은 별도의 통제 실험 없이는 확정할 수 없다.')
h('5.3 토큰 증가의 원인',2)
para('평가 A의 본문은 평균 2,614.67토큰으로 동일했다. 질문, 제목, 문서 표시와 대화 포장도 같았다. 조건 JSON은 지시문 변화로 기존보다 약 66.97토큰이 늘어 총 2,998.55토큰이었다. 근거 번호 방식은 문장 번호 약 580.03토큰과 지시문 증가가 더해져 총 3,767.57토큰이었다. 실제 출력도 짧은 JSON 6.91토큰에서 근거 방식 136.23토큰으로 늘었다. 출력 상한 640토큰을 항상 소비한 것이 아니다. 토큰 구성과 API 관측값의 미세한 차이는 경계별 토큰화 차이와 함께 기록하였다.')
h('5.4 평가 B에서의 요인 분리',2)
para('교수님의 피드백에 따라 별도 평가 B 100개에서 조건 확인 지시와 근거 요구를 2×2로 비교하였다. 네 설정 모두 같은 문장 번호, Top-10 본문과 순서, JSON 디코딩, 출력 상한 640을 사용했다. 기본 JSON 68개, 조건 확인만 추가 73개, 근거 요구만 추가 48개, 두 요소 결합 70개였다.')
figure(figFactor,'그림 2  평가 B의 요인 실험. 네 조건은 번호와 JSON 및 출력 상한을 공유한다.')
para('짧은 JSON에 조건 확인을 더한 차이는 +5%p였으나 95% 구간은 −2~13%p로 0을 포함했다. 근거를 요구한 조건에서는 조건 확인의 차이가 +22%p(13~31%p)였다. 상호작용은 +17%p(7~27%p)로 나타났다. A의 근거 지시와 B의 요인 실험 지시는 완전히 같은 문구가 아니므로, 근거 출력 일반의 효과로 확대 해석하지 않는다. 기존 근거 지시에 조건 확인을 붙인 별도 비교는 둘 다 70개였지만 개선 6개와 악화 6개가 교차하였다. 두 요소의 결합이 항상 우수하지 않다는 결과이다.')
h('6 다른 입력 방식에 대한 적용')
h('6.1 평가 C의 공통 비교',2)
para('평가 C의 새 100질문에 Top-10, 기존 중복 제거 RECOMP, 기존 수정 LongLLMLingua 입력을 준비하고 직접 답변, 조건 JSON, 근거 번호를 적용하였다. 실패했던 정보별 선택 감점이나 RECOMP와 LongLLMLingua 결합은 포함하지 않았다. 선택 및 압축 설정을 고정하여 생성 방식의 효과를 비교하였다.')
figure(figC,'그림 3  평가 C의 입력 방식별 EM. 같은 100질문이며 조건 JSON에는 문장 번호가 있다.')
para('RECOMP는 35%에서 61%로, LongLLMLingua는 42%에서 65%로 올랐다. 각각 개선/악화는 27/1, 25/2였고 95% 차이 구간은 17~35%p, 15~31%p였다. 따라서 답변 생성 설정의 변화가 고정 Top-10에만 국한된 것은 아니었다. 다만 입력 선택 기법 자체를 개선한 결과와는 구분해야 한다.')
para('같은 생성 방식을 적용한 뒤에도 압축 방법이 고정 방식보다 유리한지는 별도 문제이다. 조건 JSON의 LongLLMLingua는 6,674.18토큰, EM 65%, 평균 57.41초였고, 비슷한 입력량의 Top-19는 6,718.01토큰, EM 65%, 26.08초였다. 맞힌 질문은 동일하지 않아 서로 5개씩 개선과 악화가 교차하였다. RECOMP는 6,399.11토큰, 61%, 24.74초였으며 Top-18은 6,370.80토큰, 62%, 24.51초였다. 압축의 추가 이점을 일관되게 확인하지 못하였다.')
h('6.2 간소화 설정과 출력 상한',2)
para('C에서 조건 확인 JSON의 문장 번호를 제거하면 Top-10의 EM은 59%에서 66%로 변했고 입력은 3,591.49에서 3,009.87토큰, 평균 시간은 13.80초에서 11.16초로 줄었다. 번호가 있는 방식과 없는 방식의 차이 구간은 0을 포함하며, 번호 제거의 정확도 개선을 확정적으로 주장하지 않는다. 다만 짧은 답만 요구할 때 번호의 입력 부담을 줄일 수 있었다.')
para('번호가 있는 짧은 JSON의 출력 상한을 640에서 64로 바꾼 비교는 59개로 같았다. 이후 번호 없는 설정을 상한 64로 다시 실행한 진단에서도 66개였으며 상한 640의 원시 출력과 모두 같았다. 이 후속 검사는 C를 재사용한 것이므로 새 독립 평가가 아니다. 최종 적용 후보는 고정 Top-10, 번호 없는 조건 확인 지시, answer JSON, 출력 상한 64로 정리하였다. 최종 후보를 선택한 뒤 아직 보지 않은 데이터에서 검증하는 단계는 남아 있다.')
h('6.3 개선이 집중된 질문과 근거 한계',2)
figure(figType,'그림 4  평가 C의 정답 형식별 진단. 데이터셋의 비교·추론·시간 유형과는 다른 구분이다.')
para('번호 없는 조건 JSON을 기존 답변과 비교하면 Yes/No가 정답인 61질문은 5개에서 38개로 늘었으나, 나머지 39질문은 27개에서 28개로 변했다. 전체 상승은 모든 질문에 고르게 나타난 것이 아니다. 부정과 비교 조건을 명확히 하고 불필요한 답변 보류를 줄이는 지시가 이 유형과 잘 맞았을 가능성이 있다. 정답 형식의 영향과 실제 다중 근거 연결 능력을 분리해야 한다.')
para('같은 C를 재사용하여 문서를 모두 제거한 진단에서는 43개, Top-10을 유지한 경우 66개를 맞혔다. 자료가 답변에 기여한다는 근거는 있지만, 문서 없는 상태의 43%는 모델의 사전 지식과 질문 형식만으로 정답 문자열을 낼 가능성을 보여준다. EM 상승만으로 모든 정답이 검색 근거에 충실하다고 결론 내릴 수 없다.')
para('근거 번호 존재 여부를 검사한 결과 Top-10과 RECOMP는 각각 6질문, LongLLMLingua는 2질문에서 존재하지 않는 번호 또는 비정상 참조를 출력하였다. 이 중 최종 답이 맞은 질문도 각각 4개, 2개, 1개였다. 존재하는 문장이라도 조건을 실제로 지지하는지는 별도 의미 검사가 필요하다. 이번 감사는 존재 여부 검사와 사례 분석이며 전체 근거 의미 정확도 평가는 아니다.')
h('7 실제 사례와 해석')
h('7.1 대상 선택 오류의 변화',2)
para('평가 A 질문 290은 여러 보도에서 고객 자금을 인수 거래에 사용한 혐의와 사기 및 공모 혐의로 연결되는 FTX 인물을 묻는다. 같은 Top-10 본문을 받은 기존 방식은 Gary Wang, 조건 JSON은 Sam Bankman-Fried를 출력했고 데이터셋 정답은 후자였다. 요구한 인물과 행동을 연결하도록 한 지시가 관련되었을 가능성은 있으나 모델 내부 판단을 직접 관찰한 것은 아니다.')
h('7.2 RECOMP 입력에서의 부정 조건',2)
para('평가 C 질문 228은 두 Sporting News 기사가 스포츠북이 새 정보나 부상, 선수 이동에도 배당을 절대 조정하지 않는다는 데 동의하는지 묻는다. RECOMP가 선택한 145문장과 순서를 유지했을 때 직접 답변은 Unknown, 조건 JSON은 정답 No였다. 입력에는 부상이나 선수 이동으로 배당이 바뀐다는 문장이 존재했다. 이 사례는 문장을 더 선택하지 않고도 질문의 부정 조건에 대한 답변이 달라질 수 있음을 보여준다.')
h('7.3 정답과 근거 정확도의 분리',2)
para('평가 C 질문 1311에서는 기존 Top-10의 Unknown이 근거 번호 설정에서 정답 Yes로 바뀌었다. 그러나 출력 근거에 D11S1과 D11S2가 포함되어 실제 Top-10 입력에 존재하지 않았다. 따라서 이 사례는 최종 정답률 개선과 근거 정확성 개선을 동일하게 볼 수 없음을 보여준다. 성공 사례와 함께 이러한 실패를 남기는 것이 적용 범위를 판단하는 데 필요하다.')
h('8 결론과 향후 과제')
para('본 프로젝트는 고정 검색 후보의 문서 수 선택, 문장 선택, 토큰 압축, 조건부 확대와 답변 생성 설정을 비교하는 실행 및 평가 파이프라인을 구성하였다. 선택과 압축의 변형은 입력 감소 또는 근거 증가를 보였으나 비슷한 입력량의 고정 기준선보다 지속적인 우위를 보이지 않았다. 이를 바탕으로 답변 단계까지 평가 범위를 넓혔으며, 같은 자료를 사용하는 조건 확인 및 구조화된 답변이 기존 직접 답변보다 높은 EM을 보이는 결과를 확인하였다.')
para('주요 성과는 새로운 선택·압축 알고리즘의 우월성을 입증한 것이 아니라, 동일 자료와 생성 모델에서 답변 설정이 만드는 큰 차이를 확인하고 다른 입력 구성에서도 검증한 데 있다. 초기 최적화 목표를 입력 토큰만의 감소에서 정확도와 실제 처리 부담의 공동 평가로 구체화하였다. 간소화된 Top-10 설정은 제한된 추가 비용으로 정확도를 높이는 적용 후보가 되었다.')
para('다만 한 생성 모델과 코퍼스에 한정되며 반복 실행 변동, 기사 및 주제 의존성, Yes/No 정답의 영향, 최종 설정 선택 후 평가 표본 재사용이 남아 있다. 후속 연구에서는 설정을 고정한 뒤 다른 모델과 기사 단위로 분리한 새 질문에서 확인하고, 사람의 판단을 포함한 근거 의미 정확도와 답변 보류의 적절성을 평가해야 한다. 추가 검색은 근거 부족 판단의 비용과 정확성이 검증된 뒤 별도 구성 요소로 결합할 필요가 있다.')
doc.add_paragraph().add_run().add_break(WD_BREAK.COLUMN)
h('참고문헌')
refs=[
'[1] Y. Xu et al., “Cluster-based Adaptive Retrieval: Dynamic Context Selection for RAG Applications,” arXiv:2511.14769, 2025.',
'[2] Z. Song et al., “Tail-Aware Adaptive-k: Query-Adaptive Context Selection for Retrieval-Augmented Generation,” arXiv:2606.11907, 2026.',
'[3] S. Meng et al., “From Ranking to Selection: A Simple but Efficient Dynamic Passage Selector for Retrieval Augmented Generation,” arXiv:2508.09497, 2025.',
'[4] F. Xu, W. Shi, E. Choi, “RECOMP: Improving Retrieval-Augmented LMs with Compression and Selective Augmentation,” ICLR, 2024.',
'[5] H. Jiang et al., “LongLLMLingua: Accelerating and Enhancing LLMs in Long Context Scenarios via Prompt Compression,” ACL, pp. 1658–1677, 2024.',
'[6] S. Jeong et al., “Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity,” NAACL, pp. 7036–7050, 2024.',
'[7] Y. Tang, Y. Yang, “MultiHop-RAG: Benchmarking Retrieval-Augmented Generation for Multi-Hop Queries,” COLM, 2024.']
for t in refs:note(t)

cols(1)
appendix_mode=True
h('부록 A 초기 선택 및 압축 실험의 비교 지표')
note('근거 보존과 실제 답변 정확도는 별개이다. 아래 값은 공통 2,189질문의 근거 분석이며 시간 측정의 표본과 경계는 각 실험 기록을 따른다.')
rows=[]
fixed=[*I['recomp_budget']['fixed_document_controls'],*[D['car']['fixed_frontier'][k] for k in ['lower','upper']],D['taak']['fixed_reference']['upper']]
for v in sorted({v['k']:v for v in fixed}.values(),key=lambda v:v['k']):rows.append(['Top-'+str(v['k']),fmt(v['prompt_tokens'],1),fmt(v['all_evidence']*100),fmt(v['fact_recall']*100)])
table(['고정 문서 수','평균 입력 토큰','모든 근거 보존 %','평균 근거 보존 %'],rows)
rows=[]
for name,v in [('CAR 기본',D['car']['methods']['car_raw']),('CAR 정규화',D['car']['methods']['car_normalized']),('TAA-k 기본',D['taak']['methods']['taak_official']),('TAA-k 범위 확대',D['taak']['methods']['taak_wide'])]:
    rows.append([name,fmt(v['prompt_tokens'],1),fmt(v['all_evidence']*100),fmt(v['fact_recall']*100),fmt(v['timing_mean_ms']),fmt(v['timing_p95_ms'])])
for key,label in [('raw_s108','RECOMP 108 허용'),('dedup_s108','RECOMP 108 제거')]:
    v=I['recomp_count']['methods'][key];tm=I['recomp_timing']['summary'][key]
    rows.append([label,fmt(v['prompt_tokens'],1),fmt(v['all_evidence']*100),fmt(v['fact_recall']*100),fmt(tm['mean_ms']),fmt(tm['p95_ms'])])
table(['방법','입력 토큰','모든 근거 %','평균 근거 %','선택 평균 ms','선택 p95 ms'],rows,[3.7,2.5,2.8,2.8,2.8,2.8])
para('CAR 정규화는 Top-15~16, TAA-k 확대와 RECOMP 108문장은 Top-20~21을 기준으로 비교하였다. Top-40 대비 입력 절감과 전체 근거 보존 감소는 CAR 정규화 59.8%와 20.42%p, TAA-k 확대 49.5%와 15.58%p, RECOMP 제거 49.6%와 18.27%p였다. RECOMP 선택 시간은 사전 벡터를 이용한 공통 32질문의 반복 측정이며, 모든 방법의 시간이 같은 표본에서 측정된 것은 아니다.')
h('LongLLMLingua의 24질문 원문 보존 비교',2)
rows=[]
for name,v in [('Top-'+k,I['long']['fixed'][k]) for k in ['5','10','18','19','20','21','22','40']]+[('기본 50%',I['long']['methods']['base50']),('문서 예산 축소 50%',I['long']['methods']['reduced50'])]:
    rows.append([name,fmt(v['prompt_tokens'],1),fmt(v['all_gold_exact']*100),fmt(v['mean_gold_exact_recall']*100)])
table(['설정','평균 입력 토큰','모든 근거 원문 %','평균 근거 원문 %'],rows)
note('수정 설정은 토큰 기준 Top-18~19, 압축 전 평균 선택 조각 21.33개 기준 Top-21~22와 비교한다. Top-40 대비 입력 54.5% 절감과 모든 근거 원문 보존 37.50%p 감소가 함께 나타났다. 문서 조각 수와 문장 수를 같은 단위로 취급하지 않는다.')

start_page('부록 B 최종 생성 평가의 상세 수치')
note('평가 A: 품질 200질문, 시간 공통 194질문. 입력과 출력은 API 관측 평균 토큰 수. 시간은 입력 준비와 생성 모델 로딩 및 생성 합계이며 최초 검색은 제외한다.')
names={'top5':'Top-5','top10':'Top-10','top11':'Top-11','top12':'Top-12','top13':'Top-13','top14':'Top-14','top20':'Top-20','top40':'Top-40','task_json10':'조건 JSON','citation10':'근거 번호','citation_meta10':'기사 정보 추가'}
rows=[[names[k],fmt(v['em']*100,1),fmt(v['f1']*100,2),fmt(v['input_tokens'],1),fmt(v['output_tokens'],1),fmt(v['total_seconds']),fmt(v['total_seconds_p95'])] for k,v in A.items()]
table(['설정','EM %','F1 %','입력 토큰','출력 토큰','평균 초','p95 초'],rows,[3.7,1.7,1.7,2.9,2.6,2.4,2.4])
h('평가 A의 입력 구성요소',2)
ks=['top10','task_json10','citation10','citation_meta10']
rows=[]
for label,fun in [('본문',lambda t:t['body']),('질문과 문서 표시 및 포장',lambda t:t['question_and_separator']+t['document_labels_and_titles']+t['wrapper_and_bos']),('지시와 답변 유도',lambda t:t['instruction_and_answer_cue_delta']),('문장 번호',lambda t:t['sentence_number_delta']),('출처와 발행 시각',lambda t:t['metadata_delta'])]:rows.append([label,*[fmt(fun(T[k])) for k in ks]])
table(['구성요소','기존','조건 JSON','근거 번호','기사 정보'],rows,[5.4,3,3,3,3])
note('구성요소는 경계를 나눠 다시 토큰화한 진단값이다. 연결 경계의 영향으로 API 입력 합계와 소수 토큰 차이가 있을 수 있다. 총비용 비교에는 위 API 입력 및 실제 출력값을 사용한다.')
h('평가 B의 요인 실험',2)
rows=[]
for k,label in [('f00','기본 JSON'),('f10','조건 확인'),('f01','근거 요구'),('f11','조건과 근거')]:
    v=B[k];rows.append([label,fmt(v['em']*100,1),fmt(v['input_tokens'],1),fmt(v['output_tokens'],1),fmt(v['total_seconds']),fmt(v['total_seconds_p95'])])
table(['설정','EM %','입력 토큰','출력 토큰','평균 초','p95 초'],rows)
note('평가 B: 품질 100질문, 시간 공통 92질문. 모든 요인 설정에서 번호, JSON, 최대 출력 640을 공유한다. C와 질문 목록이 다르므로 수치의 직접적인 우열 비교에는 사용하지 않는다.')

start_page('부록 C 입력 방식별 품질과 비용')
note('평가 C: 품질 100질문, 시간 공통 97질문. 근거 지표는 같은 입력을 사용한 생성 설정 사이에 변하지 않는다. 표의 모든 근거 및 평균 근거는 지정 원문 보존 기준이다.')
def ctable(mode,keys,title):
    h(title,2);rows=[]
    for k in keys:
        v=C[k+':'+mode]; label={'recomp':'RECOMP','long':'LongLLMLingua'}.get(k,k.replace('top','Top-'))
        rows.append([label,fmt(v['em']*100,1),fmt(v['f1']*100,1),fmt(v['input_tokens'],1),fmt(v['all_evidence']*100,1),fmt(v['fact_recall']*100,2),fmt(v['total_seconds']),fmt(v['total_seconds_p95'])])
    table(['입력','EM %','F1 %','토큰','모든 근거 %','평균 근거 %','평균 초','p95 초'],rows,[3.2,1.5,1.5,2.8,2.2,2.2,2,2],8.5)
ctable('direct',['top5','top10','top18','top19','top20','top40','recomp','long'],'기존 직접 답변')
ctable('short',['top10','top18','top19','top20','recomp','long'],'조건 확인 JSON과 문장 번호')
ctable('evidence',['top10','top18','top19','top20','recomp','long'],'답변과 근거 번호')
note('직접 답변 기준 Top-40 대비 입력 감소는 RECOMP 약 50.0%, LongLLMLingua 약 54.5%이며 전체 지정 근거 보존은 각각 19%p, 25%p 낮다. 토큰 감소와 적응적 선택의 이점을 분리한다. LongLLMLingua의 CPU 압축 비용을 누락하지 않는다.')

start_page('부록 D 고정 문서 수에 따른 근거 보존')
v=doc.add_paragraph();v.paragraph_format.keep_with_next=True;v.add_run().add_picture(str(W/'figures/fixed_trend.png'),width=Cm(16.8))
para('그림 5  평가 C 100질문에서 고정 k=1~40의 지정 원문 근거 보존 추세. 답변 정확도 곡선이 아니다.','Caption')
para('고정 prefix는 k가 커질수록 포함한 자료가 누적되므로 근거 보존이 감소하지 않는다. 그러나 답변 EM은 문서 수에 따라 단조 증가하지 않았다. Top-10의 모든 근거 보존은 15%, 평균 보존은 43.58%였고, Top-40은 43%와 69.50%였다. 지정 근거 보존, 의미적으로 충분한 정보, 모델의 답변 활용을 각각 구분해야 한다.')
h('불확실성과 질문별 변화',2)
rows=[]
for k,label in [('recomp:short - recomp:direct','RECOMP 조건 JSON - 직접'),('long:short - long:direct','LongLLMLingua 조건 JSON - 직접'),('top10:short - top10:short_noids','Top-10 번호 있음 - 없음')]:
    v=D['c']['paired'][k];rows.append([label,fmt(v['delta_pp'],1),f"{v['ci95_pp'][0]:.1f} ~ {v['ci95_pp'][1]:.1f}",f"{len(v['wins'])} / {len(v['losses'])}",f"{v['holm_p']:.2g}"])
table(['대응 비교','차이 %p','95% 구간 %p','개선 / 악화','Holm p'],rows,[6.4,2.4,3.4,2.6,2.6])
note('p값은 유효숫자 두 자리로 표시하였다. 구간은 질문 유형을 유지한 대응 재표집 결과이며 동일 기사나 주제 의존성, 다른 seed 또는 모델의 변동까지 반영한 것은 아니다.')
start_page('부록 E 전처리와 재현 명세')
rows=[]
for k,label in [('top10:short','Top-10 조건 JSON'),('recomp:short','RECOMP 조건 JSON'),('long:short','LongLLMLingua 조건 JSON'),('top20:short','Top-20 조건 JSON')]:
    v=C[k];rows.append([label,fmt(v['selector_seconds'],4),fmt(v['selector_seconds_p95'],4),fmt(v['prep_seconds'],4),fmt(v['prep_seconds_p95'],4)])
table(['설정','선택 평균 초','선택 p95 초','입력 준비 평균 초','입력 준비 p95 초'],rows,[5.4,3,3,3,3])
para('입력 준비에는 선택 또는 압축 시간이 포함되므로 두 열을 다시 합산하지 않는다. 최초 검색, 오프라인 문장 벡터화, 압축기 초기 로딩은 별도이다. C의 LongLLMLingua는 원래 압축 실행 시간을 각 생성 구성의 비용에 반영했으며 추적용 검증 실행을 서비스 처리 시간으로 중복 계산하지 않았다.')
h('최종 후보 설정',2)
table(['항목','설정'],[
['검색 및 입력','저장된 Top-40 중 Top-10 원문, 기존 순서 유지, 문장 번호 없음'],
['답변 지시','요구 대상, 출처, 날짜, 관계, 부정 확인. 없는 조건을 추가하지 않고 부족하면 unknown'],
['출력','answer 문자열만 허용하는 JSON 스키마, 설명 출력 없음'],
['생성','temperature=0, seed=20261029, num_ctx=16384, num_predict=64'],
['모델','llama3.2:latest / GGUF / Q4_K_M / 저장 메타데이터 3.2B'],
['검증 범위','C 재사용 진단에서 상한 640과 64의 원시 출력 100개 모두 동일'],
['적용 한계','별도 학습 및 검색 변경 없음. 조건 충족을 프로그램으로 보증하지 않음']],[3.1,14.3],9)
note('모델 digest: a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72')
h('조건 확인 지시의 실제 문구',2)
note(D['spec']['base']+D['spec']['condition_checks']+'\n'+D['spec']['short_output'])
h('기록 파일과 재현 경로',2)
paths=[
('초기 선택 및 압축','experiments/car_study, taak_study, recomp_count_study, longllmlingua_study'),
('문장 배치와 정보별 선택','experiments/recomp_order_20261110, recomp_aspects_20261118'),
('결합 및 조건부 확대','experiments/recomp_long_hybrid_20261118, adaptive_prefix_20261124, answer_first_20261125'),
('평가 A','experiments/citation_ablation_20261128'),
('평가 B','experiments/generation_factors_20261202'),
('평가 C','experiments/generation_transfer_20261204'),
('후속 진단','experiments/final_validation_20261205')]
for name,path in paths[-4:]:note(name+'  '+path)
para('각 최종 평가 폴더의 protocol.json에는 질문 목록과 생성 설정, results/summary.json에는 집계와 대응 비교가 저장되어 있다. 원시 호출 JSONL에는 요청, 응답, 토큰과 시간이 있고 frozen_manifest.json은 주요 코드와 자료의 해시를 보존한다. 최종 보고서는 이 기록을 집계한 결과이며, 보고서 작성 중 새 답변 생성은 수행하지 않았다.')

doc.core_properties.title='RAG 입력 컨텍스트 최적화 기법의 비교와 답변 생성 방식 개선'
doc.core_properties.author='강태영';doc.core_properties.subject='2026학년도 2학기 졸업프로젝트 최종보고서'
# Remove inherited template rules and theme font overrides.
for root in [doc.styles.element,doc.element]:
    for el in list(root.iter(qn('w:pBdr'))):el.getparent().remove(el)
    for el in root.iter(qn('w:rFonts')):
        for attr in list(el.attrib):
            if 'theme' in attr.lower():del el.attrib[attr]
        for attr in ['ascii','hAnsi','eastAsia','cs']:el.set(qn('w:'+attr),'Pretendard')
styles['Subtitle'].font.italic=False
for pp in doc.paragraphs:
    for run in pp.runs:
        rf=run._r.get_or_add_rPr().get_or_add_rFonts()
        for attr in ['ascii','hAnsi','eastAsia','cs']:rf.set(qn('w:'+attr),'Pretendard')
dest=O/'강태영_졸업프로젝트_최종보고서.docx';doc.save(dest)
(O/'최종보고서_본문.md').write_text('\n\n'.join(manuscript))
(W/'source_manifest.json').write_text(json.dumps(D['provenance'],ensure_ascii=False,indent=2))
print(dest)
print('paragraphs',len(doc.paragraphs),'tables',len(doc.tables),'chars',sum(map(len,manuscript)))
