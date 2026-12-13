const {chromium}=require('/Users/kangtaeyeong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path=require('path');
(async()=>{const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
const page=await browser.newPage({viewport:{width:1280,height:900},deviceScaleFactor:1});let errors=[];page.on('pageerror',e=>errors.push(e.message));
await page.goto('file://'+path.resolve('experiments/recomp/results/RECOMP_CAR_TAAk_비교분석.html'));
let checks=[];
for(const width of [1280,700]){await page.setViewportSize({width,height:900});checks.push(await page.evaluate(()=>({width:innerWidth,title:document.title,overflow:document.documentElement.scrollWidth>innerWidth,tables:document.querySelectorAll('table').length,sections:document.querySelectorAll('section').length,examples:document.querySelectorAll('details').length,invalidNumbers:/NaN|undefined/.test(document.body.innerText)})));}
await page.setViewportSize({width:1280,height:900});await page.screenshot({path:'experiments/recomp/results/report-top.png'});
await page.getByText('3. 전수 비교 결과',{exact:true}).scrollIntoViewIfNeeded();await page.screenshot({path:'experiments/recomp/results/report-results.png'});
console.log(JSON.stringify({checks,errors},null,2));if(errors.length||checks.some(x=>x.overflow||x.invalidNumbers))process.exitCode=1;
await browser.close();})();
