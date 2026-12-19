import assert from 'node:assert/strict';
import { chromium } from 'playwright';
let scenario = 0;
import fs from 'node:fs';
const main = 'https://selectedethic.com';
const backup = 'https://selected-ethic.hanso-lee.workers.dev';
const api = backup + '/api/domain-status';
const env = {REGISTRAR_ACCOUNT_ID:'a'.repeat(32), REGISTRAR_TOKEN:'test'};
const registration = {domain_name:'selectedethic.com', status:'active', expires_at:'2099-01-01T00:00:00Z'};
const realFetch = global.fetch;
for (const [change,expected] of [[{status:'expired'},false],[{expires_at:'2000-01-01'},false],[{domain_name:'other.com'},false],[{expires_at:null},false],[{},true]]) {
  const {default:worker} = await import('../worker.mjs?case=' + scenario++);
  let attempts = 0;
  global.fetch = async () => {
    attempts++;
    return Response.json({success:true,result:{...registration,...change}});
  };
  assert.equal((await (await worker.fetch(new Request(api),env)).json()).active,expected);
  assert.equal((await (await worker.fetch(new Request(api),env)).json()).active,expected);
  assert.equal(attempts,1);
}
global.fetch = realFetch;
const browser = await chromium.launch({channel:'chrome',headless:true});
try {
 for (const mode of ['official','active','expired','quota','wrong-page','timeout']) {
  const page = await browser.newPage();
  let calls = 0;
  await page.route('**/*', async route => {
    const req = route.request(), url = new URL(req.url());
    if (url.href === api) {
      calls++;
      if (mode === 'timeout') return;
      return route.fulfill({status:mode==='quota'?429:200,json:{active:mode!=='expired'}});
    }
    if (![main,backup].includes(url.origin)) return route.abort();
    if (req.method()==='HEAD') return route.fulfill({headers:{
      'Access-Control-Allow-Origin':backup,'Access-Control-Expose-Headers':'X-Selected-Ethic',
      'X-Selected-Ethic':mode==='wrong-page'?'other':'ready'}});
    const path='docs'+url.pathname+(url.pathname.endsWith('/')?'index.html':'');
    return fs.existsSync(path)?route.fulfill({path}):route.abort();
  });
  const suffix = '/uidc/en/?a=1#section';
  await page.goto((mode==='official'?main:backup)+suffix,{waitUntil:'domcontentloaded'});
  if (['active','official'].includes(mode)) await page.waitForURL(main+suffix,{timeout:5000});
  else {
    await page.waitForFunction(()=>sessionStorage.getItem('domainRetryAfter'),null,{timeout:7000});
    assert.equal(page.url(),backup+suffix);
    await page.locator('article a[href="../../"]').click();
    await page.waitForURL(backup+'/');
    assert.equal(await page.locator('article a[href="./uidc/ko/"]').count(),1);
  }
  assert.equal(calls, mode==='official'?0:1);
  await page.close();
  console.log('PASS',mode);
 }
} finally {await browser.close()}
