const { chromium } = require('/private/tmp/claude-501/-Users-kangtaeyeong-Desktop-meta-card/4e7f737c-7593-4c25-a71d-f9b6c3217afb/scratchpad/pw/node_modules/playwright');
const fs=require('fs'), path=require('path');
(async()=>{
 const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
 const root=path.resolve('output/2026-10-15');const dest=path.resolve('experiments/longllmlingua_study/qa');fs.mkdirSync(dest,{recursive:true});
 if(process.argv.includes('--mobile-diagnosis')){
 const p=await browser.newPage({viewport:{width:390,height:844}});await p.goto('file://'+path.join(root,'LongLLMLingua/index.html'));
 console.log(JSON.stringify(await p.evaluate(()=>({doc:document.documentElement.scrollWidth,body:document.body.scrollWidth,w:innerWidth,over:[...document.body.querySelectorAll('*')].filter(e=>e.scrollWidth>e.clientWidth+3&&!e.closest('.scroll')).map(e=>({tag:e.tagName,cls:e.className,id:e.id,scroll:e.scrollWidth,client:e.clientWidth,text:e.textContent.slice(0,70)})).slice(0,30),tables:[...document.querySelectorAll('.scroll')].map(e=>({width:e.clientWidth,overflow:getComputedStyle(e).overflow}))}))));await browser.close();return;}
 let issues=[];
 for(const name of ['공통기준','DPS','LongLLMLingua']){
  const page=await browser.newPage({viewport:{width:1100,height:850},deviceScaleFactor:1});
  page.on('pageerror',e=>issues.push({name,error:String(e)}));
  await page.goto('file://'+path.join(root,name,'index.html'));await page.evaluate(()=>document.fonts.ready);
  const check=await page.evaluate(()=>({overflow:document.documentElement.scrollWidth>innerWidth,images:[...document.images].map(i=>({src:i.getAttribute('src'),loaded:i.complete&&i.naturalWidth>0})),title:document.title}));
  issues.push({name,...check});await page.screenshot({path:path.join(dest,name+'-desktop.png'),fullPage:true});
  for(const id of ['results','hypothesis','example','tradeoff','judgment','next']){
   const section=page.locator('#'+id);if(await section.count())await section.screenshot({path:path.join(dest,name+'-'+id+'.png')});
  }
  await page.setViewportSize({width:390,height:844});await page.screenshot({path:path.join(dest,name+'-mobile.png'),fullPage:true});
  issues.push({name,mobileOverflow:await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),mobileOverflowElements:await page.evaluate(()=>[...document.querySelectorAll('main,section,.grid,.card,.scroll,table,h1,h2,p,nav')].map(e=>({tag:e.tagName,cls:e.className,id:e.id,width:Math.round(e.getBoundingClientRect().width),right:Math.round(e.getBoundingClientRect().right)})).filter(e=>e.right>innerWidth+2).slice(0,25))});await page.close();
 }
 const portable=await browser.newPage({viewport:{width:1100,height:850}});
 await portable.goto('file://'+path.join(root,'전달용/2026-10-15_LongLLMLingua_CPU_실험보고서.html'));
 issues.push({name:'portable',...await portable.evaluate(()=>({overflow:document.documentElement.scrollWidth>innerWidth,imagesLoaded:[...document.images].every(i=>i.complete&&i.naturalWidth>0),localDependencies:[...document.querySelectorAll('[src],a[href]')].map(e=>e.getAttribute('src')||e.getAttribute('href')).filter(u=>!u.startsWith('data:')&&!u.startsWith('http')&&!u.startsWith('#'))}))});
 await portable.locator('#common-reference').evaluate(e=>e.open=true);
 issues.push({name:'portable-expanded',overflow:await portable.evaluate(()=>document.documentElement.scrollWidth>innerWidth)});
 await portable.close();
 await browser.close();fs.writeFileSync(path.join(dest,'browser_checks.json'),JSON.stringify(issues,null,2));console.log(JSON.stringify(issues));
})().catch(e=>{console.error(e);process.exit(1)});
