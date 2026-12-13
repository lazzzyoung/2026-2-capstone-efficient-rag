const { chromium }=require('/Users/kangtaeyeong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path=require('path');
(async()=>{
 const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
 const page=await browser.newPage({viewport:{width:1200,height:900},deviceScaleFactor:1});
 await page.goto('file://'+path.resolve('output/2026-10-29/RECOMP/index.html'));
 await page.screenshot({path:'output/2026-10-29/RECOMP/preview.png',fullPage:true});
 console.log(await page.evaluate(()=>({title:document.title,sections:document.querySelectorAll('section').length,overflow:document.documentElement.scrollWidth>innerWidth})));
 await page.setViewportSize({width:390,height:844});
 console.log(await page.evaluate(()=>({mobileOverflow:document.documentElement.scrollWidth>innerWidth})));
 await browser.close();
})();
