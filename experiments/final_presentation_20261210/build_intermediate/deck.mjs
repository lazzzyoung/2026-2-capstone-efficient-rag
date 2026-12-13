import fs from 'node:fs/promises';
import path from 'node:path';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const BUILD=path.dirname(new URL(import.meta.url).pathname);
const ROOT=path.resolve(BUILD,'../../..');
const OUT=path.join(ROOT,'output/2026-12-10/최종발표');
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
const s0=P.slides.add();s0.background.fill=C.bg;
tx(s0,'졸업프로젝트 최종 발표',64,65,1120,40,24,C.mint);
tx(s0,'RAG 입력 구성과\n답변 방식의 개선',64,175,1150,210,64,C.text,true);
tx(s0,'선택과 압축의 비교에서 질문 조건 확인과 답변 형식 검증까지',68,430,1110,85,29,C.muted);
tx(s0,'강태영\n경희대학교 컴퓨터공학부   지도교수 이영구\n2026년 12월',68,564,1110,105,23,C.muted);
s0.speakerNotes.text='자료 출처: 프로젝트 내 protocol.json, summary.json, 질문별 실행 기록. 본문 21장, 상세 근거와 기준선은 부록.';
slides.push({title:'RAG 입력 구성과 답변 방식의 개선',tag:'표지',source:'로컬 실험 기록',script:'안녕하세요. 강태영입니다. 이번 프로젝트에서는 RAG에서 필요한 자료를 고르고 줄이는 방법을 비교했습니다. 이후 같은 자료를 주더라도 모델에게 질문을 확인하고 답하도록 요구하는 방식에 따라 성능이 크게 달라지는 것을 확인했습니다. 처음 목표부터 어떤 실험을 거쳐 이 결과에 도달했는지 설명드리겠습니다.'});
{
const s=newSlide('RAG의 처리 단계와 연구 범위','연구 목적','자료: 기초보고서 및 각 기법의 로컬 구현 기록','RAG는 질문과 관련된 자료를 검색하고, 그 자료를 질문과 함께 생성 모델에 전달해 답을 받는 방식입니다. 처음에는 모델에 전달할 자료를 줄이면서 품질을 유지하는 데 집중했습니다. CAR와 TAA-k는 문서 수를, RECOMP는 문장을, LongLLMLingua는 문서 내부 토큰까지 조절합니다. 실험을 진행하면서 자료를 고르는 단계뿐 아니라 마지막 답변 생성 단계도 함께 개선 대상으로 삼았습니다.');
table(s,['단계','하는 일','이번 프로젝트의 대상'],[['검색','질문과 관련된 상위 40개 조각 확보','공통 검색 결과 고정'],['입력 구성','문서 선택, 문장 선택, 토큰 압축','CAR, TAA-k, RECOMP, LongLLMLingua'],['답변 생성','자료를 읽고 최종 답변 출력','조건 확인 지시와 JSON 출력'],['경로 선택','검색 없이, 한 번 또는 반복 검색','Adaptive-RAG 별도 분석']],[180,455,517],{size:25,row:72,highlight:[[3,2]]});take(s,'목표: 입력량과 처리 부담을 줄이면서 답변 품질을 유지하거나 개선');}
{
const s=newSlide('실험 결과에 따라 개선 대상을 확장','연구 과정','자료: 9월 기초보고서와 10월~12월 실험 기록','연구는 네 단계로 진행했습니다. 먼저 기존 선택과 압축 방법을 비교했습니다. 다음에는 RECOMP의 문장 순서와 선택 규칙을 수정하고 다른 압축 방법과 결합했습니다. 개선이 제한적이어서 적은 문서로 시작해 부족할 때 늘리는 방식도 시험했습니다. 이 과정에서 별도 판단과 재호출 비용이 커졌고, 같은 입력의 답변 방식을 바꾸는 실험에서 큰 개선이 나타났습니다. 이후에는 그 효과를 분리하고 다른 입력 방식에도 적용되는지 검증했습니다.');
table(s,['시기','검토한 가설','관찰과 다음 판단'],[['9~10월','필요한 문서와 문장만 고르면 효율이 좋아진다','입력 절감과 선택 품질 개선을 구분'],['11월 중순','문맥과 정보 다양성을 보완하면 더 잘 맞힌다','순서 변경과 선택 규칙의 개선이 제한적'],['11월 말','부족할 때만 문서를 늘리면 비용을 줄인다','판단과 반복 생성 비용이 증가'],['12월 초','조건 확인과 출력 형식을 바꾸면 활용이 좋아진다','새 질문 및 다른 입력 구성에서 검증']],[160,470,522],{size:24,row:76});take(s,'실패 사례와 비용 측정이 다음 실험의 선택 근거');}
{
const s=newSlide('공통 조건과 평가 질문 집합','실험 설계','자료: car 검색 캐시, citation_ablation / generation_factors / generation_transfer protocol','초반 근거 보존 평가는 MultiHop-RAG의 2,189질문을 사용했습니다. 실제 답변 평가는 처음 24개를 100개와 200개로 확대했고, 이후 새 실험에서는 사용했던 질문 ID를 제외해 별도 평가 집합을 구성했습니다. 뒤에서 A는 새 200개, B는 요인 분리용 새 100개, C는 다른 입력 방법에 적용하기 위한 새 100개를 뜻합니다. 집합 사이의 점수 차이를 방법 개선으로 비교하지 않고, 각 집합 안에서 동일 질문을 받은 방법끼리 비교합니다.');
text(s,'MultiHop-RAG 뉴스 자료 609개, 문서 조각 6,464개\n질문별 Top-40 고정, 생성 모델 Llama 3.2 3B, temperature 0',177,28,100);
table(s,['구분','질문 수','용도'],[['초기 평가','24 / 100 / 200개','표본 확대와 선택 방법 비교'],['평가 A','새 200개','답변 방식의 개선 확인'],['평가 B','새 100개','조건 지시와 근거 출력의 효과 분리'],['평가 C','새 100개','Top-10, RECOMP, LongLLMLingua 비교']],[190,270,692],{top:302,row:57,size:24});take(s,'후반 A, B, C는 서로 다른 질문 ID 집합. 기사와 주제까지 분리한 평가는 아님');}
{
const s=newSlide('선택 규칙을 수정했지만 고정 방식의 이점을 넘기 어려움','초기 근거 보존 실험','자료: car_study, taak_study, recomp_count_study summary. 2,189질문. 답변 정답 수가 아님.','CAR는 순위 값의 범위가 거리 값보다 커서 대부분 20개를 선택했습니다. 순위를 정규화하자 선택량은 다양해졌지만 비슷한 크기의 Top-16보다 근거 보존이 높지 않았습니다. TAA-k는 검사 범위를 넓혀 근거를 더 남겼지만 입력도 거의 두 배가 됐고 Top-20과 비슷했습니다. RECOMP는 동일 기사의 완전히 같은 문장을 제거했지만 개선 폭이 작았습니다. 따라서 자료를 덜 주거나 더 남긴 효과와 선택 자체가 더 좋은 효과를 나눠야 했습니다.');
table(s,['수정','모든 지정 근거를 보존한 질문','비슷한 입력량의 고정 방식'],[['CAR 순위 정규화','523개에서 422개\n평균 선택 약 20개에서 16개','Top-16: 435개'],['TAA-k 검사 범위 확대','257개에서 528개\n입력 토큰 약 1.99배','Top-20: 523개'],['RECOMP 동일 문장 제거','108문장 설정 468개에서 469개','Top-20: 523개']],[340,450,362],{row:95,size:25});take(s,'입력 절감이나 근거 증가만으로 적응형 선택의 우위를 판단하지 않음');}
{
const s=newSlide('RECOMP: 같은 문장을 반복 선택하는 문제','중간 실험 / 문장 수와 중복 제거','자료: recomp_count_study summary. 2,189질문, 원문 지정 근거 보존. 아래 A/B/C는 동작 설명용 기호.','RECOMP는 처음 검색한 40개 조각의 문장에 관련성 점수를 매겨 선택합니다. 조각 사이에 겹친 구간이 있어 같은 기사의 같은 문장을 두 번 선택할 수 있었습니다. 같은 기사와 같은 문장이라는 조건으로 중복을 제거하고 다음 순위 문장으로 빈자리를 채웠습니다. 두 문장만 선택하는 제약도 별도로 살펴 108문장까지 늘렸습니다. 문장 수를 늘리면 근거가 많이 남지만, 같은 문장 수에서 중복 제거만의 효과는 작았습니다. 이후에는 동일 문장 반복 외에도 정보가 한쪽으로 몰리거나 배치가 영향을 주는지 검토했습니다.');
text(s,'관찰: 겹치는 검색 조각에 같은 기사의 동일 문장이 존재\n변경: A, A, B를 선택하던 자리에 A, B, 다음 순위 C를 선택',174,27,96);
const r=I.recomp_count.methods;
table(s,['선택 설정','평균 입력 토큰','모든 근거 보존','평균 근거 보존'],[['raw_s2','2문장, 중복 허용'],['dedup_s2','2문장, 중복 제거'],['raw_s108','108문장, 중복 허용'],['dedup_s108','108문장, 중복 제거']].map(([k,n])=>[n,f(r[k].prompt_tokens),`${r[k].all_evidence_count}/2,189`,f(r[k].fact_recall*100)+'%']),[440,220,260,232],{top:285,row:58,size:24,highlight:[[3,2],[4,2]]});
take(s,'108문장에서 468개와 469개. 선택량 증가와 중복 제거 효과를 분리');}
{
const s=newSlide('LongLLMLingua: 내부 압축에서 정보가 사라지는 문제','중간 실험 / 공통 24질문','자료: longllmlingua_study/evaluation/summary.json. 공식 알고리즘, GPT-2 CPU 대체 모델. 원문 보존은 답변 정확도가 아님.','LongLLMLingua는 문서를 선택한 다음 내부 토큰도 삭제합니다. 필요한 기사를 골랐더라도 날짜나 조건이 압축 중 사라질 수 있다고 보았습니다. 그래서 전체 입력의 절반을 남기는 목표는 유지하면서, 먼저 고르는 문서 수를 줄여 문서 내부를 덜 삭제하는 방식을 시험했습니다. 모든 지정 근거 원문을 남긴 질문은 0개에서 2개로 늘었고 압축 시간도 줄었습니다. 하지만 비슷한 입력의 Top-18은 7개를 보존했습니다. 이 결과가 나중에 핵심 후보 문장은 RECOMP로 보존하고 보조 자료만 압축하는 결합 실험의 출발점이 됐습니다.');
text(s,'가설: 먼저 적은 문서를 고르면 내부의 날짜와 조건을 덜 삭제할 수 있음\n50% 입력 목표를 유지하고 문서 선택 예산을 축소',174,26,90);
const z=I.long;
table(s,['설정','평균 입력 토큰','모든 근거 원문 보존','평균 압축 시간'],[['기본 50%',z.methods.base50],['문서 예산 축소 50%',z.methods.reduced50],['고정 Top-18',z.fixed['18']],['고정 Top-40',z.fixed['40']]].map(([n,v])=>[n,num(v.prompt_tokens),`${v.successes}/24`,v.compression_seconds==null?'압축 없음':f(v.compression_seconds)+'초']),[400,240,280,232],{top:283,row:57,size:24,highlight:[[2,2],[2,3]]});
take(s,'후속 가설: 핵심 후보 문장은 보존하고 보조 자료만 압축');}
{
const s=newSlide('Adaptive-RAG: 불확실한 질문을 반복 검색으로 전환','중간 실험 / 저자 공개 3,000질문의 저장 답변 재평가','자료: adaptive_rag/results/summary.json. 공통 MultiHop-RAG 신규 답변 실험과 별도. 시간 대신 검색 단계 수를 비교.','Adaptive-RAG는 질문에 따라 검색 없이 답할지, 한 번 검색할지, 반복 검색할지를 고릅니다. 분류기의 가장 높은 점수가 0.60보다 낮으면 반복 검색으로 바꾸는 규칙을 시험했습니다. 답변 F1은 소폭 높아졌지만 검색 단계도 늘었습니다. 같은 수의 질문을 무작위로 반복 검색에 보내도 비슷한 점수를 얻었습니다. 따라서 추가 검색이 도움이 될 수 있다는 것과, 낮은 분류 점수가 추가 검색 대상을 잘 고른다는 것은 구분해야 했습니다. 이후 조건부 문서 확대에서도 판단 기준과 그 비용을 따로 살펴봤습니다.');
text(s,'수정 규칙: 가장 높은 경로 점수가 0.60 미만이면 반복 검색\n질문 선택의 효과를 확인하기 위해 같은 수를 무작위로 전환한 경우와 비교',173,26,97);
const a=I.adaptive;
table(s,['경로 선택','답변 F1 (%)','평균 검색 단계'],[['기본 분류기',f(a.methods.router.f1*100),f(a.methods.router.steps)],['낮은 점수이면 반복 검색',f(a.methods.fallback.f1*100),f(a.methods.fallback.steps)],['같은 수를 무작위로 전환한 평균',f(a.random_upgrade.mean[1]*100),f(a.random_upgrade.mean[3])]], [650,250,252],{top:290,row:70,size:26});
take(s,'추가 처리의 효과와 “어떤 질문에 추가할지” 고르는 효과는 별도');}
{
const s=newSlide('24개에서 200개까지 질문 수를 확대','중간 실험 / 모델과 방법은 유지하고 평가 표본 확대','자료: answer_eval200/cohort_report 및 analysis.json. 최초24 + 추가76 = 누적100, 여기에 신규100을 추가.','처음 24개에서 100개로 늘렸을 때 모든 방법의 정답률이 높아졌습니다. 교수님께서는 질문이 더 쉬워졌는지, 왜 방법마다 상승 폭이 다른지 확인하도록 하셨습니다. 이에 100개를 더 추가했습니다. RECOMP는 추가한 100개에서도 42퍼센트였지만 LongLLMLingua는 39퍼센트, TAA-k는 37퍼센트였습니다. 처음 나타난 상승 폭이 반복되지는 않았습니다. 질문 수가 늘면서 방법을 학습한 것은 아니므로, 이 차이는 새로운 표본에 대한 평가 결과입니다.');
text(s,'확인할 질문: 처음 상승한 정답률과 기법별 상승 폭이 새 질문에서도 반복되는가?',175,26,50);
const cs=D.cohorts.summaries;
table(s,['방법','최초 24','누적 100','신규 100','누적 200'],[['top20','Top-20'],['top40','Top-40'],['car_raw','CAR'],['taak_wide','TAA-k'],['recomp_dedup5746','RECOMP'],['long_reduced50','LongLLMLingua']].map(([k,n])=>[n,...['최초24','누적100','신규100','누적200'].map(g=>`${(cs[g][k].em*100).toFixed(1)}% (${cs[g][k].correct}개)`)]),[260,205,225,225,237],{top:244,row:48,size:22});
take(s,'추가 표본에서 상승 폭이 그대로 반복되지 않음. 누적 표본과 새 표본을 구분');}
{
const s=newSlide('추가 질문이 더 쉬웠다고 단정할 수 있는가','중간 실험 / 표본 구성과 검색 근거 확인','자료: 질문확대분석/analysis.json의 features. 지정 근거 수는 데이터셋이 지정한 수이며 검색된 수가 아님.','질문의 비교, 추론, 시간 유형 비율은 비슷하게 유지했습니다. 추가 표본에서 모든 근거가 Top-40에 들어 있던 비율은 오히려 낮았고 질문당 지정 근거 수도 조금 늘었습니다. 그렇다고 추가 질문이 더 어렵다는 것을 증명하는 것도 아닙니다. 이 지표들은 검색과 데이터 구성의 특성이지 독립적인 난이도 점수가 아닙니다. 결과만으로 쉬운 질문이었다고 설명하면 정답률이 오른 이유를 정답률로 설명하는 셈입니다. 이후에는 같은 질문의 입력과 답변이 실제로 어떻게 달라졌는지 사례를 함께 확인했습니다.');
const v=['최초24','추가76','신규100'].map(k=>D.cohorts.features[k]);
table(s,['관찰 항목','최초 24','추가 76','신규 100'],[['비교 / 추론 / 시간',...v.map(x=>`${x.types.comparison_query} / ${x.types.inference_query} / ${x.types.temporal_query}`)],['질문당 지정 근거 수',...v.map(x=>f(x.mean_gold_facts))],['Top-40에 모든 지정 근거 포함',...v.map(x=>f(x.top40_all_gold*100)+'%')],['Top-20에 모든 지정 근거 포함',...v.map(x=>f(x.top20_all_gold*100)+'%')]], [520,210,210,212],{top:194,row:73,size:25});
take(s,'유형 비율과 근거 포함률만으로 난이도를 확정할 수 없음. 질문별 결과를 함께 분석');}
{
const s=newSlide('RECOMP 문장 배치: 같은 선택문을 원문 순서로','중간 실험 / 기존 공통 100질문에서 탐색','자료: recomp_order_20261110/results/summary.json. 문장 집합, 입력 토큰과 근거 보존을 동일하게 유지.','점수순으로 문장을 전달하면 같은 기사 문장이 떨어져 문맥을 놓칠 수 있다고 보았습니다. 선택하는 문장 자체는 그대로 두고 기사별로 묶어 기사 안에서는 원문 순서로 정렬했습니다. 기사 묶음의 순서는 그 기사에서 가장 높은 관련성 순위를 기준으로 정했습니다. 입력 토큰과 근거 보존은 같았지만 정답은 42개에서 39개로 줄었습니다. 2개가 개선되고 5개가 악화됐습니다. 다음 장은 중요한 문장이 뒤로 이동한 실제 사례입니다.');
text(s,'가설: 같은 기사의 문장을 연결해 두면 인물과 사건 관계를 더 잘 활용할 수 있음\n변경: 선택 문장 유지, 기사별로 묶은 뒤 기사 내부는 원문 순서로 정렬',174,26,102);
const o=D.order.methods;
table(s,['배치','EM 정답 수','평균 입력 토큰','모든 지정 근거 포함'],[['관련성 점수순',o.recomp_dedup5746],['기사별 원문 순서',o.recomp_article_order]].map(([n,v])=>[n,`${v.em_correct}/100`,f(v.input_tokens),`${v.all_gold}/100`]),[430,220,250,252],{top:305,row:80,size:26});
take(s,'개선 2개, 악화 5개. 문맥 복원과 중요한 문장의 위치 변화가 동시에 발생');}
{
const s=newSlide('실제 사례: 핵심 문장이 2번째에서 31번째로 이동','중간 실험 / 질문 773, 총 116문장 유지','자료: RECOMP문장배치실험/OpenAI사례/proof.json. 아래 문장은 원문을 한국어로 요약. 위치 단독 효과는 검증하지 않음.','이 질문에서는 116개 문장을 선택했습니다. GPT-4 비전을 GPT-4 Turbo API와 함께 제공한다고 발표한 회사가 OpenAI라는 문장은 기존에는 두 번째였습니다. 기사별 원문 순서로 바꾸면서 같은 기사에서 원래 더 앞에 있는 선택 문장 30개가 먼저 나와 31번째가 됐습니다. 앞뒤 문장도 바뀌었고 답변은 OpenAI에서 Microsoft로 달라졌습니다. 다른 기사 30문장이 앞에 온 것이 아닙니다. 이 사례는 배치 변경이 항상 도움이 되지는 않는다는 증거지만, 위치 하나만의 원인으로 확정할 수는 없습니다.');
text(s,'질문 요약: GPT-4 비전을 GPT-4 Turbo API와 함께 제공한다고 발표한 회사는?',171,26,55);
table(s,['변경 전: 관련성 점수순','변경 후: 같은 기사 안의 원문 순서'],[['1번째: Apple GPT를 만들었으나\n소비자 공개 전략은 미정','30번째: DALL-E 3가\nChatGPT-4와 Bing Chat 이후 API로 제공'],['2번째: OpenAI가 GPT-4 비전을\nGPT-4 Turbo API와 함께 제공 예정','31번째: OpenAI가 GPT-4 비전을\nGPT-4 Turbo API와 함께 제공 예정'],['3번째: 이것이 OpenAI와\nChatGPT의 목표에 갖는 의미는?','32번째: OpenAI 앱은 다운로드는\n많지만 AI 앱 매출 1위는 아님'],['실제 답변: OpenAI (정답)','실제 답변: Microsoft (오답)']],[576,576],{top:247,row:66,size:23,highlight:[[2,0],[2,1],[4,0],[4,1]]});
take(s,'같은 기사에서 앞서 있던 선택문 30개 + 해당 문장 1개 = 31번째');}
{
const s=newSlide('RECOMP 정보별 선택: 한쪽 정보에 몰리는 문제','중간 실험 / 개발 30개에서 규칙 선택 후 별도 100개 평가','자료: recomp_aspects_20261118/results/summary.json 및 frozen_choice.json. 분해 비용 포함, 동일 토큰 상한.','문장 순서만 바꾸기보다 선택 단계에서 필요한 정보를 고르게 확보할 필요가 있다고 보았습니다. 예를 들어 두 회사의 출시 순서를 묻는 질문은 각 회사의 출시일로 나눴습니다. 전체 질문 관련성에 50퍼센트, 정보 항목 관련성에 50퍼센트를 반영하고, 반복 선택된 항목의 점수는 선택 횟수에 따라 낮췄습니다. 모델을 다시 학습한 것은 아닙니다. 개발 30개에서 12개에서 13개로 좋아진 규칙을 고정했지만 별도 100개에서는 37개에서 36개가 됐습니다. 이 설정의 개선은 확인하지 못했고 분해 비용도 추가됐습니다.');
text(s,'예: “A와 B 중 먼저 출시한 회사”를 A 출시일과 B 출시일로 분해\n전체 질문 50% + 정보 항목 50%, 반복 항목 점수는 √(1+선택 횟수)로 나눔\n개발 30개: 기존 12개, 정보 점수만 반영 12개, 반복 감점 포함 13개',172,25,133);
const a=I.aspects.test.methods;
table(s,['별도 100질문','EM 정답 수','평균 입력 토큰','전처리+생성'],[['기존 RECOMP',a.A],['정보별 선택과 반복 감점',a.C],['고정 Top-20',a.top20]].map(([n,v])=>[n,`${v.correct}/100`,num(v.tokens),f(v.sum_mean)+'초']),[460,210,250,232],{top:337,row:61,size:24,highlight:[[2,1],[2,3]]});
take(s,'개선 2개, 악화 3개. 개발 표본의 개선이 별도 평가에서는 유지되지 않음');}
{
const s=newSlide('RECOMP와 LongLLMLingua 결합','중간 실험 / 같은 개발용 30질문에서 탐색','자료: recomp_long_hybrid_20261118/results/summary.json. 핵심 후보는 질문 점수로 선택, 정답 근거는 사용하지 않음.','다른 방법을 결합하는 가설도 시험했습니다. RECOMP가 높은 점수를 준 문장을 입력 예산의 약 20퍼센트 범위에서 원문 그대로 남기고, 나머지 예산에는 LongLLMLingua로 압축한 보조 자료를 넣었습니다. 결합은 RECOMP보다 2개 더 맞혔지만 시간이 늘었습니다. LongLLMLingua 단독과는 14개로 같았으며 1개가 개선되고 1개가 악화됐습니다. 고정 Top-17도 14개를 더 짧은 시간에 맞혔습니다. 따라서 압축 결합의 우위를 확인하지 못했고, 이후 필요한 질문에만 자료를 더 전달하는 방식을 검토했습니다.');
text(s,'가설: 핵심 후보 문장은 원문 보존, 남은 예산에 보조 자료를 압축해 포함\n핵심 후보 보존에 기존 RECOMP 입력 예산의 약 20% 사용',172,26,95);
const h=I.hybrid.methods;
table(s,['방법','EM 정답 수','평균 입력 토큰','전처리+생성'],[['RECOMP',h.A],['LongLLMLingua',h.L],['결합 방식',h.H],['고정 Top-17',h.top17],['고정 Top-18',h.top18]].map(([n,v])=>[n,`${v.correct}/30`,num(v.tokens),f(v.sum_mean)+'초']),[460,210,250,232],{top:285,row:48,size:23,highlight:[[3,1],[4,1],[4,3]]});
take(s,'단독 압축과 결합은 14개로 같지만 개선 1개, 악화 1개. 고정 방식 대비 이점 미확인');}
{
const s=newSlide('문서 확대 전, 근거가 충분한지 별도로 판단','중간 실험 / 개발 규칙 고정 후 별도 100질문','자료: adaptive_prefix_20261124/results/summary.json. 판단 호출과 생성의 누적 비용, 최초 검색 제외.','입력 선택과 압축의 수정이 제한적이어서, 적은 문서로 시작해 필요할 때 범위를 늘리는 방법을 검토했습니다. 처음에는 필요한 항목별 근거 문장을 따로 출력하게 하고 입력에 실제로 있는지 검사했습니다. 하지만 100개 중 94개가 Top-40까지 확대됐습니다. 정답은 41개로 고정 Top-40의 42개보다 높지 않았고, 판단 호출 때문에 누적 입력이 약 82퍼센트 늘었습니다. 따라서 별도 판단 호출을 줄이고 먼저 만든 답변의 unknown 여부를 사용하는 방향으로 바꿨습니다.');
text(s,'절차: 필요한 항목의 출처 문장 제시, 입력에 존재하는지 확인, 부족하면 확대\n결과: 100개 중 94개가 결국 Top-40까지 확대',172,26,99);
const g=I.gate.test.methods;
table(s,['방식','EM 정답 수','누적 입력 토큰','평균 총 시간'],[['고정 Top-10',g.top10],['고정 Top-20',g.top20],['고정 Top-40',g.top40],['별도 근거 판단 후 확대',g.adaptive]].map(([n,v])=>[n,`${v.correct}/100`,num(v.cumulative_input_tokens),f(v.total_seconds)+'초']),[460,210,250,232],{top:290,row:56,size:24,highlight:[[4,2],[4,3]]});
take(s,'다음 변경: 별도 판단 호출을 줄이고, 먼저 생성한 답변의 unknown 여부를 사용');}
{
const s=newSlide('조건부 문서 확대는 반복 처리 비용이 컸음','11월 말 / 별도 100질문','자료: 11월 26일 보고 및 answer_first. 시간은 공통 96질문, 최초 검색 제외.','처음에는 필요한 근거를 확인하는 판단 호출을 별도로 넣었지만 대부분의 질문이 Top-40까지 확대돼 비용이 커졌습니다. 이후 Top-10에서 답변을 먼저 만들고 unknown일 때만 확대했습니다. 정답은 Top-10의 40개보다 2개 늘었지만 평균 시간은 약 26초 더 들었습니다. Top-20을 거쳐도 정답 수는 같고 시간이 더 걸렸습니다. 새로운 검색이 아니라 이미 검색된 40개에서 전달 범위를 바꾸는 실험입니다.');
table(s,['방식','EM 정답 수','평균 누적 입력 토큰','평균 시간'],[['고정 Top-10','40/100','2,949','11.96초'],['고정 Top-40','34/100','11,523','54.34초'],['unknown이면 10에서 40으로 확대','42/100','8,800','38.04초'],['unknown이면 10, 20, 40 순으로 확대','42/100','11,058','46.30초']],[500,180,260,212],{row:72,size:24,highlight:[[3,1],[3,3]]});take(s,'Top-10 대비 정답 2개 증가에 평균 약 26초 추가');}
{
const s=newSlide('같은 자료에서도 답변 방식에 따라 결과가 달라짐','개선 가설의 전환','자료: 평가 A 실제 사례 Q290. 한국어 질문은 요약. 내부 추론 원인은 직접 관찰하지 않음.','여기서 질문을 바라보는 방향을 바꿨습니다. 자료가 없는 경우와 자료는 있지만 모델이 잘못 활용하는 경우를 나눠봤습니다. FTX 관련 인물을 묻는 실제 질문에서 기존 Top-10은 Gary Wang을 답했습니다. 질문이 요구하는 인물과 행동 관계를 확인하고 짧은 JSON으로 답하도록 바꾸자 같은 자료에서 Sam Bankman-Fried를 답했습니다. 이 사례는 자료를 더 주지 않고도 개선할 여지가 있음을 보여줬습니다.');
text(s,'질문 요약\n고객 자금을 인수 거래에 사용했다는 혐의를 받고\n여러 사기 및 공모 혐의로 기소된 FTX 관련 인물은?',180,29,145);
table(s,['같은 Top-10 본문','실제 출력'],[['기존 짧은 답변','Gary Wang'],['조건 확인 지시와 짧은 JSON','{"answer":"Sam Bankman-Fried"}'],['데이터셋 정답','Sam Bankman-Fried']],[480,672],{top:330,row:62,size:26,highlight:[[2,1],[3,1]]});take(s,'가설: 입력에 있는 자료를 질문 조건에 맞게 활용하도록 지시');}
{
const s=newSlide('질문 조건 확인과 출력 형식의 변경','구현 방법','자료: citation_ablation/core.py, generation_factors/study.py, generation_transfer/transfer.py','기존에는 자료만 보고 짧게 답하고, 부족하면 unknown을 내도록 했습니다. 수정 방식은 질문이 요구하는 인물이나 회사, 날짜와 관계를 확인하도록 지시하고, 짧은 답변을 JSON의 answer 항목으로 출력합니다. 근거 방식은 문장 번호를 붙여 조건별 근거와 부족한 정보를 함께 출력합니다. 모델을 학습하거나 정답이 나올 때까지 재시도한 것은 아닙니다. 조건 확인은 프롬프트에 명시한 절차이며 별도 프로그램이 의미를 완전히 검증한 것은 아닙니다.');
table(s,['항목','기존','수정'],[['질문 확인','자료를 보고 짧게 답변','요구한 대상, 날짜, 관계, 부정 조건 확인'],['답변 형식','문자열','짧은 JSON의 answer 값'],['근거 설정','최종 답변만 출력','조건별 문장 번호와 부족한 정보 출력'],['실행','동일 모델과 검색 결과','설정별 한 번 생성, 정답에 따른 재시도 없음']],[180,360,612],{row:75,size:25});take(s,'답변 생성 단계의 변경. 선택 모델이나 압축 모델의 재학습은 없음');}
{
const s=newSlide('새 200질문에서 답변 정확도 개선','평가 A / 모든 방법에 동일한 200질문','자료: citation_ablation_20261128/results/summary.json. EM, 시간 경계와 추가 기준선은 다음 장과 부록.','새 200질문에서 비교했습니다. 기존 Top-10은 37.5퍼센트였고 조건 확인과 짧은 JSON은 62.5퍼센트, 근거 번호 방식은 71.5퍼센트였습니다. 기사 출처와 시각을 추가한 설정은 69퍼센트로 더 높아지지 않았습니다. 같은 본문에서도 지시와 출력 방식을 바꾸면 큰 차이가 나타났습니다. 다만 이 비교는 여러 변경을 포함하므로 조건 확인 문구 하나의 효과로 해석하지 않았습니다.');
bars(s,['기존 Top-10','조건 확인 JSON','답변과 근거 번호','기사 정보 추가'],[['정답률',[37.5,62.5,71.5,69]]]);take(s,'기존 Top-10 대비 +25.0%p와 +34.0%p. 변경 요소별 확인이 필요');}
{
const s=newSlide('정확도 개선과 추가 처리 비용','평가 A / 정확도 200질문, 시간 공통 194질문','자료: citation_ablation summary. 입력 구성과 모델 로딩 및 생성 포함, 최초 검색 제외.','짧은 JSON은 평균 입력이 약 67토큰 늘고 시간은 약 1초 늘었습니다. 근거 번호 방식은 입력과 출력이 모두 길어져 시간이 약 8.8초 늘었습니다. 비슷한 입력량의 기존 Top-13은 39퍼센트였으므로 단순히 입력 토큰을 더 사용한 것만으로 개선을 설명하기는 어렵습니다. 한편 근거 방식에서 기사 정보를 더한 설정은 비용이 늘고 정답률은 낮아졌습니다.');
table(s,['방법','EM 정답률','평균 입력 토큰','평균 시간'],[['기존 Top-10','37.5%','2,932','10.66초'],['조건 확인 JSON','62.5%','2,999','11.64초'],['답변과 근거 번호','71.5%','3,768','19.45초'],['비슷한 입력량의 기존 Top-13','39.0%','3,796','13.57초'],['기존 Top-40','38.5%','11,506','49.75초']],[470,200,250,232],{row:62,size:24,highlight:[[2,1],[3,1]]});take(s,'출력 지시의 효과와 입력량 증가, 추가 생성 비용을 함께 비교');}
{
const s=newSlide('조건 지시와 근거 출력은 함께 쓰는 방식에 따라 달라짐','평가 B / 별도 새 100질문','자료: generation_factors evaluation. 공통 번호 입력, JSON, 출력 상한640. 기본 지시와 상세 기존 근거 지시는 다름.','원인을 나누기 위해 별도 100질문에서 네 가지 설정을 비교했습니다. 모두 같은 번호가 있는 입력과 JSON을 사용합니다. 기본 지시는 68개, 조건 확인을 추가하면 73개였습니다. 간략한 근거 출력 요구만 추가한 설정은 48개였고 조건 확인과 함께 쓰면 70개였습니다. 즉 근거를 출력하라는 요구 자체가 항상 유리하지 않습니다. 조건 확인만의 5문제 차이는 불확실성 구간이 0을 포함해 확정적인 효과로 단정하지 않았습니다.');
bars(s,['기본 JSON','조건 확인 추가','간략한 근거 요구','조건 확인과 근거'],[['정답 수',[68,73,48,70]]],{label:'EM 정답 수 / 100'});take(s,'조건 확인만의 차이 +5%p, 95% 구간 -2~13%p. 단일 문구의 효과로 단정하지 않음');}
{
const s=newSlide('선택문과 압축문에도 같은 답변 방식을 적용','평가 C / 또 다른 새 100질문','자료: generation_transfer test. JSON은 조건 확인 지시와 번호 포함. 각 입력 구성 내 내용과 순서 유지.','후속 질문은 개선된 답변 방식이 RECOMP와 LongLLMLingua에도 적용되는지였습니다. 새 100질문에서 입력 구성별로 내용과 순서를 고정해 비교했습니다. RECOMP는 35개에서 61개, LongLLMLingua는 42개에서 65개로 증가했습니다. 입력 선택 기법과 별개로 답변 생성 방식의 개선을 활용할 가능성이 나타났습니다. 근거 번호까지 출력하는 방식이 모든 입력 구성에서 가장 좋지는 않았습니다.');
bars(s,['Top-10','RECOMP','LongLLMLingua'],[['기존 답변',[32,35,42]],['조건 확인 JSON',[59,61,65]],['답변과 근거 번호',[68,59,66]]],{label:'EM 정답 수 / 100'});take(s,'RECOMP +26%p, LongLLMLingua +23%p. 같은 질문과 모델에서 확인');}
{
const s=newSlide('같은 답변 방식의 고정 기준선과 비교','평가 C / JSON과 번호 사용, 시간 공통 97질문','자료: generation_transfer summary와 test_plan. RECOMP와 LongLLMLingua의 평균 입력 토큰은 Top-18~19 사이.','답변 방식의 개선과 선택 또는 압축의 우위는 구분했습니다. 모두 같은 조건 확인 JSON을 사용하면 RECOMP와 LongLLMLingua의 입력량은 고정 Top-18과 19 사이입니다. LongLLMLingua는 65개를 맞혔지만 Top-19도 65개였고 처리 시간은 더 짧았습니다. 두 방식은 맞힌 질문이 모두 같지는 않아, LongLLMLingua 기준으로 5개가 개선되고 5개가 악화됐습니다. 따라서 이번 연구가 새 압축 알고리즘의 우월성을 입증한 것은 아니며, 서로 다른 입력에도 적용할 수 있는 생성 방식의 개선을 확인한 것으로 해석합니다.');
table(s,['입력 구성','EM 정답 수','평균 입력 토큰','평균 시간'],['top10:short','top18:short','recomp:short','long:short','top19:short','top20:short'].map(m=>[nameOf(m),`${Q[m].correct}/100`,num(Q[m].input_tokens),f(Q[m].total_seconds)+'초']),[400,200,280,272],{row:55,size:24,highlight:[[3,1],[4,1],[5,1]]});take(s,'LongLLMLingua와 Top-19는 모두 65개 정답, 서로 다른 성공 질문 10개');}
{
const s=newSlide('짧은 답변에서는 문장 번호 없이도 개선','평가 C / 번호 제거와 출력 상한의 진단','자료: generation_transfer와 final_validation. 상한64 점검은 C100 재사용, 독립 새 평가가 아님.','문장 번호가 반드시 필요한지도 확인했습니다. 조건 확인 JSON에서 번호를 제거한 설정은 66개를 맞혔고, 번호가 있는 설정은 59개였습니다. 이 차이만으로 번호 제거가 항상 우수하다고 주장하지는 않습니다. 또한 번호 없는 설정의 출력 상한을 640에서 64로 줄여 다시 실행했을 때 100개 답변이 모두 동일했습니다. 실제 출력량도 같았으므로 상한 감소를 속도 개선으로 주장하지 않았습니다.');
table(s,['설정','EM 정답 수','평균 입력 토큰'],[['번호 있는 짧은 JSON','59/100','3,591'],['번호 없는 짧은 JSON','66/100','3,010'],['번호 없이 출력 상한64로 재검증','66/100','3,010']],[680,210,262],{row:73,size:27,highlight:[[2,1],[3,1]]});text(s,'640과 64의 실제 답변은 100개 모두 동일\n출력 상한 감소에 따른 속도 개선은 확인하지 못함',493,26,91);take(s,'번호 제거의 우위는 확정하지 않음. 해당 표본에서 간단한 출력 설정의 가능성 확인');}
{
const s=newSlide('개선은 답변 보류와 Yes/No 질문에 집중','평가 C / 기존 Top-10과 번호 없는 JSON 비교','자료: final_validation/results/evidence_audit.json. 결과 확인 후의 설명적 분석.','개선이 어디서 발생했는지 나눠봤습니다. 번호 없는 JSON은 기존 대비 37개가 개선되고 3개가 악화됐습니다. 개선 37개 중 33개는 기존 unknown에서 정답이 된 경우였습니다. Yes/No 61개에서는 5개에서 38개로 늘었지만 다른 형태의 39개에서는 27개에서 28개였습니다. 따라서 모든 종류의 추론이 고르게 좋아졌다고 설명하기보다 답변 보류와 질문 조건 처리의 변화가 중요한 설명 후보라고 판단했습니다.');
table(s,['정답 형태','질문 수','기존 정답','수정 정답'],[['Yes / No','61개','5개','38개'],['인물명 등 그 외','39개','27개','28개']],[430,220,250,252],{row:90,size:29,highlight:[[1,3]]});text(s,'개선 37개 중 33개가 기존 unknown 응답\n악화 3개에는 긴 답변과 답변 대상 범위 확대에 따른 EM 불일치도 포함',488,27,96);take(s,'관찰한 출력 변화와 모델 내부 추론의 원인은 구분');}
{
const s=newSlide('실제 개선 사례: 부정 조건을 반박할 근거가 이미 존재','평가 C / 질문 228, RECOMP 입력','자료: generation_transfer test_calls Q228. 인용은 실제 선택 문장, 아래 설명은 한국어 요약.','실제 질문은 스포츠북이 새로운 정보나 부상에도 배당을 절대로 조정하지 않는지 묻습니다. RECOMP가 선택한 문장에는 부상이나 선수 이동으로 배당이 바뀐다는 내용과 정보를 수집해 신인상 배당을 조정한다는 내용이 모두 있습니다. 같은 선택 문장을 받은 기존 답변은 unknown이었지만 수정 답변은 No였습니다. 질문의 부정 조건을 자료와 대조하도록 한 지시가 도움이 됐을 가능성을 보여주는 사례입니다. 내부 추론의 변화를 직접 확인한 것은 아닙니다.');
text(s,'질문 요약: 스포츠북은 새로운 정보나 부상에도 배당을 절대로 조정하지 않는가?',177,28,80);
tx(s,'“Every sportsbook jumps on board when a line moves or odds change\nfor a legitimate reason, like an injury or roster move.”',70,280,1140,95,26,C.mint);
tx(s,'“But sportsbooks are also gathering this information, and they begin\nto tighten the NBA Rookie of the Year lines in response.”',70,402,1140,95,26,C.mint);
take(s,'기존 unknown / 수정 No / 정답 No. 두 설정에 동일한 선택 문장 전달');}
{
const s=newSlide('정답과 근거 출력의 정확성은 별도 확인이 필요','평가 C / 질문 1311, Top-10 근거 출력','자료: generation_transfer test_calls Q1311 및 final_validation 사례 대조.','반대로 정답을 맞혀도 제시한 근거가 잘못된 사례가 있습니다. 질문은 Rogers의 주가 하락과 Ternan이 Snapchat 소송을 비생산적으로 보는지 함께 묻습니다. 모델은 정답 Yes를 출력했지만 두 번째 조건에 D11S1과 D11S2를 제시했습니다. 입력은 Top-10이므로 11번째 문서 자체가 없습니다. 이 사례는 높은 정답률을 곧바로 정확한 근거 연결의 증거로 볼 수 없다는 점을 보여줍니다.');
text(s,'질문 요약\nRogers 소송은 주가에 악영향을 주었고,\nEd Ternan은 Snapchat 소송을 비생산적이라고 보는가?',175,29,140);
table(s,['모델 출력','기록 대조'],[['answer: Yes','데이터셋 정답과 일치'],['조건 2 근거: D11S1, D11S2','Top-10 입력에 11번째 문서는 없음'],['missing: []','근거가 충분하다는 출력도 검증이 필요']],[560,592],{top:325,row:62,size:27,highlight:[[2,1]]});take(s,'Top-10 근거 방식의 100질문 중 6개에서 없는 번호를 출력, 그중 4개는 EM 정답',C.orange);}
{
const s=newSlide('문서를 제거한 대조군으로 적용 범위를 점검','평가 C 재사용 / 최종 설정 진단','자료: final_validation summary. 새 독립 평가가 아닌 사후 진단. 시간은 로딩 포함 생성만 측정.','최종 설정에서 문서만 제거하는 대조 실험도 했습니다. 문서 없이 43개, Top-10 문서를 주면 66개를 맞혔습니다. 문서가 있을 때 34개가 개선되고 11개가 악화돼 순증가는 23개였습니다. 문서 없이 맞힌 이유는 사전 지식, 질문의 단서, 답변 경향 등이 후보입니다. 반대로 문서 없이 틀렸다는 것만으로 올바른 다중 홉 추론을 증명하는 것도 아닙니다. 이 대조군을 통해 성과를 주장할 범위를 좁혔습니다.');
bars(s,['문서 없음','Top-10 문서 제공'],[['정답 수',[43,66]]],{label:'EM 정답 수 / 100'});take(s,'문서 제공 시 개선 34개, 악화 11개. 모든 정답을 근거 활용의 성공으로 해석하지 않음');}
{
const s=newSlide('현재까지 확인한 성과와 한계','종합 분석','자료: 평가 A, B, C 및 최종 진단. 단일 생성 모델, MultiHop-RAG 환경의 결과.','이번 프로젝트의 성과는 재현 가능한 비교 환경을 만들고, 입력 구성과 답변 생성의 효과를 나눠 확인한 것입니다. 질문 조건과 출력 형식을 변경한 방식은 고정 입력뿐 아니라 선택문과 압축문에서도 개선됐습니다. 다만 효과는 단일 모델과 데이터셋에서 확인했고, Yes/No 질문에 집중됐습니다. 기사 단위로 분리한 평가나 독립 평가자의 근거 판정은 아직 하지 않았습니다. 따라서 새로운 선택 알고리즘의 우월성보다 구체적인 생성 설정과 적용 범위를 결과로 제시합니다.');
tx(s,'확인한 성과',68,180,535,50,32,C.mint,true);tx(s,'적용 시 고려할 한계',666,180,535,50,32,C.orange,true);
tx(s,'동일 입력에서 답변 방식의 개선\n\nRECOMP와 압축 입력으로의 적용\n\n정확도와 전처리 비용의 공동 비교',68,255,525,285,29);
tx(s,'단일 생성 모델과 데이터셋\n\nYes/No에 집중된 개선\n\n근거 번호 오류와 주제 간 의존성',666,255,525,285,29);
take(s,'검증한 결과: 입력 구성과 함께 답변 생성 방식도 품질 개선 요소로 고려할 필요');}
{
const s=newSlide('프로젝트 결론과 후속 검증','마무리','자료: 전체 실험 기록. 별도 모델과 데이터셋 검증은 향후 계획.','처음에는 필요한 자료를 더 잘 고르고 줄이는 문제로 시작했습니다. 여러 선택과 압축 수정이 제한적인 결과를 보인 뒤 답변 단계까지 분석했고, 같은 자료에서 조건 확인과 출력 방식 변경으로 개선을 확인했습니다. 이 방식은 새 학습 없이 적용할 수 있지만 현재 결과를 모든 RAG에 일반화하지는 않습니다. 후속으로는 다른 생성 모델과 데이터셋에서 같은 설정을 고정해 검증하고, 근거 정확성을 별도 평가하는 것이 필요합니다. 감사합니다.');
text(s,'자료 선택과 압축을 비교하고 실패 원인을 추적\n\n같은 입력에서 조건 확인과 답변 형식 변경의 효과 확인\n\n서로 다른 입력 구성에 적용해 개선 범위와 비용 검증',190,34,315);
take(s,'후속 검증: 다른 모델과 데이터셋, 기사 단위 분리, 독립적인 근거 정확성 평가');}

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

await fs.mkdir(OUT,{recursive:true});
await fs.writeFile(path.join(BUILD,'slide_manifest.json'),JSON.stringify({slides,tableOwners,chartOwners},null,2));
const script=slides.filter(v=>v.script).map((v,i)=>`${String(i+1).padStart(2,'0')}. ${v.title}\n\n${v.script}\n`).join('\n');
await fs.writeFile(path.join(OUT,'최종발표_설명대본_실험과정포함.txt'),`졸업프로젝트 최종 발표 설명 대본\n본문 ${slides.filter(v=>v.script).length}장 기준. 발표 화면과 별도 보관.\n\n`+script);
const ppt=await PresentationFile.exportPptx(P);await ppt.save(path.join(BUILD,'candidate.pptx'));
await fs.mkdir(path.join(BUILD,'renders'),{recursive:true});
for(let i=0;i<P.slides.items.length;i++){
 const slide=P.slides.items[i];const png=await P.export({slide,format:'png',scale:1});await fs.writeFile(path.join(BUILD,'renders',`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
 const layout=await slide.export({format:'layout'});await fs.writeFile(path.join(BUILD,'renders',`slide-${String(i+1).padStart(2,'0')}.json`),await layout.text());
 console.log('rendered',i+1);
}
console.log(JSON.stringify({slides:slides.length,tableOwners,chartOwners,draft:path.join(BUILD,'candidate.pptx')}));
