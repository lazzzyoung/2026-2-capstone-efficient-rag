"""Audience-facing research pages, 2026-10-15. Uses measured, versioned artifacts."""
from pathlib import Path
import sys,json,html,shutil,math
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build_readable_reports import CSS,table,section
OUT=ROOT/'output/2026-10-15';EXP=ROOT/'experiments/longllmlingua_study'
E=lambda x:html.escape(str(x));pct=lambda x:f'{100*x:.2f}%';num=lambda x:f'{x:,.1f}'
EXTRA='''p,li,a,td,th{overflow-wrap:anywhere}figure{margin:24px 0}figcaption{color:#b4c3ca;font-size:14px;margin-top:8px}.flow{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.flow .box{flex:1;min-width:180px}mark{background:#4f3c29;color:#ffcead}td:first-child{font-weight:bold}.fact{font:16px/1.8 Arial,sans-serif;overflow-wrap:anywhere}.badge{color:#ffad76}.toc{position:relative} @media print{body,main{background:white;color:#172126}p,li,h1,h2,strong,b,th,td{color:#172126}.box,.card{background:#edf2f3}section{break-inside:avoid}nav{display:none}}'''
def page(name,body,home=False):
 d=OUT if home else OUT/name;d.mkdir(parents=True,exist_ok=True)
 back='' if home else '<a class="small" href="../index.html">← 2026.10.15 연구 진행 현황</a>'
 from oct23_report_updates import decorate
 (d/'index.html').write_text(decorate(f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(name)}</title><style>{CSS+EXTRA}</style></head><body><main>{back}{body}</main></body></html>',d/'index.html'))
def fig(name,alt):return f'<figure><img src="자료/{name}.png" alt="{E(alt)}"><figcaption>{alt}</figcaption></figure>'
def common():
 b='<div class="eyebrow">2026.10.15 · 공통 기준</div><h1>입력을 줄인 만큼,<br>근거와 시간을 함께 확인한다</h1>'
 b+=section('pool','1. 같은 검색 결과에서 무엇이 달라졌나?', '<p>공통 자료는 뉴스 기반 <b>MultiHop-RAG</b>입니다. 여러 기사의 정보를 연결해야 하는 질문에서, 검색 후 줄이기 과정이 연결 근거를 잃는지 확인합니다. CDP는 CAR 원논문의 데이터이며 이번 로컬 실험 데이터가 아닙니다.</p>'+table(['항목','고정한 조건'],[['기존 공통 평가 풀','2,189질문 · 질문당 검색 후보 Top-40'],['검색기·문서 조각','all-MiniLM-L6-v2 · 256토큰 조각 · 32토큰 중복'],['LongLLMLingua 이번 표본','24질문 · 비교/추론/시간 질문 각 8개 · 사전 고정'],['구현 점검용 질문','별도 4질문 · 평가 표본과 겹치지 않음'],['고정 비교','Top-5·10·20·40 및 실제 입력 토큰을 앞뒤에서 감싸는 고정 k'],['추가 개수 비교','문서 선택 평균의 내림·올림·반올림 k. 토큰 압축 후 온전한 문서 수와는 구분']]))
 b+=section('scope-differences','같은 기준과 다른 실행 범위',table(['항목','기존 CAR·TAA-k·RECOMP','이번 LongLLMLingua'],[['실험 순서','기술·논문 결과 → 기본 방식 → 한 가지 수정 → 가설 검증 → 적용 판단','같은 흐름으로 비교'],['질문·후보','2,189질문 · 동일 Top-40','그중 24질문 · 같은 질문의 Top-40 재사용'],['고정 기준','Top-5·10·20·40 + 평균 선택량 및 실제 토큰 대응 k','동일 기준. 고정 Top-1~40 전 구간도 비교'],['입력량','공통 지시문·질문·제목을 포함한 o200k_base 토큰','같은 계산. 모델 내부 압축 토큰 예산과 구분'],['근거 판정','출처가 맞는 지정 근거가 남았는지 확인','토큰 삭제 후 원래 위치·출처를 추적해 원문 일치 확인'],['시간 측정','동일 32질문 × 3회 · 1스레드 · 질문별 중앙값 집계','24질문 × 1회 · 4스레드 · 예비 측정'],['현재 범위','전체 공통 질문의 선택·문장 추출 평가','소규모 압축·수정 비교. 전체 평가와 반복 시간 측정 미완료']])+'<p>같은 24질문의 고정 Top-1~40 총 960개 결과에서 입력 토큰·모든 근거 보존·평균 근거 보존 값은 기존 CAR 원자료와 일치했습니다. 표본이 다른 전체 평균이나 측정 조건이 다른 시간을 직접 순위 비교하지 않습니다.</p>')
 b+=section('metrics','2. 품질과 처리 부담을 나눠 측정한다',table(['지표','의미','해석 범위'],[['입력 토큰','지시문·제목·질문·압축된 문맥까지 o200k_base로 계산','목표 비율이 같아도 실제 입력은 다를 수 있음'],['모든 지정 근거 보존','질문의 지정 근거가 원래 출처까지 맞게 모두 남았는지','답변 정답률과 다름'],['평균 지정 근거 보존','질문별 남긴 근거 비율을 평균','토큰 삭제 후 원문 일치를 엄격히 검사'],['압축 시간','문서 점수 계산 + 문서 선택 + 토큰 삭제, CPU 4스레드','모델 로딩·검색·답변 생성 제외. 평균/p95'],['근거 토큰 생존율','원래 근거에 해당한 토큰 위치 중 남은 비율','일부 단어가 남았다는 뜻이며 의미 보존을 보증하지 않음']])+'<p>문서·문장을 통째로 고르는 방법과 단어 일부를 삭제하는 방법은 출력 단위가 다릅니다. 원문 불일치는 원래 출처의 토큰 위치를 추적해 단어 손상을 찾는 진단 지표이며, 곧바로 의미 손실이나 오답으로 판정하지 않습니다.</p><div class="box"><b>설명용 예시</b><p>원문 “Its headquarters are in Seoul.”이 “headquarters in Seoul”로 줄면 원문 전체 일치는 실패합니다. 그래도 본사 위치를 답할 정보는 남아 있을 수 있습니다. 반대로 “Seoul”이 없어지면 핵심 정보가 사라집니다. 이 차이는 원문 일치 수치 하나로 모두 구별할 수 없습니다.</p></div>')
 b+=section('generation','3. 답변 생성 전 평가의 목적','<p>지금은 <b>검색 누락 → 선택 누락 → 압축 손상</b> 중 문제가 생긴 위치를 분리합니다. 생성 모델까지 동시에 바꾸면 답변 차이가 자료 선택 때문인지 모델의 추론·내부 지식 때문인지 구별하기 어렵습니다.</p><p>로컬 모델은 외부 API 과금 없이 답변을 만들 수 있습니다. 답변 평가를 미룬 주된 이유는 실험 원인을 분리하기 위해서입니다. 다음 단계에서는 동일한 생성 모델·프롬프트·출력 길이·질문을 고정해 답변 EM/F1과 전체 시간을 함께 측정해야 합니다.</p><div class="box"><b>입력 토큰 절감 ≠ 응답 시간 단축 ≠ 답변 품질 유지</b><p>압축 계산이 추가되므로 실제 생성 시간이 얼마나 줄었는지 확인하기 전에는 전체 속도 향상을 주장하지 않습니다.</p></div>')
 b+=section('scope','4. 재현과 적용 실험의 구분','<p>원논문 표는 저자의 결과입니다. 이번 LongLLMLingua는 공식 알고리즘을 GPT-2와 공통 검색 후보에 적용한 CPU 소규모 실험입니다. 논문 주 실험의 LLaMA-2-7B-Chat·데이터·생성 모델·GPU 조건을 그대로 재현한 결과가 아닙니다.</p><p>Adaptive-RAG의 기존 결과는 공개된 과거 답변 기록을 활용한 경로 평가로, 공통 Top-40에서 새 답변을 생성한 결과와 구분합니다. DPS는 실행 가능한 공식 절차와 최종 가중치 대응 관계를 확인하지 못해 재현 보류 상태입니다.</p><p><a href="../../2026-10-07/공통기준/index.html">기존 네 기법의 상세 평가 기준</a></p>')
 page('공통기준',b)
def dps():
 sources=ROOT/'experiments/dps_study/sources';target=OUT/'DPS/자료';target.mkdir(parents=True,exist_ok=True)
 for name in ['model_metadata.json','adapter_config.json','args.json']:
  if (sources/name).exists():shutil.copy2(sources/name,target/name)
 audit={'date':'2026-10-15','status':'reproduction_deferred','paper':'https://arxiv.org/abs/2508.09497','author_homepage':'https://dw2283.github.io/wangding.github.io/','candidate_model':'https://huggingface.co/mellomeng/DPS','candidate_revision':'b0945c47ba8afe5829725a3ebda34d1c342c366b','found':'LoRA adapter metadata for Qwen2.5-7B-Instruct; public account name matches first author name','unverified':['Author-endorsed repository and complete inference pipeline','Whether this adapter is the final paper checkpoint','Full training-data recipe alignment and exact evaluation prompt'],'execution':'not run','benchmark_metrics':None}
 (target/'status.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
 b='<div class="eyebrow">DPS · 2026.10.15 · 공개 자료 점검</div><h1>문서를 함께 읽고<br>남길 문서 번호를 학습해서 고른다</h1><p class="lead">현재 상태: <b class="badge">재현 보류</b></p>'
 b+=section('what','1. 무엇을 배우는 선택기인가?','<p>DPS는 질문과 여러 후보 문서를 함께 입력받고, 도움이 되는 문서 번호들을 출력하도록 학습한 선택 모델입니다. 검색 점수만으로 일정 위치를 자르는 것과 달리, 문서 간의 관계를 함께 고려하는 것을 목표로 합니다.</p><p>논문은 Qwen2.5-7B 기반 지도학습과 BGE-M3 검색 후보 30개를 사용합니다. HotpotQA·MuSiQue·2WikiMultihopQA 및 분야별 질문에서 선택 이후의 답변 품질을 평가했습니다. <a href="https://arxiv.org/html/2508.09497v1">원논문</a></p>')
 b+=section('found','2. 공개 자료에서 확인한 범위',table(['자료','확인한 사실'],[['논문·저자 홈페이지','논문과 방법 설명은 공개. 저자 홈페이지의 Code 링크는 논문으로 연결'],['학습 모델 후보','Hugging Face의 mellomeng/DPS에서 LoRA 설정과 가중치 목록 확인'],['어댑터 설정','Qwen2.5-7B-Instruct · LoRA rank 8 · alpha 32'],['불확실한 부분','원논문 최종 체크포인트인지, 학습 데이터와 공식 실행 절차가 일치하는지 미확인']])+'<p><b>모델 후보는 찾았지만, 이 모델로 원논문 구현을 실행했다고 부를 근거가 충분하지 않습니다.</b></p>')
 b+=section('next','3. 왜 다른 모델로 대체하지 않았나?','<p>학습하지 않은 범용 모델에게 문서 번호를 고르게 하면 DPS의 학습된 선택 능력을 검증한 것이 아닙니다. 현 단계에서는 토큰·근거 보존·시간 결과를 만들지 않고, 공식 체크포인트와 입력 형식이 확인된 뒤 동일 후보 평가로 연결합니다.</p><p>확인할 항목은 체크포인트의 논문 대응 관계, 후보 문서 직렬화 형식, 문서 번호 파싱 규칙, 생성 설정입니다. 학습 데이터와 평가 데이터가 겹치지 않는지도 확인해야 합니다.</p>')
 b+=section('sources','출처와 확인 기록','<p><a href="https://arxiv.org/abs/2508.09497">논문</a> · <a href="https://dw2283.github.io/wangding.github.io/">저자 홈페이지</a> · <a href="https://huggingface.co/mellomeng/DPS">학습 모델 후보</a> · <a href="자료/status.json">확인 상태</a> · <a href="자료/adapter_config.json">LoRA 설정</a> · <a href="자료/args.json">공개 실행·학습 인자</a></p><p class="small">확인 기준일 2026.10.15. 공개 범위는 이후 달라질 수 있습니다. 모델 후보의 논문 공식성을 확정한 기록이 아닙니다.</p>')
 page('DPS',b)
def long_report():
 source=EXP/'evaluation';s=json.loads((source/'summary.json').read_text());m=s['methods'];f=s['fixed'];n=s['sample_size'];p=json.loads((EXP/'protocol.json').read_text());r=[json.loads(l) for l in (source/'details.jsonl').read_text().splitlines()]
 target=OUT/'LongLLMLingua/자료';target.mkdir(parents=True,exist_ok=True)
 for filename in ['summary.json','per_query.csv','validation.json','manifest.json','details.jsonl','artifact_hashes.json','consistency_audit.json']:shutil.copy2(source/filename,target/filename)
 fixed_rows=json.loads((source/'fixed_topk.json').read_text())
 for row in fixed_rows:
  row.pop('compression_seconds',None)
  row['time_status']='not measured as a comparable end-to-end stage'
 (target/'fixed_topk.json').write_text(json.dumps(fixed_rows,ensure_ascii=False))
 for filename in ['protocol.json','requirements.lock.txt','RUNBOOK.txt']:shutil.copy2(EXP/filename,target/filename)
 for filename in ['trace_audit.json','variant_audit.json','metric_checks.json']:shutil.copy2(EXP/'pilot'/filename,target/filename)
 labels={'base25':'기본 · 25% 목표','reduced25':'수정 · 25% 목표','base50':'기본 · 50% 목표','reduced50':'수정 · 50% 목표'}
 b='<div class="eyebrow">LongLLMLingua · 2026.10.15 · CPU 소규모 적용 실험</div><h1>문서 안의 단어까지 줄이면<br>입력과 근거는 어떻게 달라질까?</h1><p class="lead">공식 코드의 기본 방식과, 문서 선택량을 바꾼 방식의 비교</p><p class="small">동일 Top-40 · 평가 24질문 × 4설정 · 답변 생성 미실행 · 전체 2,189질문 평가 및 반복 시간 측정은 미완료</p><nav><a href="#what">기술 이해</a><a href="#paper">논문 결과</a><a href="#ours">실험 환경</a><a href="#baseline">수정 전 결과</a><a href="#compare">논문과 비교</a><a href="#change">개선 가설</a><a href="#results">수정 결과</a><a href="#hypothesis">가설 검증</a><a href="#example">실제 사례</a><a href="#tradeoff">품질·비용 절충</a><a href="#next">프로젝트 적용</a><a href="../공통기준/index.html">공통 기준</a></nav>'
 b+=section('what','1. 문장을 고르는 데서 한 단계 더 들어간다','<p>CAR·TAA-k는 주로 문서 개수를 줄이고, RECOMP의 추출 방식은 문장을 고릅니다. <b>LongLLMLingua는 질문에 덜 필요한 토큰을 문서 안에서도 삭제</b>합니다. “토큰”은 모델이 읽는 단위로, 단어 하나가 여러 토큰으로 나뉠 수도 있습니다.</p><div class="flow"><div class="box"><b>문서별 중요도</b><p>이 문서를 봤을 때 질문을 얼마나 잘 예측하는가?</p></div><span>→</span><div class="box"><b>문서 선택·배치</b><p>중요한 문서를 먼저 고르고 순서를 정함</p></div><span>→</span><div class="box"><b>토큰 삭제</b><p>질문이 있을 때와 없을 때의 정보 차이로 중요도를 계산</p></div></div><p>긴 입력의 중간에 중요한 정보가 묻히는 문제도 겨냥합니다. 관련 문서를 앞으로 배치하고 불필요한 내용을 줄여 답변 모델이 핵심 정보를 더 쉽게 보게 하려는 설계입니다. 질문별 중요도를 기준으로 문맥 전반에서 남길 토큰을 고릅니다. 전체적으로 얼마나 줄일지는 사람이 정한 입력 예산입니다. 이번의 25%·50% 목표도 자동으로 찾은 최적 비율이 아닙니다. 그 예산 안에서 어느 문서·토큰을 남길지 정하며, 문서별 중요도에 따라 배분하는 비율은 달라집니다. 결과가 사람이 읽기 자연스러운 문장일 필요는 없습니다. 논문의 답변 후처리인 원문 부분 복원은 답변을 생성한 뒤 적용하는 단계이므로 이번 실험에는 포함하지 않았습니다.</p>')
 b+=section('paper','2. 논문에서는 답변 품질까지 확인했다', '<p>주 실험은 LLaMA-2-7B-Chat으로 입력을 압축하고 GPT-3.5-Turbo 등의 답변을 평가했습니다. NaturalQuestions·LongBench·ZeroSCROLLS·MuSiQue·LooGLE 등에서 긴 입력의 비용과 답변 품질을 함께 확인했습니다.</p>'+table(['논문 MuSiQue · Table 7','입력 토큰','답변 F1'],[['원래 입력','2,427','45.8'],['LongLLMLingua · 주 모델','1,077','51.2'],['LongLLMLingua · GPT2-small 보조 실험','1,095','48.4']])+'<p>MuSiQue에서는 입력을 줄이면서 답변 F1도 높아졌습니다. 논문은 V100 32GB 환경에서 압축과 답변 요청을 포함한 시간도 평가했습니다. <b>위 숫자는 저자의 결과이며 이번 CPU 실행 결과가 아닙니다.</b></p><p class="small"><a href="https://aclanthology.org/2024.acl-long.91.pdf">논문 §5·Appendix B·Table 7</a>. GPT-2 보조 실험이 있어도, 데이터·문서 수·답변 생성 조건이 다른 이번 실험을 그 결과의 재현으로 볼 수는 없습니다.</p>')
 b+=section('ours','3. 이번에는 압축 단계의 동작을 먼저 검증했다',table(['항목','실행 조건'],[['질문·후보',f'기존 2,189질문 중 사전 고정 {n}질문 · 각각 동일 Top-40'],['표본 구성','비교·추론·시간 질문 각 8개. 별도 점검용 4질문과 분리'],['코드','Microsoft 공식 LongLLMLingua · commit 5a4c78ae18ab…'],['압축 모델','공개 GPT-2 소형 모델 · CPU 4스레드 · 별도 학습 없음'],['지시문·질문','최종 답변용 지시문과 질문은 압축 대상에서 제외하고 공통 형식 유지'],['남길 비율 목표','원래 문맥의 25% 및 50%를 남기는 목표. 고정 토큰 상한이 아니며 실제 출력 토큰 별도 계산'],['주요 설정','iterative_size=200 · 질문 조건 비교 사용 · 문서 중요도순 정렬 · 동적 비율 0.3'],['측정 범위','문서 선택 이후 원문 근거·근거 토큰·입력량·압축 시간. 답변 EM/F1 미측정']])+'<p>압축 점수 계산에는 GPT-2의 모델 추론을 사용합니다. “답변 생성 미실행”은 모델 계산 자체가 없다는 뜻이 아니라, 최종 질문의 답을 생성하지 않았다는 뜻입니다.</p><p>기본 방식도 <b>공식 코드의 이번 적용 설정</b>을 뜻합니다. 모델·데이터·입력 구성까지 원논문 전체와 동일하다는 뜻은 아닙니다. 근거 추적 코드는 삭제된 토큰의 원래 위치만 기록하며, 기본·수정 각각의 점검 질문에서 원본 코드와 출력이 완전히 일치했습니다.</p><p class="small">모델의 1,024토큰 처리 창은 공식 구현의 이동 창으로 사용합니다. 전체 Top-40을 앞의 1,024토큰으로 잘라 넣지 않았습니다. 개별 문서의 질문·제약 문구를 포함한 점수 계산 입력은 최대 485토큰으로 처리 창 이내입니다.</p>')
 # Baseline interpretation precedes the modification, as in the earlier method reports.
 base_rows=[]
 for key in ['40','20','10','5']:
  v=f[key];base_rows.append([f'고정 Top-{key}',num(v['prompt_tokens']),f'{v["successes"]}/{n} · {pct(v["all_gold_exact"])}',pct(v['mean_gold_exact_recall'])])
 for key in ['base25','base50']:
  v=m[key];base_rows.append([labels[key],num(v['prompt_tokens']),f'{v["successes"]}/{n} · {pct(v["all_gold_exact"])}',pct(v['mean_gold_exact_recall'])])
 b+=section('baseline','4. 수정 전 방식은 어떤 결과를 보였나?', '<p><b>기본 방식</b>은 공식 코드에 GPT-2와 동일 검색 후보를 적용하고, 문서 선택 예산을 목표의 2배로 둔 설정입니다. 아래는 이후 수정과 같은 평가 24질문의 결과입니다. 가설은 이 평가 결과가 아니라, 별도 점검 4질문의 출력에서 출발했습니다.</p>'+table(['방법','평균 입력 토큰','모든 근거 원문 보존','평균 근거 원문 보존'],base_rows)+f'<p>Top-40에서 모든 근거가 있었던 질문은 {f["40"]["successes"]}/{n}개입니다. 기본 방식은 입력을 약 {100*m["base50"]["token_saving_vs_top40"]:.1f}% 또는 {100*m["base25"]["token_saving_vs_top40"]:.1f}% 줄였지만, 두 목표 모두 지정 근거의 원문 전체 일치 성공은 0개였습니다. 이는 <b>답변 정답률이 0%라는 뜻이 아닙니다.</b> 일부 단어만 삭제돼도 원문 일치는 실패하므로, 남은 핵심 정보와 답변 품질은 구분해야 합니다.</p>')
 b+=section('compare','5. 논문의 장점을 우리 조건에서도 확인했나?',table(['확인하려는 내용','이번 결과와 판단'],[['입력을 줄였나?','확인함. 기본 방식도 실제 입력 토큰이 줄었음.'],['지정 근거 원문을 남겼나?','기본 방식에서 모든 근거 원문 보존은 0/24. 부분 토큰은 남았으나 원문 불일치가 발생함.'],['비슷한 입력량의 고정 방식보다 유리했나?','원문 보존 기준에서는 확인하지 못함. 의미 보존·답변 품질의 비교는 아직 미측정.'],['논문처럼 답변 F1이 높아졌나?','판단 불가. 이번에는 답변을 생성하지 않았음.']])+'<p>논문의 답변 F1과 이번 근거 원문 보존율은 다른 지표입니다. 압축 모델·데이터·실행 장비도 다릅니다. 따라서 원문 손상이 관찰됐다고 논문의 답변 성능 결과와 모순된다고 판단하지 않습니다.</p>')
 b+=section('change','6. 문서를 먼저 줄이면, 남긴 문서는 덜 훼손될까?', '<p>점검 질문에서 필요한 출처를 선택했어도 문서 내부의 토큰 삭제 때문에 지정 근거 원문이 끊어지는 경우를 관찰했습니다. 반대로 문서를 먼저 줄이면 중요한 다른 출처를 제외할 위험도 있습니다.</p>'+table(['관찰·가설','한 가지만 바꾼 내용'],[['기본','문서 선택 단계에서 목표 토큰의 약 2배까지 확보한 뒤 토큰 압축 · context_budget="*2"'],['수정','문서 선택 단계에서 목표 토큰 +100 정도까지 확보한 뒤 토큰 압축 · context_budget="+100"'],['예상되는 이득','문서 내부에서 덜 삭제해 남긴 근거의 원문 손상을 줄임'],['예상되는 손실','선택 단계에서 필요한 다른 문서가 제외될 수 있음'],['그대로 둔 것','모델·질문·검색 결과·점수 계산·목표 비율·토큰 삭제 규칙']])+'<p>문서 조각은 통째로 추가되므로 문서 선택 예산을 조금 넘을 수 있습니다. “+100”은 문서를 100개 고르거나 최종 입력을 100토큰으로 제한한다는 뜻이 아닙니다. 두 설정은 공식 코드의 파라미터를 이용한 비교이며 새 알고리즘을 개발한 것은 아닙니다.</p>')
 rows=[]
 for key,v in m.items():rows.append([labels[key],f'{v["coarse_documents"]:.2f} ({v["coarse_documents_min"]}~{v["coarse_documents_max"]})',num(v['prompt_tokens']),f'{v["successes"]}/{n} · {pct(v["all_gold_exact"])}',pct(v['mean_gold_exact_recall']),pct(v['gold_token_coverage'])])
 b+=section('results','7. 실제 결과: 입력·근거·시간을 함께 본다',table(['방법','문서 선택 수<br>평균 (범위)','실제 입력 토큰','모든 근거 원문 보존','평균 근거 원문 보존','근거 토큰 생존'],rows)+fig('loss_stages','같은 24질문에서 문서 선택과 토큰 삭제의 영향을 구분. “원문 불일치”를 오답으로 해석하지 않음.')+fig('counts','문서 선택 단계의 개수 분포. 이후에는 이 문서들 안에서도 토큰을 삭제함.'))
 changes=[]
 for rate in ['25','50']:
  d=s['paired_changes'][rate]
  def delta(key,scale=1,unit=''):
   x=d[key];lo,hi=x['paired_bootstrap95'];return f'{x["change"]*scale:+.2f}{unit} ({lo*scale:+.2f}~{hi*scale:+.2f})'
  changes.append([rate+'% 목표',delta('prompt_tokens',1,'토큰'),delta('all_gold_exact',100,'%p'),delta('mean_gold_exact_recall',100,'%p'),delta('gold_token_coverage',100,'%p'),delta('compression_seconds',1,'초')])
 b+=section('hypothesis','8. 예상한 변화가 확인됐나?',table(['수정 − 기본','입력량 변화','모든 근거 원문 보존','평균 근거 원문 보존','근거 토큰 생존','압축 시간'],changes)+'<p class="small">괄호는 질문을 유형별로 다시 뽑아 2,000번 계산한, 기본·수정 간 평균 차이의 95% 참고 구간입니다(대응 bootstrap). 질문 유형을 균등하게 뽑은 24개의 탐색적 결과이며, 전체 2,189질문의 자연스러운 유형 비중을 대표하지 않습니다. 구간은 학습 모델·다른 데이터·시스템 변동이나 같은 기사를 다룬 질문 간 의존성은 반영하지 않습니다. 성공이 0인 지표의 bootstrap 구간이 0으로 나와도 실제 성공 확률이 0임을 뜻하지 않습니다.</p>'+table(['방법','모든 근거 원문 보존','성공 비율의 95% 참고 구간 · Wilson'],[[labels[k],f'{v["successes"]}/{n}',f'{100*v["success_wilson95"][0]:.1f}~{100*v["success_wilson95"][1]:.1f}%'] for k,v in m.items()])+fig('time_coverage','점 하나는 질문 하나. 흰 선은 평균. 근거 토큰 생존과 CPU 처리 시간을 별도로 측정.')+table(['방법','압축 시간 평균','p95','최소~최대'],[[labels[k],f'{v["compression_seconds"]:.2f}초',f'{v["compression_seconds_p95"]:.2f}초',f'{v["compression_seconds_min"]:.2f}~{v["compression_seconds_max"]:.2f}초'] for k,v in m.items()])+'<p>두 방식 모두 후보 40개의 중요도 점수를 먼저 계산합니다. 수정 방식도 이 첫 단계의 계산을 생략하지 않습니다. 시간은 모델을 한 번 불러온 뒤 질문·설정당 1회 측정했습니다. 설정의 실행 순서를 질문별로 바꿨지만, 반복 측정에 따른 안정성 검증은 아직 하지 않았습니다. 전용 측정 서버가 아닌 작업용 Mac에서 실행한 예비 시간입니다. 고정 Top-k의 단순 목록 자르기 시간과 이 압축 시간을 같은 계산 작업으로 보지 않습니다. 고정 방식의 전체 입력 구성 시간과 생성 시간은 별도 미측정입니다.</p>')
 # An actual source-specific development case illustrates the mechanism; it is not part of held-out metrics.
 dev=[json.loads(l) for l in (EXP/'development/details.jsonl').read_text().splitlines()]
 a=next(x for x in dev if x['query_id']==179 and x['method']=='base50');c=next(x for x in dev if x['query_id']==179 and x['method']=='reduced50')
 example=None
 pairs=list(zip(a['details']['evidence'],c['details']['evidence']))
 pairs.sort(key=lambda pair:not any(ch.isdigit() for ch in pair[0]['fact']))
 for ea,ec in pairs:
  if not ea['exact_kept'] and ec['exact_kept'] and ea['matching_chunks'] and ec['matching_chunks']:
   aa=max(ea['matching_chunks'],key=lambda x:x['token_coverage']);cc=max(ec['matching_chunks'],key=lambda x:x['token_coverage'])
   example=dict(query_id=179,title=ea['title'],gold_fact=ea['fact'],baseline_output=a['details']['source_outputs'][str(aa['context_index'])],modified_output=c['details']['source_outputs'][str(cc['context_index'])],baseline_coverage=ea['token_coverage'],modified_coverage=ec['token_coverage']);break
 if example:
  (target/'example.json').write_text(json.dumps(example,ensure_ascii=False,indent=2))
  start=example['baseline_output'].find('met with Australia')
  end=example['baseline_output'].find('. Australia',start)
  baseline_excerpt='… '+example['baseline_output'][start:end+1]+' …' if start>=0 and end>start else example['baseline_output'][:180]+' …'
  modified_excerpt=E(example['gold_fact']).replace('162 runs','<mark>162 runs</mark>')
  assert example['gold_fact'] in example['modified_output']
  assert '162' not in example['baseline_output']
  b+=section('example','9. 실제로 어떤 단어가 남았나?',f'<p>점검용 질문 #179의 같은 근거 출처: <b>{E(example["title"])}</b>. 아래 지정 근거에는 경기 결과인 “162런 차이”가 들어 있습니다. 설명용 가상 문장이 아닌 실제 출력입니다. 이 질문은 평가 표본 24개에 포함되지 않습니다.</p><blockquote><b>데이터셋의 지정 근거 원문</b><p class="fact">{E(example["gold_fact"])}</p></blockquote><div class="grid"><div class="card"><h3>기본 방식의 해당 문서 출력</h3><p class="fact">{E(baseline_excerpt)}</p></div><div class="card"><h3>수정 방식의 해당 문서 출력</h3><p class="fact">{modified_excerpt}</p></div></div><p>기본 출력에서는 경기 결과인 “162 runs”가 사라졌고, 수정 출력에는 남았습니다. 위 출력은 해당 부분의 발췌입니다. <a href="자료/example.json">전체 압축 출력</a>에서 문맥을 확인할 수 있습니다. 개별 사례의 개선을 전체 질문의 성능 개선으로 일반화하지 않고, 평가 표본의 집계와 함께 판단합니다.</p>')
 # Complementary development example: coarse selection can exclude a source entirely.
 fail_a=next(x for x in dev if x['query_id']==922 and x['method']=='base50')
 fail_b=next(x for x in dev if x['query_id']==922 and x['method']=='reduced50')
 for ea,eb in zip(fail_a['details']['evidence'],fail_b['details']['evidence']):
  if ea['matching_chunks'] and not eb['matching_chunks']:
   b+=section('counterexample','반대 사례: 먼저 문서를 줄이다 출처를 놓쳤다',f'<p>점검용 질문 #922. 근거 출처 <b>{E(ea["title"])}</b>는 기본 방식의 문서 선택에는 들어 있었지만 수정 방식에서는 제외됐습니다.</p><blockquote><p class="fact">{E(ea["fact"])}</p></blockquote>'+table(['단계','기본 · 50% 목표','수정 · 50% 목표'],[['문서 선택 직후','해당 근거를 포함한 조각 선택','해당 근거 조각 제외'],['토큰 압축 이후 해당 근거 토큰 생존',pct(ea['token_coverage']),pct(eb['token_coverage'])]])+'<p>기본 방식도 토큰 삭제 후에는 이 근거 원문 전체를 보존하지 못했습니다. 수정 방식은 문서 선택 단계에서 출처 자체를 놓쳐, 이후 압축을 약하게 하더라도 복구할 수 없었습니다.</p>')
   break
 controls={5,10,20,40}
 for x in s['controls'].values():controls.update(v for v in x.values() if v is not None)
 fixedrows=[]
 for k in sorted(controls):
  v=f[str(k)];fixedrows.append([f'고정 Top-{k}',num(v['prompt_tokens']),f'{v["successes"]}/{n} · {pct(v["all_gold_exact"])}',pct(v['mean_gold_exact_recall']),pct(1-v['prompt_tokens']/f['40']['prompt_tokens']),'미측정'])
 for k,v in m.items():fixedrows.append([labels[k],num(v['prompt_tokens']),f'{v["successes"]}/{n} · {pct(v["all_gold_exact"])}',pct(v['mean_gold_exact_recall']),pct(v['token_saving_vs_top40']),f'{v["compression_seconds"]:.2f} / {v["compression_seconds_p95"]:.2f}'])
 b+=section('tradeoff','10. 비슷한 입력량의 고정 방식보다 유리한가?',fig('tradeoff','고정 Top-1~40과 압축 방법의 실제 입력량·근거 원문 보존 비교. 모든 수치는 같은 24질문 기준.')+table(['방법','입력 토큰','모든 근거 원문 보존','평균 근거 원문 보존','Top-40 대비 토큰 절감','압축 시간 평균 / p95 (초)'],fixedrows)+table(['압축 방식','비슷한 실제 토큰의 고정 k','문서 선택 평균에 대응하는 고정 k'],[[labels[k],f'Top-{v["token_below"]} ~ Top-{v["token_above"]}',f'Top-{v["coarse_count_floor"]} / {v["coarse_count_ceil"]} (반올림 {v["coarse_count_nearest"]})'] for k,v in s['controls'].items()])+'<p>토큰 압축에서는 선택한 문서 수가 같아도 최종 입력량은 다릅니다. 같은 개수 비교는 선택 범위를, 비슷한 토큰 비교는 실제 입력 부담을 설명합니다. 원문 일치 기준은 토큰 삭제에 특히 엄격하므로 답변 품질의 우열은 이 표만으로 결론 내리지 않습니다.</p>')
 top40rows=[]
 for key in ['base25','reduced25','base50','reduced50']:
  v=m[key];top40rows.append([labels[key],pct(v['token_saving_vs_top40']),f'{v["successes"]}/{f["40"]["successes"]} · {pct(v["success_retained_vs_top40"])}',f'{100*(f["40"]["all_gold_exact"]-v["all_gold_exact"]):.2f}%p'])
 b+=section('top40-tradeoff','전체 입력 대비 무엇을 아끼고, 무엇을 잃었나?',table(['방법','Top-40 대비 토큰 절감','Top-40 성공 질문 중 유지','모든 근거 원문 보존율 하락'],top40rows)+'<p>Top-40에서 이미 모든 근거가 있던 11질문을 기준으로 유지율을 계산했습니다. 나머지 13질문은 검색 때부터 지정 근거가 부족했습니다. 이 유지율도 답변 성공률이 아닙니다.</p><p>시간은 같은 24질문에서 측정한 압축 연산의 평균과 p95입니다. 모델 로딩·검색·답변 생성은 제외했고, 고정 Top-k의 대응 처리 시간은 미측정입니다. 기존 기법의 1스레드 반복 측정값과 이번 4스레드 단회 측정값을 합쳐 속도 순위를 매기지 않습니다.</p>')
 comparison_rows=[]
 for key in ['reduced25','reduced50']:
  v=m[key];near=s['controls'][key]['token_below'];fv=f[str(near)]
  comparison_rows.append([labels[key],num(v['prompt_tokens']),f'{v["successes"]}/{n}',f'Top-{near}',num(fv['prompt_tokens']),f'{fv["successes"]}/{n}'])
 b+=section('judgment','같은 입력 부담에서의 판단',table(['수정 방식','입력 토큰','모든 근거 원문 보존','고정 비교','입력 토큰','모든 근거 원문 보존'],comparison_rows)+'<div class="box"><b>현재 원문 보존 기준에서는 고정 개수 방식을 대체할 이득을 확인하지 못했습니다.</b><p>두 수정 설정 모두, 조금 더 적은 입력을 쓰는 고정 Top-k보다 모든 지정 근거 원문을 남긴 질문이 적었습니다. 여기에 CPU 압축 계산도 추가됩니다. 다만 토큰 삭제 후 의미가 유지됐는지와 실제 답변 성능은 별도 평가가 필요합니다.</p></div>')
 # Concrete verdict is generated from the measured pairwise results, without choosing a winner after evaluation.
 verdict=[]
 for rate in ['25','50']:
  d=s['paired_changes'][rate];a=m['base'+rate];c=m['reduced'+rate]
  verdict.append(f'<p><b>{rate}% 목표:</b> 평균 근거 원문 보존은 {pct(a["mean_gold_exact_recall"])}에서 {pct(c["mean_gold_exact_recall"])}로 늘었고, 모든 근거를 남긴 질문은 {a["successes"]}개에서 {c["successes"]}개로 바뀌었습니다. 입력은 평균 {abs(d["prompt_tokens"]["change"]):.0f}토큰, 압축 시간은 {abs(d["compression_seconds"]["change"]):.2f}초 줄었습니다.</p>')
 verdict.append('<p>문서 내부의 원문 손상을 줄이려던 예상은 관찰됐습니다. 그러나 질문에 필요한 근거를 전부 남기는 결과는 아직 약합니다. 25% 목표에서는 성공 질문이 늘지 않았고, 50% 목표에서도 늘어난 질문은 2개로 작은 표본의 변동을 배제하기 어렵습니다.</p>')
 b+=section('next','11. 우리 프로젝트에는 무엇을 가져올까?',''.join(verdict)+'<div class="box"><b>검토할 설계: 문서 선택과 문서 내부 압축을 분리해 조절</b><p>같은 출력 목표라도 문서를 넓게 유지하며 많이 자르는 방식과, 문서를 먼저 줄이고 적게 자르는 방식은 서로 다른 근거 손실을 만듭니다. 이 두 단계의 예산을 따로 관리하는 구조를 검토할 수 있습니다.</p></div><p><b>바로 적용하기에는 남은 확인이 있습니다.</b> 중요한 문서를 다시 배치한 효과와, 고유명사·날짜·수치가 부분적으로 삭제돼도 생성 모델이 올바르게 답하는지, CPU 압축 시간이 답변 생성 절감 시간보다 작은지 아직 알 수 없습니다.</p><p>현재 CPU 조건의 압축에는 질문당 수십 초가 필요하므로, 실시간 서비스 도입 전에 지연 시간 검증이 필요합니다. 현재 단계에서는 답변 평가 후보로 남기고 서비스 적용 확정은 보류합니다.</p><p>다음 검증은 동일 질문에 같은 생성 모델을 붙여 고정 Top-k와 압축 전후의 답변 EM/F1·전체 시간을 비교하는 것입니다. 이번 점검 질문과 평가 질문으로 새 규칙을 만든다면, 새 질문에서 다시 검증해야 합니다. 이번 실행은 LongLLMLingua의 소규모 적용·수정 비교 단계까지 다룹니다.</p>')
 b+=section('scope-status','실행 범위와 남은 검증',table(['구분','확인된 범위'],[['이번에 완료한 과정','공식 코드·모델 확인 → 기본 출력 대조 → 별도 점검 질문의 손상 관찰 → context_budget 한 가지만 수정 → 같은 24질문 비교 → 실제 사례·비용 절충·적용 방향 정리'],['기존 공통 계산과 대조','고정 Top-1~40 × 24질문 = 960결과에서 입력 토큰·모든 근거 보존·평균 근거 보존이 기존 CAR 원자료와 일치'],['방법 특성에 맞춘 부분','문서 안의 토큰이 삭제되므로 원래 토큰 위치로 출처를 추적. 완전한 원문 보존과 부분 토큰 생존을 구분'],['아직 같은 범위가 아닌 부분','기존 2,189질문 전체 대신 24질문. 기존 32질문 × 3회·1스레드 시간 측정 대신 24질문 × 1회·4스레드'],['후속 검증','전체 질문 확장, 공통 장비·스레드·반복 조건의 시간 측정, 동일 생성 모델을 이용한 답변 EM/F1·전체 시간 평가']])+'<p>소규모 수정 비교는 완료했지만, 기존 세 기법과 같은 규모의 검증을 마쳤다는 뜻은 아닙니다. 전체 평가에서는 현재 조건을 유지하고, 새 규칙을 만들 경우 별도 개발·평가 질문을 구분해야 합니다.</p>')
 b+=section('sources','출처·원자료·재현 정보','<p><a href="https://aclanthology.org/2024.acl-long.91/">LongLLMLingua 논문</a> · <a href="https://github.com/microsoft/LLMLingua/tree/5a4c78ae18ab17a98cf997e8259354e546081d64">공식 코드 고정 버전</a> · <a href="https://github.com/microsoft/LLMLingua/blob/5a4c78ae18ab17a98cf997e8259354e546081d64/DOCUMENT.md">공식 실행 문서</a> · <a href="https://huggingface.co/openai-community/gpt2">GPT-2 모델</a></p><p><a href="자료/protocol.json">실행 전 고정 기준</a> · <a href="자료/per_query.csv">질문별 결과</a> · <a href="자료/details.jsonl">압축 출력·근거 추적</a> · <a href="자료/RUNBOOK.txt">재실행 방법</a> · <a href="자료/summary.json">집계·비교 구간</a> · <a href="자료/validation.json">검증 기록</a> · <a href="자료/consistency_audit.json">공통 기준·원자료 대조</a> · <a href="자료/metric_checks.json">근거 집계 점검</a> · <a href="자료/fixed_topk.json">고정 개수별 원자료</a> · <a href="자료/manifest.json">실행 환경</a> · <a href="자료/artifact_hashes.json">모델·코드 파일 해시</a> · <a href="자료/requirements.lock.txt">라이브러리 버전</a> · <a href="자료/trace_audit.json">기본 출력 대조</a> · <a href="자료/variant_audit.json">수정 출력 대조</a></p>')
 page('LongLLMLingua',b)
def overview(complete):
 b='<div class="eyebrow">졸업프로젝트 · 2026.10.15</div><h1>RAG 기법별 실험 현황</h1><p class="lead">필요한 근거를 남기면서 입력과 계산을 줄일 수 있는가?</p><nav><a href="공통기준/index.html">공통 기준</a><a href="../../output/2026-10-07/종합비교/index.html">기존 4편의 비교 현황</a></nav><div class="grid">'
 items=[('CAR','../../2026-10-07/CAR/index.html','군집 경계로 문서 수 선택','기존 공통 평가·수정 비교'),('TAA-k','../../2026-10-07/TAA-k/index.html','검색 점수 분포로 절단점 선택','기존 공통 평가·수정 비교'),('RECOMP','../../2026-10-07/RECOMP/index.html','문서에서 필요한 문장 추출','기존 공통 평가·수정 비교'),('Adaptive-RAG','../../2026-10-07/Adaptive-RAG/index.html','질문별 검색·답변 경로 선택','공개 답변 기록 기반 평가'),('DPS','DPS/index.html','학습 모델이 남길 문서 번호 선택','공식 실행 절차 확인 전 재현 보류'),('LongLLMLingua','LongLLMLingua/index.html','문서 선택 후 내부 토큰까지 압축','CPU 24질문 · 기본·수정 비교 완료' if complete else 'CPU 소규모 평가 실행 중')]
 for name,url,desc,status in items:
  # Overview is one directory shallower than method pages.
  if url.startswith('../../2026-10-07/'):url='../2026-10-07/'+url.split('../../2026-10-07/')[1]
  b+=f'<div class="card"><a class="title" href="{url}">{name}</a><p>{desc}</p><span class="status">{status}</span></div>'
 b+='</div><section><h2>비교 범위</h2><p>기존 네 기법과 LongLLMLingua의 표본·평가 단계가 모두 같지는 않습니다. LongLLMLingua의 24질문 결과를 기존 2,189질문 평균과 직접 순위 비교하지 않습니다. DPS의 성능 수치는 재현 보류로 비워 둡니다.</p></section>'
 b=b.replace('../../output/2026-10-07/','../2026-10-07/')
 page('연구 진행 현황',b,True)
if __name__=='__main__':
 common();dps();ready=(EXP/'evaluation/validation.json').exists()
 if ready:long_report()
 else:page('LongLLMLingua','<div class="eyebrow">2026.10.15 · 실행 중</div><h1>LongLLMLingua CPU 평가</h1><p>공식 코드의 기본·수정 출력 대조를 통과했습니다. 사전 고정한 24질문에 4개 설정을 적용하고 있으며, 최종 비교 수치는 실행·검증 완료 후 확정합니다.</p><p><a href="../공통기준/index.html">평가 기준</a></p>')
 overview(ready)
