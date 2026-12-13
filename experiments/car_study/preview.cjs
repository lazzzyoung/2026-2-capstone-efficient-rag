const {chromium}=require('/Users/kangtaeyeong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path=require('path'),fs=require('fs');
(async()=>{const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});const page=await browser.newPage();let errors=[];page.on('pageerror',e=>errors.push(e.message));const checks=[];
for(const file of ['index.html','CAR/index.html','TAA-k/index.html','RECOMP/index.html','DPS/index.html','LongLLMLingua/index.html','Adaptive-RAG/index.html','공통기준/index.html','종합비교/index.html']){
 await page.goto('file://'+path.resolve('output/2026-10-07/'+file));
 for(const width of [1280,700]){await page.setViewportSize({width,height:900});checks.push(await page.evaluate(()=>({title:document.title,width:innerWidth,overflow:document.documentElement.scrollWidth>innerWidth,headings:[...document.querySelectorAll('h2')].map(x=>x.textContent),imagesOk:[...document.images].every(x=>x.complete&&x.naturalWidth>0)})));}
}
await page.goto('file://'+path.resolve('output/2026-10-07/CAR/index.html'));await page.setViewportSize({width:1280,height:900});await page.screenshot({path:'output/2026-10-07/CAR/화면확인.png'});
await page.locator('#changed').scrollIntoViewIfNeeded();await page.screenshot({path:'output/2026-10-07/CAR/결과화면확인.png'});
await page.goto('file://'+path.resolve('output/2026-10-07/TAA-k/index.html'));await page.screenshot({path:'output/2026-10-07/TAA-k/화면확인.png'});
if(await page.locator('#results').count()){await page.locator('#results').scrollIntoViewIfNeeded();await page.screenshot({path:'output/2026-10-07/TAA-k/결과화면확인.png'});}
for(const [name,ids] of [['TAA-k',['selection-original','selection-wide','timing-scope','proposal']],['CAR',['normalization-visual','car-distribution']],['RECOMP',['paper-visual','change','sentence-count','transitions','results','tradeoff','loss-visual','time']],['종합비교',['common','table','matched','adaptive']]]){
 await page.goto('file://'+path.resolve('output/2026-10-07/'+name+'/index.html'));await page.setViewportSize({width:1280,height:1000});
 for(const id of ids){await page.locator('#'+id).screenshot({path:'output/2026-10-07/'+name+'/'+id+'-확인.png'});}
}
for(const [name,ids] of [['공통기준',['scope','stages']],['Adaptive-RAG',['what','results','cost','multihop']]]){
 await page.goto('file://'+path.resolve('output/2026-10-07/'+name+'/index.html'));await page.setViewportSize({width:1280,height:1000});
 for(const id of ids){if(await page.locator('#'+id).count())await page.locator('#'+id).screenshot({path:'output/2026-10-07/'+name+'/'+id+'-확인.png'});}
}
const result={checks,errors};fs.writeFileSync('output/2026-10-07/브라우저검증.json',JSON.stringify(result,null,2));console.log(JSON.stringify(result,null,2));if(errors.length||checks.some(x=>x.overflow||!x.imagesOk))process.exitCode=1;await browser.close();})();
