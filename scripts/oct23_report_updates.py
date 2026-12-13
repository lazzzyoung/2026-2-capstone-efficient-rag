"""Audience-facing additions shared by report generators; no experiment reruns."""
from pathlib import Path
import json, os, re
ROOT=Path(__file__).resolve().parents[1]
MEETING=ROOT/'output/2026-10-23/발표/index.html'
TIMING=ROOT/'experiments/longllmlingua_full_20261022/results/timing_summary.json'
START='<!-- oct23:start -->';END='<!-- oct23:end -->'
LEARNING={
 'CAR':('검색 후 · 문서 선택','논문 Algorithm 1 기반 독립 구현. 별도 선택 모델 학습 없음.','군집 후보 수·좌표 스케일·경계 선택 규칙은 코드·파라미터로 변경할 수 있다. 순위 정규화는 이미 비교했으며, 같은 입력량의 고정 방식 대비 우위는 확인하지 못했다.'),
 'TAA-k':('검색 후 · 문서 선택','공식 선택 코드 사용. 별도 선택 모델 학습 없음.','검사 범위·후보 절단점 설정은 코드로 변경할 수 있다. 범위 확대는 이미 비교했다. 추가 계산 대비 선택 품질의 뚜렷한 우위는 미확인이다.'),
 'RECOMP':('검색 후 · 문장 선택','공식 HotpotQA 추출형 학습 모델 사용. 이번 실험에서 재학습하지 않음.','문장 수·토큰 예산·동일 기사 동일 문장 제거는 코드로 변경할 수 있다. 문장 관련성을 판단하는 모델 자체를 바꾸려면 미세조정을 검토한다.'),
 'LongLLMLingua':('검색 후 · 문서 선택과 토큰 압축','공식 코드와 공개 GPT-2 사용. 이번 실험에서 재학습하지 않음.','남길 비율·문서 선택 예산·삭제 보호 규칙은 코드로 변경할 수 있다. 공개 모델로 실행 가능하며, 점수 모델 자체를 적응시키는 경우에는 별도 학습이 필요할 수 있다.'),
 'Adaptive-RAG':('검색 전 · 처리 경로 선택','공개 학습 자료로 T5-small 분류기를 로컬 재학습. 저자 분류기 가중치 재사용 아님.','이미 학습한 분류기의 경로 전환 기준은 재학습 없이 변경 가능하다. 새 데이터에서 경로를 판단하는 능력을 바꾸려면 적합한 경로 라벨과 재학습을 검토한다.'),
 'DPS':('검색 후 · 문서 묶음 선택','학습된 문서 선택 모델이 필요하다. 현재 재현 보류.','공개 LoRA 모델 후보는 있으나 논문 최종 가중치·정확한 실행 절차와의 일치 여부가 미확인이다. 확인된 가중치를 확보하면 추가 학습 없이 적용할 수 있고, 확보하지 못하면 학습 데이터 구성과 미세조정이 필요하다.')}

def rel(path,target):return os.path.relpath(target,Path(path).parent)
def tab(head,rows):return '<div style="overflow:auto"><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table></div>'
def timing_panel(path):
 if not TIMING.exists():return ''
 s=json.loads(TIMING.read_text());names={'base25':'기본 · 25% 남김','reduced25':'수정 · 25% 남김','base50':'기본 · 50% 남김','reduced50':'수정 · 50% 남김'}
 rows=[[label,f'{s["methods"][k]["mean_seconds"]:.2f}초',f'{s["methods"][k]["p95_seconds"]:.2f}초'] for k,label in names.items()]
 return '<h3>10월 23일 완료 · 공통 32질문의 반복 시간 측정</h3>'+tab(['설정','평균 압축 시간','p95'],rows)+'<p>32질문 × 네 설정 × 세 번 = 384회 완료. CPU 1스레드에서 각 질문의 세 번 중앙값을 대표값으로 사용했다. 질문 ID는 CAR·TAA-k·RECOMP 공통 시간 표본과 일치한다. Adaptive-RAG의 시간 표본은 공개 3,000질문에서 뽑은 별도 32질문이다.</p><p>문서 점수 계산·선택·토큰 삭제를 포함한다. 모델 로딩·검색·프롬프트 조립·답변 생성은 제외한다. 측정 날짜와 작업용 Mac의 부하가 달라질 수 있다. 근거 보존은 기존 24질문 결과이며, 2,189질문 전체 품질 평가는 미완료다.</p><p>25% 목표에서 수정 후 평균 시간은 22.7%, 50% 목표에서는 26.5% 감소했다. 압축 시간 감소가 전체 답변 시간 단축을 뜻하지 않는다.</p><p><a href="'+rel(path,TIMING)+'">반복 시간 원자료</a> · <a href="'+rel(path,TIMING.parent/'timing_resume_validation.json')+'">384회 검증 기록</a></p>'

def decorate(raw,path):
 path=Path(path).resolve()
 raw=re.sub(re.escape(START)+r'.*?'+re.escape(END),'',raw,flags=re.S)
 name=path.parent.name
 if '2026-10-07' in str(path) and name in ['LongLLMLingua','DPS']:
  status='24질문 근거 보존·수정 비교 및 공통 32질문의 384회 반복 시간 측정 완료' if name=='LongLLMLingua' else '학습 모델 후보·실행 절차의 논문 일치 여부 확인 전 재현 보류'
  raw=raw.replace('현재 상태: 이 순서의 구현·수정 검증은 아직 시작하지 않았습니다.', '현재 상태: '+status)
  raw=raw.replace('2026-10-07 실험 계획','상세 보고서 안내')
 if name=='2026-10-07':
  for method,status in [('LongLLMLingua','24질문 근거 평가 · 반복 시간 완료'),('DPS','재현 보류')]:
   raw=raw.replace('<span class="status">차례 대기</span><p><a class="title" href="'+method+'/index.html">','<span class="status">'+status+'</span><p><a class="title" href="../2026-10-15/'+method+'/index.html">')
 if name=='Adaptive-RAG':
  raw=raw.replace('CPU 1스레드, 같은 32질문×3회.', 'CPU 1스레드, 공개 시험 3,000질문 중 별도 32질문×3회.')
 if name=='LongLLMLingua' and '2026-10-15' in str(path):
  raw=raw.replace('반복 측정에 따른 안정성 검증은 아직 하지 않았습니다.', '이 표는 10월 15일의 24질문·4스레드·단회 예비 측정입니다. 공통 32질문·1스레드·3회 반복 결과는 상단 별도 표에 제시합니다.')
  raw=raw.replace('기존 32질문 × 3회·1스레드 시간 측정 대신 24질문 × 1회·4스레드', '시간 측정은 공통 32질문 × 3회·1스레드까지 완료. 24질문 × 1회·4스레드 값은 예비 기록')
  raw=raw.replace('전체 질문 확장, 공통 장비·스레드·반복 조건의 시간 측정, 동일 생성 모델을 이용한 답변 EM/F1·전체 시간 평가', '전체 질문의 근거 보존 평가 확장, 동일 생성 모델을 이용한 답변 EM/F1·전체 시간 평가')
  raw=raw.replace('기존 기법의 1스레드 반복 측정값과 이번 4스레드 단회 측정값을 합쳐 속도 순위를 매기지 않습니다.', '이 표의 4스레드 단회 기록과 상단의 1스레드 반복 측정값은 별도 실험입니다. 서로 섞어 속도 순위를 매기지 않습니다.')
 if name=='공통기준' and '2026-10-15' in str(path):
  raw=raw.replace('24질문 × 1회 · 4스레드 · 예비 측정','공통 32질문 × 3회 · 1스레드 완료. 기존 24질문·4스레드 단회 기록 별도')
  raw=raw.replace('소규모 압축·수정 비교. 전체 평가와 반복 시간 측정 미완료','24질문 근거 보존·수정 비교 및 반복 시간 측정 완료. 전체 근거 보존 평가는 미완료')
 link='<p><a href="'+rel(path,MEETING)+'">10월23일 발표 내용 →</a></p>'
 body=link
 if '2026-10-07' in str(path) and name in ['LongLLMLingua','DPS']:
  body+='<p><a href="'+rel(path,ROOT/'output/2026-10-15'/name/'index.html')+'"><b>'+name+' 현재 상세 실험·분석 보고서 →</b></a></p>'
 if name in LEARNING:
  stage,origin,change=LEARNING[name]
  body+='<h2>RAG에서의 역할과 적용 조건</h2>'+tab(['위치','현재 구현·학습','수정 가능한 부분'],[[stage,origin,change]])
  if name=='RECOMP':
   body+='<p><b>완료한 수정:</b> 같은 기사에 속한 완전히 같은 문장의 중복 제거. <b>후속 가설:</b> 한 기사에 문장 선택이 몰릴 때 점수를 조절해 다른 연결 근거를 보존하는 규칙. 후속 가설은 아직 구현·검증하지 않았다.</p>'
  if name=='Adaptive-RAG':
   body+='<p>답변 평가는 저자 공개 3,000질문의 저장 답변을 선택 경로에 연결한 재평가다. 공통 MultiHop-RAG 2,189질문에서는 경로 분류만 수행했다. 분류기 시간은 공개 시험셋에서 뽑은 별도 32질문이며, 다른 네 기술의 공통 MultiHop-RAG 시간 표본과 다르다.</p>'
  if name=='LongLLMLingua':
   body+=timing_panel(path)
   body+='<details><summary>25%·50% 목표와 네 설정의 의미</summary><p>25%는 원래 문맥 토큰의 약 4분의 1을 남기는 목표이며, 25%를 삭제한다는 뜻이 아니다. 예를 들어 원래 자료가 약 10,000토큰이면 목표는 약 2,500토큰이다. 50% 목표는 약 5,000토큰이다. 질문 길이·문서 단위 선택·토크나이저에 따라 실제 출력은 목표와 다를 수 있다.</p><p>기본은 문서 선택 예산을 목표의 2배로, 수정은 목표 +100토큰으로 두었다. 같은 최종 목표에서 문서를 먼저 적게 고르면 남긴 문서 내부의 삭제 부담은 줄지만 다른 근거 출처를 놓칠 수 있다. 두 비율과 두 예산을 조합한 네 설정이다. 별도 모델 학습은 하지 않았다.</p></details>'
 if name in LEARNING or name.startswith('2026-') or name in ['공통기준','종합비교']:
  block=START+'<section id="oct23-current" style="margin:20px 0;padding:24px;border:1px solid #42675f;border-radius:12px">'+body+'</section>'+END
  match=re.search(r'<main\b[^>]*>',raw)
  if match:raw=raw[:match.end()]+block+raw[match.end():]
 return raw
