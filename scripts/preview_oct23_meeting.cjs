const {chromium}=require('/Users/kangtaeyeong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs'),path=require('path');
(async()=>{
 const out=path.resolve('output/2026-10-23'),dir=path.join(out,'검증');fs.mkdirSync(dir,{recursive:true});
 const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
 const context=await browser.newContext({offline:true});const page=await context.newPage();let errors=[],checks=[];page.on('pageerror',e=>errors.push(e.message));
 for(const width of [1280,994,390]){
  await page.setViewportSize({width,height:900});await page.goto('file://'+path.join(out,'발표/index.html'));
  await page.waitForFunction(()=>[...document.images].every(i=>i.complete&&i.naturalWidth>0));
  for(const id of ['pipeline','scope','car','taak','recomp','long','adaptive','joint','learning','proposal','next']){
   await page.locator('#'+id).scrollIntoViewIfNeeded();
   checks.push(await page.evaluate(id=>({width:innerWidth,id,overflow:document.documentElement.scrollWidth>innerWidth,images:[...document.images].every(i=>i.naturalWidth>0)}),id));
  }
  await page.locator('#top').scrollIntoViewIfNeeded();await page.screenshot({path:path.join(dir,`cover-${width}.png`)});
 }
 await page.setViewportSize({width:1280,height:900});
 for(const id of ['pipeline','long','learning','proposal']){await page.locator('#'+id).screenshot({path:path.join(dir,id+'.png')});}
 await page.goto('file://'+path.join(out,'index.html'));await page.getByRole('link',{name:'10월23일 발표 내용 →'}).click();if(!decodeURI(page.url()).includes('/발표/index.html'))errors.push('overview navigation failed');
 await page.locator('a[href="#learning"]').click();if(!page.url().endsWith('#learning'))errors.push('anchor navigation failed');
 await page.locator('a').filter({hasText:'LongLLMLingua 상세 실험·원논문·코드'}).click();if(!await page.locator('#oct23-current').count())errors.push('detail update missing');
 const result={status:errors.length||checks.some(c=>c.overflow||!c.images)?'failed':'passed',offline:true,checks,errors};fs.writeFileSync(path.join(out,'browser_validation.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result));await browser.close();if(result.status==='failed')process.exit(1);
})();
