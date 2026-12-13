const {chromium}=require('/Users/kangtaeyeong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert');
(async()=>{
 const out=path.resolve('experiments/final_story_20261213/build/demo_preview');fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
 const page=await browser.newPage({viewport:{width:1440,height:1050}});let errors=[];page.on('pageerror',e=>errors.push(String(e)));
 await page.goto('file://'+path.resolve('output/2026-12-13/최종발표/시연.html'));await page.evaluate(()=>document.fonts.ready);
 assert.equal(await page.locator('#cases button').count(),3);
 const seen=[];
 for(let i=0;i<3;i++){
  await page.locator('#cases button').nth(i).click();assert.equal(await page.locator('#results').isVisible(),false);
  await page.locator('#reveal').click();assert.equal(await page.locator('#results').isVisible(),true);
  const answers=await page.locator('.answer').allTextContents();seen.push(answers);
  if(i===0)assert.deepEqual(answers,['Gary Wang','Sam Bankman-Fried']);
  if(i===1)assert.deepEqual(answers,['Unknown','No']);
  if(i===2)assert.equal(await page.locator('#evidence .bad').count(),2);
  await page.screenshot({path:out+`/case${i+1}.png`,fullPage:true});
  await page.locator('#context summary').click();assert(await page.locator('#body').isVisible());
  await page.locator('#reveal').click();assert.equal(await page.locator('#results').isVisible(),false);
 }
 await page.locator('#next').click();assert.equal(await page.locator('#counter').textContent(),'1 / 3');
 const desktop=await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);
 await page.setViewportSize({width:390,height:844});await page.locator('#reveal').click();await page.screenshot({path:out+'/mobile.png',fullPage:true});
 const mobile=await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);assert(desktop&&mobile);assert.equal(errors.length,0);
 const checks={errors,desktop,mobile,seen,recordedOnly:true,cases:3};fs.writeFileSync(out+'/checks.json',JSON.stringify(checks,null,2));console.log(JSON.stringify(checks));await browser.close();
})();
