const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const base = 'http://127.0.0.1:8787';
(async () => {
 const browser = await chromium.launch({channel:'chrome',headless:true,args:['--no-proxy-server']});
 try {
  const context = await browser.newContext({permissions:['clipboard-read','clipboard-write']});
  const page = await context.newPage();
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  for(const route of ['/','/uidc/en/','/uidc/ko/']) {
   assert.equal((await page.goto(base+route)).status(),200);
   assert.equal(await page.locator('h1').count(),1);
   assert.ok((await page.locator('article').innerText()).length>9000);
   assert.equal(await page.locator('link[rel=canonical]').getAttribute('href'),'https://selectedethic.com'+route);
   assert.equal(await page.evaluate(()=>typeof window.gtag),'undefined');
  }
  for(const route of ['/wcc_en','/wcc_en/']) {
   const r=await context.request.get(base+route,{maxRedirects:0});
   assert.equal(r.status(),301);
   assert.equal(new URL(r.headers().location,base).pathname,'/uidc/en/');
   await page.goto(base+route);
   assert.equal(new URL(page.url()).pathname,'/uidc/en/');
  }
  const missing=await context.request.get(base+'/missing/deep/path');
  assert.equal(missing.status(),404);
  assert.match(await missing.text(),/location\.replace\("\/"\)/);
  await page.goto(base+'/missing/deep/path');await page.waitForURL(base+'/');
  assert.equal((await (await context.request.get(base+'/sitemap.xml')).text()).match(/<loc>/g).length,3);
  assert.match(await (await context.request.get(base+'/robots.txt')).text(),/User-agent: \*\r?\nAllow: \//);
  assert.equal(await page.locator('meta[name=naver-site-verification]').getAttribute('content'),'b6bf4207e18836b0b3e695055bd3de8d4eaaf254');
  for(const theme of ['light','dark']) {
   const r=await context.request.get(base+'/assets/favicon-'+theme+'.png');
   assert.equal(r.status(),200);assert.match(r.headers()['content-type'],/image\/png/);
  }
  await page.evaluate(()=>{window.copyEvents=[];window.gtag=(...args)=>window.copyEvents.push(args);});
  for(const button of await page.locator('.copy-code').all()) {
   await button.click();
   await page.waitForFunction(()=>![...document.querySelectorAll('.copy-code')].some(button=>button.disabled));
  }
  assert.deepEqual(await page.evaluate(()=>window.copyEvents.map(args=>args[1])),['copy_prompt_en','copy_prompt_ko']);
  for(const width of [320,390,430,700,1024,1440]) {
   await page.setViewportSize({width,height:844});
   await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  assert.deepEqual(errors,[]);
  console.log('PASS: Workers runtime; pages, legacy 301, custom 404, metadata, robots/sitemap, favicons, copy events, responsive layout; no local analytics.');
 } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exit(1);});
