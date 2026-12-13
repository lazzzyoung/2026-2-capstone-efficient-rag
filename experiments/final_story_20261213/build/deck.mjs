import fs from 'node:fs/promises';
import path from 'node:path';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const BUILD=path.dirname(new URL(import.meta.url).pathname);
const ROOT=path.resolve(BUILD,'../../..');
const OUT=path.join(ROOT,'output/2026-12-13/최종발표');
const D=JSON.parse(await fs.readFile(path.join(BUILD,'data.json'),'utf8'));
const I=JSON.parse(await fs.readFile(path.join(BUILD,'intermediate_data.json'),'utf8'));
const P=Presentation.create({slideSize:{width:1280,height:720}});
const C={bg:'#172226',text:'#F2F6F5',muted:'#BAC9CE',mint:'#65DAC2',orange:'#FFAE79',purple:'#B6A2EF',line:'#41565D'};
const FONT='Pretendard';P.theme.defaultFont=FONT;const slides=[];const tableOwners=[],chartOwners=[];
function tx(s,text,x,y,w,h,size=26,color=C.text,bold=false){
 const z=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
 z.text=text;z.text.style={typeface:FONT,fontSize:size,color,bold};return z;
}
function newSlide(title,tag,source,script){
 const s=P.slides.add();s.background.fill=C.bg;
 tx(s,tag,64,32,1110,30,18,C.mint);tx(s,title,64,79,1152,90,44,C.text,true);
 tx(s,source,64,669,1105,32,13,C.muted);tx(s,String(slides.length+1).padStart(2,'0'),1190,666,40,34,18,C.muted);
 s.speakerNotes.text='근거: '+source;slides.push({title,tag,source,script});return s;
}
function take(s,t,color=C.mint){tx(s,t,64,598,1152,62,27,color,true);}
function text(s,t,y=188,size=29,h=260){tx(s,t,68,y,1144,h,size);}
function table(s,headers,rows,widths,{top=180,row=57,size=25,highlight=[]}={}){
 const vals=[headers,...rows];const tb=s.tables.add({rows:vals.length,columns:headers.length,left:64,top,width:1152,height:vals.length*row,columnWidths:widths,values:vals});
 tb.borders.assign({fill:C.line,width:.8,style:'solid'});
 tb.cells.block({row:0,column:0,rowCount:vals.length,columnCount:headers.length}).assign({fill:C.bg,textStyle:{typeface:FONT,fontSize:size,color:C.text},margins:{left:12,right:10,top:5,bottom:4},anchor:'center'});
 for(let i=0;i<vals.length;i++)tb.rows[i].height=row;
 for(let j=0;j<headers.length;j++){tb.getCell(0,j).text.style={typeface:FONT,fontSize:size,bold:true,color:C.mint};}
 for(const [r,col] of highlight)tb.getCell(r,col).text.style={typeface:FONT,fontSize:size,bold:true,color:C.orange};
 tableOwners.push(slides.length);return tb;
}
function bars(s,categories,series,{top=177,height=390,max=100,label='EM 정답률 (%)',font=23}={}){
 const chart=s.charts.add('bar',{position:{left:64,top,width:1152,height},categories,series:series.map((x,i)=>({name:x[0],values:x[1],fill:[C.muted,C.mint,C.orange,C.purple][i]})),barOptions:{direction:'column',grouping:'clustered',gapWidth:90},hasLegend:series.length>1,
  legend:{position:'bottom',textStyle:{typeface:FONT,fontSize:font,fill:C.text}},chartFill:C.bg,plotAreaFill:C.bg,chartLine:{fill:'none',width:0},plotAreaLine:{fill:'none',width:0},
  xAxis:{textStyle:{typeface:FONT,fontSize:font,fill:C.text},line:{fill:C.line,width:1}},
  yAxis:{min:0,max,majorUnit:max/5,title:{text:label,textStyle:{typeface:FONT,fontSize:20,fill:C.muted}},textStyle:{typeface:FONT,fontSize:20,fill:C.muted},numberFormatCode:'0',majorGridlines:{fill:C.line,width:.5}},
  dataLabels:{showValue:true,position:'outEnd',numberFormatCode:series.some(x=>x[1].some(v=>v%1))?'0.0':'0',textStyle:{typeface:FONT,fontSize:font,fill:C.text,bold:true}}});chartOwners.push(slides.length);return chart;
}
const nameOf=m=>{const k=m.split(':')[0];return k==='recomp'?'RECOMP':k==='long'?'LongLLMLingua':k.replace('top','Top-');};
const f=n=>Number(n).toFixed(2);const num=n=>Math.round(n).toLocaleString('en-US');
const A=D.a.methods,B=D.b.methods,Q=D.c.methods;

const STORY=JSON.parse(await fs.readFile(path.join(BUILD,'story.json'),'utf8'));
const colors=[C.muted,C.mint,C.orange,C.purple];
for (let i=0;i<STORY.length;i++) {
 const v=STORY[i];
 const phase=v.kind==='cover'?'졸업프로젝트 최종 발표':i<3?'연구 동기':i<7?'관련 연구와 실행 범위':i<9?'실험 기준':i<21?'가설과 중간 실험':i<33?'답변 생성 개선과 검증':i===33?'실제 실행 기록 시연':'결론';
 const s=newSlide(['cover','closing'].includes(v.kind)?'':v.title,phase,v.source,v.script);
 if(v.kind==='cover'){
  tx(s,v.title,64,178,1152,200,64,C.text,true);
  tx(s,v.body,68,442,1100,95,29,C.muted);
  continue;
 }
 if(v.kind==='closing'){
  tx(s,'감사합니다',68,250,1100,100,64,C.mint,true);
  tx(s,v.body,68,420,1000,50,28,C.muted);continue;
 }
 tx(s,v.body,68,177,1144,100,29,C.text);
 if(v.kind==='statement')continue;
 if(v.kind==='contrast'){
  for(const [j,pair] of [v.left,v.right].entries()){
   const x=72+j*590;
   tx(s,pair[0],x,334,540,54,29,C.muted);
   tx(s,pair[1],x,409,540,170,pair[1].length>30?39:47,j?C.mint:C.orange,true);
  }
 }
 if(v.kind==='terms'||v.kind==='numbers'){
  const w=1152/v.items.length;
  for(const [j,item] of v.items.entries()){
   const x=68+j*w;
   tx(s,item[0],x,345,w-28,128,v.kind==='numbers'?52:38,j%2?C.mint:C.orange,true);
   tx(s,item[1],x,491,w-28,104,27,C.muted);
  }
 }
 if(v.kind==='flow'){
  if(v.items[0]==='질문 분류'){
   tx(s,'질문 분류',68,320,1100,66,42,C.mint,true);
   v.items.slice(1).forEach((t,j)=>{tx(s,String(j+1).padStart(2,'0'),68+j*385,444,300,46,24,C.muted);tx(s,t,68+j*385,505,345,90,38,C.text,true);});
  }else{
   const w=1152/v.items.length;
   v.items.forEach((t,j)=>{tx(s,String(j+1).padStart(2,'0'),68+j*w,350,w-25,70,50,C.mint,true);tx(s,t,68+j*w,457,w-25,120,33,C.text,true);});
  }
 }
 if(v.kind==='chart'){
  const isLine=v.chartType==='line';
  const type=isLine?'line':'bar';
  const series=v.series.map(([name,vals],j)=>({name,values:vals.map(x=>Number(x.toFixed(4))),...(isLine?{line:{fill:colors[j%4],width:3}}:{fill:v.series.length===1?C.mint:colors[j%4]})}));
  if(v.series.length===1)tx(s,v.series[0][0],68,278,1100,28,18,C.mint);
  const chart=s.charts.add(type,{position:{left:64,top:v.series.length===1?308:281,width:1152,height:v.series.length===1?338:365},categories:v.categories,series,
   ...(isLine?{lineOptions:{smooth:false,grouping:'standard'}}:{barOptions:{direction:'column',grouping:'clustered',gapWidth:115}}),
   hasLegend:v.series.length>1,legend:{position:'bottom',textStyle:{typeface:FONT,fontSize:22,fill:C.text}},
   chartFill:C.bg,plotAreaFill:C.bg,chartLine:{fill:'none',width:0},plotAreaLine:{fill:'none',width:0},
   xAxis:{textStyle:{typeface:FONT,fontSize:23,fill:C.text},line:{fill:C.line,width:1}},
   yAxis:{min:0,max:v.maximum,majorUnit:v.maximum===24?6:v.maximum===61?10:v.maximum/5,title:{text:v.unit,textStyle:{typeface:FONT,fontSize:19,fill:C.muted}},textStyle:{typeface:FONT,fontSize:20,fill:C.muted},numberFormatCode:'0',majorGridlines:{fill:C.line,width:.5}},
   dataLabels:{showValue:!isLine,position:'outEnd',numberFormatCode:v.decimals===2?'0.00':v.decimals===1?'0.0':'0',textStyle:{typeface:FONT,fontSize:24,fill:C.text,bold:true}}
  });chartOwners.push(slides.length);
 }
}
const MAIN_COUNT=slides.length;

// Appendix evidence remains audience-facing; narration is kept in a separate text file.
{
const s=newSlide('평가 범위와 구현 출처','부록 A','자료: 각 실험 protocol.json. 근거 보존과 실제 답변 정확도를 구분.','');
table(s,['방법','실행 범위','재현 구분'],[['CAR','공통 Top-40의 문서 수 선택','논문 기반 독립 구현'],['TAA-k','공통 Top-40의 절단점 선택','공식 선택 코드와 검사 범위 수정'],['RECOMP','공식 추출 인코더로 문장 점수 계산','로컬 선택 및 동일 기사 중복 제거'],['LongLLMLingua','공식 압축 알고리즘','GPT-2 CPU 대체 모델, 원 논문 모델과 다름'],['Adaptive-RAG','저자의 공개 답변과 경로 결과 재평가','공통 MultiHop-RAG 신규 생성과 별도'],['DPS','문헌 검토','필요한 학습 모델 확보 불가로 재현 보류']],[230,450,472],{row:55,size:23});take(s,'여섯 논문을 동일 환경에서 모두 끝까지 재현했다고 주장하지 않음');}

{
const s=newSlide('평가 A의 전체 고정 기준선과 생성 설정','부록 C / 정확도 200개, 시간 공통 194개','자료: citation_ablation evaluation. 시간은 입력 구성과 로딩 및 생성, 검색 제외.','');
const names={top5:'Top-5',top10:'Top-10',top11:'Top-11',top12:'Top-12',top13:'Top-13',top14:'Top-14',top20:'Top-20',top40:'Top-40',task_json10:'조건 확인 JSON',citation10:'근거 번호',citation_meta10:'기사 정보 추가'};
table(s,['설정','EM (%)','입력 토큰','실제 출력','평균 초','p95 초'],Object.keys(names).map(m=>[names[m],f(A[m].em*100),f(A[m].input_tokens),f(A[m].output_tokens),f(A[m].total_seconds),f(A[m].total_seconds_p95)]),[300,145,190,170,170,177],{top:165,row:35,size:20});}
function qualityAppendix(mode,label){
const s=newSlide('평가 C: '+label,'부록 / 질문별 대응 비교','자료: generation_transfer test. 시간 공통 97개. 모든 근거와 평균 근거는 원문 지정 근거 기준.','');
const keys=mode==='direct'?['top5:direct','top10:direct','top18:direct','top19:direct','top20:direct','top40:direct','recomp:direct','long:direct']:['top10:'+mode,'top18:'+mode,'top19:'+mode,'top20:'+mode,'recomp:'+mode,'long:'+mode];
table(s,['입력','EM %','F1 %','입력 토큰','모든 근거 %','평균 근거 %','평균 초','p95 초'],keys.map(m=>{const v=Q[m];return [nameOf(m),f(v.em*100),f(v.f1*100),f(v.input_tokens),f(v.all_evidence*100),f(v.fact_recall*100),f(v.total_seconds),f(v.total_seconds_p95)];}),[205,110,110,170,150,150,125,132],{row:mode==='direct'?45:59,size:20});if(mode==='direct')tx(s,'Top-40 대비 입력 절감: RECOMP 50.0%, LongLLMLingua 54.5%\n모든 근거 보존 감소: 각각 19%p, 25%p. 답변 정확도와 별도',64,598,1152,62,23,C.muted);else take(s,'비슷한 입력 토큰 수의 고정 Top-18과 Top-19를 함께 비교',C.muted);
}
qualityAppendix('direct','기존 답변');qualityAppendix('short','조건 확인 JSON과 번호');qualityAppendix('evidence','답변과 근거 번호');
{
const s=newSlide('추가 처리 시간과 측정 경계','부록 / 평가 C 공통 97질문','자료: generation_transfer summary. 로딩과 관찰용 실행의 분리 경계는 protocol.json.','');
table(s,['입력과 생성 설정','선택 평균 / p95 초','입력 준비 평균 / p95 초'],['top10:short','recomp:short','long:short','top20:short'].map(m=>[nameOf(m),`${Number(Q[m].selector_seconds).toFixed(3)} / ${Number(Q[m].selector_seconds_p95).toFixed(3)}`,`${Number(Q[m].prep_seconds).toFixed(3)} / ${Number(Q[m].prep_seconds_p95).toFixed(3)}`]),[480,310,362],{row:61,size:24});
text(s,'입력 준비에는 선택 또는 압축과 입력 구성 포함\n생성 모델 로딩은 생성 시간에 포함\n최초 검색, 오프라인 문장 벡터화, 압축기 초기 로딩은 별도',520,23,100);}
{
const s=newSlide('효과의 불확실성과 문장 번호 점검','부록 / 평가 C 100질문','자료: generation_transfer paired. 유형별 대응 bootstrap 4,000회와 McNemar 검정, 6비교 Holm 보정.','');
table(s,['비교','EM 차이 %p','95% 구간 %p','개선 / 악화'],[['RECOMP JSON - 기존','+26','17 ~ 35','27 / 1'],['LongLLMLingua JSON - 기존','+23','15 ~ 31','25 / 2'],['Top-10 번호 있음 - 번호 없음','-7','-14 ~ 0','4 / 11'],['Top-10 번호 있는 JSON 상한64 - 640','0','0 ~ 0','0 / 0']],[590,170,210,182],{row:67,size:24});text(s,'존재하지 않는 근거 번호를 출력한 질문\nTop-10 6개, RECOMP 6개, LongLLMLingua 2개\n번호의 존재 여부만 검사한 값이며 의미적 근거 정확도는 별도',532,24,100);}
{
const s=newSlide('재현 설정과 남은 검증 범위','부록 / 실행 명세','자료: generation_transfer/protocol.json, final_validation/method_specification.json 및 frozen_manifest.json.','');
table(s,['항목','설정'],[['생성 모델','로컬 Ollama Llama 3.2 3B, Q4_K_M'],['생성 조건','temperature 0, seed 20261029, num_ctx 16384'],['기존 답변','문자열, 출력 상한64'],['수정 답변','answer JSON 또는 answer/evidence/missing JSON, 상한640'],['문서와 번호','실제로 전달한 텍스트에 부여. 압축문 번호는 원문 번호가 아님'],['평가와 실패 처리','answer의 EM/F1. 잘림과 형식 오류는 실패, 정답 기준 재시도 없음']],[320,832],{row:55,size:23});take(s,'코드, 질문 목록, 요청 해시와 원시 출력으로 재현 가능. 다른 환경 일반화는 후속 검증');}

{
const s=newSlide('조건 확인을 구현한 처리 절차','부록 / 수정 방법의 명세','자료: final_validation/method_specification.json. 아래는 코드와 프롬프트의 절차를 한국어로 요약.','');
table(s,['구분','실제 수행 내용'],[['입력 구성 코드','검색 결과와 순서를 고정하고 선택한 설정에 따라 문장 번호 부여'],['프롬프트 지시','질문이 요구한 대상, 출처, 날짜와 관계를 확인하도록 지시'],['답변 판단 지시','지원되는 Yes/No는 답하고, 요구하지 않은 조건은 추가하지 않도록 지시'],['출력 제약','JSON 스키마를 적용해 answer 또는 answer/evidence/missing 출력'],['평가 코드','answer 값을 추출해 EM/F1 계산. 근거 번호 존재 여부를 별도 점검']],[230,922],{row:65,size:24});
take(s,'의미 판단은 생성 모델이 수행. 프로그램이 조건 충족을 보증하는 규칙은 아님');}
{
const s=newSlide('입력 토큰이 늘어난 이유','부록 / 평가 A 200질문의 구성요소별 평균','자료: generation_factors/results/token_components.json. API 집계 입력과 토크나이저 구성요소의 차이를 대조.','');
const t=JSON.parse(await fs.readFile(path.join(BUILD,'token_components.json'),'utf8'));const mm=['top10','task_json10','citation10','citation_meta10'];
table(s,['입력 구성요소','기존','조건 JSON','근거 번호','기사 정보'],[['본문',...mm.map(m=>f(t[m].body))],['질문, 제목, 문서 표시',...mm.map(m=>f(t[m].question_and_separator+t[m].document_labels_and_titles+t[m].wrapper_and_bos))],['지시와 답변 유도',...mm.map(m=>f(t[m].instruction_and_answer_cue_delta))],['문장 번호 추가',...mm.map(m=>f(t[m].sentence_number_delta))],['출처와 발행 시각',...mm.map(m=>f(t[m].metadata_delta))],['API 입력 합계',...mm.map(m=>f(A[m].input_tokens))],['실제 출력 토큰',...mm.map(m=>f(A[m].output_tokens))]],[360,198,198,198,198],{row:49,size:22,highlight:[[4,3],[5,4],[7,3]]});
take(s,'본문은 동일. 근거 방식은 번호 약 580토큰과 긴 출력으로 추가 비용 발생');}
{
const s=newSlide('고정 Top-k의 전체 근거 보존 추세','부록 / 평가 C 100질문, k=1~40','자료: generation_transfer/results/test_trend.json. 원문 지정 근거 기준이며 답변 정답률 곡선이 아님.','');
const ks=Array.from({length:40},(_,i)=>i+1);const avg=(k,key)=>{const a=D.trend.map(q=>q.rows.find(r=>r.k===k&&r.mode==='direct'));return a.reduce((v,r)=>v+r[key],0)/a.length;};
const categories=ks.map(String);
const ch=s.charts.add('line',{lineOptions:{smooth:false,grouping:'standard'},position:{left:64,top:180,width:1152,height:390},categories,series:[{name:'모든 지정 근거 보존 (%)',values:ks.map(k=>Number((avg(k,'all_evidence')*100).toFixed(4))),line:{fill:C.mint,width:3}},{name:'평균 지정 근거 보존 (%)',values:ks.map(k=>Number((avg(k,'fact_recall')*100).toFixed(4))),line:{fill:C.orange,width:3}}],hasLegend:true,legend:{position:'bottom',textStyle:{typeface:FONT,fontSize:22,fill:C.text}},chartFill:C.bg,plotAreaFill:C.bg,chartLine:{fill:'none'},xAxis:{title:'고정 문서 수 k',textStyle:{typeface:FONT,fontSize:19,fill:C.text}},yAxis:{min:0,max:100,majorUnit:20,numberFormatCode:'0',textStyle:{typeface:FONT,fontSize:19,fill:C.text},majorGridlines:{fill:C.line,width:.5}},dataLabels:{showValue:false}});chartOwners.push(slides.length);
take(s,'Top-10: 모든 근거 15%, 평균 43.58% / Top-40: 43%, 69.50%');}

{
const s=newSlide('초기 실험의 고정 문서 수 기준선','부록 / 공통 2,189질문의 근거 보존','자료: recomp_study fixed_document_controls, car_study fixed_frontier, taak_study fixed_reference. 근거 보존은 답변 정확도와 별도.','');
const r=[...I.recomp_budget.fixed_document_controls,...['lower','upper'].map(k=>D.car.fixed_frontier[k]),D.taak.fixed_reference.upper].sort((a,b)=>a.k-b.k);
table(s,['고정 문서 수','평균 입력 토큰','모든 근거 보존 %','평균 근거 보존 %'],r.map(v=>['Top-'+v.k,f(v.prompt_tokens),f(v.all_evidence*100),f(v.fact_recall*100)]),[270,280,300,302],{top:184,row:48,size:24});
take(s,'CAR 정규화는 Top-15~16, TAA-k 확대와 RECOMP 108문장은 Top-20~21과 대조');}
{
const s=newSlide('초기 선택 방법의 품질과 처리 부담','부록 / 근거 보존 2,189질문, 시간은 각 방법의 측정 범위','자료: car_study, taak_study, recomp_count_study/timing.json. 최초 검색, 오프라인 문장 벡터화와 답변 생성은 미포함.','');
const rr=[['CAR 기본',D.car.methods.car_raw],['CAR 정규화',D.car.methods.car_normalized],['TAA-k 기본',D.taak.methods.taak_official],['TAA-k 범위 확대',D.taak.methods.taak_wide],...['raw_s108','dedup_s108'].map((k,n)=>[n?'RECOMP 108, 제거':'RECOMP 108, 허용',{...I.recomp_count.methods[k],timing_mean_ms:I.recomp_timing.summary[k].mean_ms,timing_p95_ms:I.recomp_timing.summary[k].p95_ms}])];
table(s,['방식','입력 토큰','모든 근거 %','평균 근거 %','선택 평균 ms','선택 p95 ms'],rr.map(([n,v])=>[n,f(v.prompt_tokens),f(v.all_evidence*100),f(v.fact_recall*100),f(v.timing_mean_ms),f(v.timing_p95_ms)]),[300,175,170,170,170,167],{top:180,row:51,size:22});
text(s,'Top-40 대비 입력 절감 / 모든 근거 보존 감소: CAR 정규화 59.8% / 20.42%p,\nTAA-k 확대 49.5% / 15.58%p, RECOMP 제거 49.6% / 18.27%p\nRECOMP 시간은 캐시 벡터를 사용한 공통 32질문 반복 측정. 방법 간 시간의 직접 순위화는 제한.',554,21,102);}
{
const s=newSlide('LongLLMLingua의 비슷한 입력량 기준선','부록 / 공통 24질문의 원문 근거 보존','자료: longllmlingua_study/evaluation/summary.json. 원문 완전 일치 기준. 요약 의미 보존이나 답변 정확도를 의미하지 않음.','');
const r=[...['5','10','18','19','20','21','22','40'].map(k=>['Top-'+k,I.long.fixed[k]]),['기본 50%',I.long.methods.base50],['문서 예산 축소 50%',I.long.methods.reduced50]];
table(s,['설정','입력 토큰','모든 근거 %','평균 근거 %','압축 평균/p95 초'],r.map(([n,v])=>[n,f(v.prompt_tokens),f(v.all_gold_exact*100),f(v.mean_gold_exact_recall*100),v.compression_seconds==null?'압축 없음':f(v.compression_seconds)+' / '+f(v.compression_seconds_p95)]),[310,200,180,180,282],{top:179,row:37,size:19});
text(s,'수정 설정: 입력 토큰은 Top-18~19 사이, 압축 전 선택 문서 수는 평균 21.33개(21~22).\nTop-40 대비 입력 54.5% 절감, 모든 근거 원문 보존 37.50%p 감소. 답변 효과는 별도 생성 평가.',606,20,55);}
{
const s=newSlide('초기 24질문에서 누적 200질문까지','부록 B','자료: answer_eval200/cohort_report. 동일 기법의 서로 다른 질문 집단 평가이며 알고리즘 개선 실험이 아님.','');
const cc=D.cohorts.summaries;
table(s,['방법','최초 24','누적 100','신규 100','누적 200'],[['top20','Top-20'],['top40','Top-40'],['taak_wide','TAA-k'],['recomp_dedup5746','RECOMP'],['long_reduced50','LongLLMLingua']].map(([k,n])=>[n,...['최초24','누적100','신규100','누적200'].map(g=>`${cc[g][k].correct}/${cc[g][k].n} (${(cc[g][k].em*100).toFixed(1)}%)`)]),[255,200,230,230,237],{row:64,size:24});take(s,'기법별 상승 폭은 새 질문 집단에서 그대로 반복되지 않았음');}
{
const s=newSlide('실제 사례: 핵심 문장이 2번째에서 31번째로 이동','부록 / 질문 773, 총 116문장 유지','자료: RECOMP문장배치실험/OpenAI사례/proof.json. 아래 문장은 원문을 한국어로 요약. 위치 단독 효과는 검증하지 않음.','');
text(s,'질문 요약: GPT-4 비전을 GPT-4 Turbo API와 함께 제공한다고 발표한 회사는?',171,26,55);
table(s,['변경 전: 관련성 점수순','변경 후: 같은 기사 안의 원문 순서'],[['1번째: Apple GPT를 만들었으나\n소비자 공개 전략은 미정','30번째: DALL-E 3가\nChatGPT-4와 Bing Chat 이후 API로 제공'],['2번째: OpenAI가 GPT-4 비전을\nGPT-4 Turbo API와 함께 제공 예정','31번째: OpenAI가 GPT-4 비전을\nGPT-4 Turbo API와 함께 제공 예정'],['3번째: 이것이 OpenAI와\nChatGPT의 목표에 갖는 의미는?','32번째: OpenAI 앱은 다운로드는\n많지만 AI 앱 매출 1위는 아님'],['실제 답변: OpenAI (정답)','실제 답변: Microsoft (오답)']],[576,576],{top:247,row:66,size:23,highlight:[[2,0],[2,1],[4,0],[4,1]]});
take(s,'같은 기사에서 앞서 있던 선택문 30개 + 해당 문장 1개 = 31번째');}
await fs.mkdir(OUT,{recursive:true});
await fs.writeFile(path.join(BUILD,'slide_manifest.json'),JSON.stringify({mainCount:MAIN_COUNT,slides,tableOwners,chartOwners},null,2));
const ppt=await PresentationFile.exportPptx(P);await ppt.save(path.join(BUILD,'candidate.pptx'));
await fs.mkdir(path.join(BUILD,'renders'),{recursive:true});
for(let i=0;i<P.slides.items.length;i++){
 const slide=P.slides.items[i];const png=await P.export({slide,format:'png',scale:1});await fs.writeFile(path.join(BUILD,'renders',`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
 const layout=await slide.export({format:'layout'});await fs.writeFile(path.join(BUILD,'renders',`slide-${String(i+1).padStart(2,'0')}.json`),await layout.text());
 console.log('rendered',i+1);
}
console.log(JSON.stringify({main:MAIN_COUNT,total:slides.length,charts:chartOwners.length,tables:tableOwners.length}));
