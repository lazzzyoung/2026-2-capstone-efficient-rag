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
