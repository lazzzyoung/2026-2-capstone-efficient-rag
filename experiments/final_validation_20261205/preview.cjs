const { chromium } = require('/Users/kangtaeyeong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs'),path=require('path');
(async()=>{
 const out=path.resolve('experiments/final_validation_20261205/results/preview');fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
 const page=await browser.newPage({viewport:{width:1440,height:1000}});let errors=[];page.on('pageerror',e=>errors.push(String(e)));
 await page.goto('file://'+path.resolve('output/2026-12-05/답변방식개선_검증정리/index.html'));await page.evaluate(()=>document.fonts.ready);
 await page.screenshot({path:out+'/top.png'});
 await page.locator('h2').nth(1).scrollIntoViewIfNeeded();await page.screenshot({path:out+'/results.png'});
 const desktop=await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:out+'/mobile.png'});
 const mobile=await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);
 const check={errors,desktop,mobile,tables:await page.locator('table').count(),cases:await page.locator('article').count()};
 fs.writeFileSync(out+'/checks.json',JSON.stringify(check,null,2));console.log(JSON.stringify(check));await browser.close();
 if(errors.length||!desktop||!mobile||check.cases!==8)process.exitCode=1;
})();
