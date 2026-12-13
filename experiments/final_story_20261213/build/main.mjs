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
