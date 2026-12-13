const { chromium } = require('/Users/kangtaeyeong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs'),path=require('path');
(async()=>{
const out=path.resolve('experiments/meeting_brief_20261111/preview');fs.mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
const page=await browser.newPage({viewport:{width:1440,height:900},reducedMotion:'reduce'});let errors=[];page.on('pageerror',e=>errors.push(String(e)));
await page.goto('file://'+path.resolve('output/2026-11-11/발표자료/연구진행보고_단일파일.html'));
await page.waitForFunction(()=>document.documentElement.dataset.ready==='true');await page.evaluate(()=>document.fonts.ready);
const n=await page.locator('.slides > section').count();const checks=[];
for(let i=0;i<n;i++){
await page.evaluate(i=>window.lectureDeck.slide(i,0,-1),i);await page.waitForTimeout(70);
checks.push(await page.evaluate(()=>{const s=lectureDeck.getCurrentSlide(),body=s.querySelector('.body'),take=s.querySelector('.takeaway'),b=body.getBoundingClientRect(),t=take.getBoundingClientRect();return {title:s.querySelector('h1').innerText,bodyHeight:body.scrollHeight,bodyClient:body.clientHeight,overlap:[...body.children].some(x=>x.getBoundingClientRect().bottom>t.top-4),rightOverflow:[...body.querySelectorAll('*')].some(x=>x.getBoundingClientRect().right>b.right+2)}}));
await page.screenshot({path:out+'/'+String(i+1).padStart(2,'0')+'.png'});
}
await page.evaluate(()=>lectureDeck.slide(0));await page.locator('#next').click();const next=await page.evaluate(()=>lectureDeck.getIndices().h===1);
await page.locator('#prev').click();const prev=await page.evaluate(()=>lectureDeck.getIndices().h===0);
await page.locator('#overview').click();const overview=await page.evaluate(()=>lectureDeck.isOverview());await page.locator('#overview').click();
await page.locator('#notes').click();const details=await page.locator('#notes-panel').isVisible();await page.locator('#close-notes').click();
await page.setViewportSize({width:390,height:844});await page.screenshot({path:out+'/mobile.png'});const mobile=await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);
fs.writeFileSync(out+'/checks.json',JSON.stringify({errors,checks,controls:{next,prev,overview,details,mobile}},null,2));console.log(JSON.stringify({errors,checks,controls:{next,prev,overview,details,mobile}}));await browser.close();
})();
