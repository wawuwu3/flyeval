import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require('C:/Users/20584/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const out=path.resolve('../output/uav-motor-db-matched-20261023');
const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'});
try{
 const page=await browser.newPage({viewport:{width:1500,height:1050}}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto(pathToFileURL(path.join(out,'agent-comparison.html')).href);
 if(await page.locator('#compare tbody tr').count()!==7)throw Error('Expected seven cases');
 const forward=page.locator('#forward-table');
 const price=page.locator('#price-table');
 if(await price.count()){
  if(await price.locator('tbody tr').count()!==7)throw Error('Expected seven price rows');
  const saved=JSON.parse(fs.readFileSync(path.join(out,'agent/price-comparison.json'),'utf8'));
  const priceText=await price.innerText();
  for(const row of saved.rows)for(const q of [row.original,...row.agent]){
   if(q.known&&!priceText.includes('¥'+Number(q.set_price_cny).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})))throw Error('Saved price not rendered');
  }
  if(!priceText.includes('最低电机价')||!priceText.includes('待核价'))throw Error('Pricing policy/missing status not rendered');
 }
 if(await forward.count()){
  if(await forward.locator('tbody tr').count()!==7)throw Error('Expected seven forward rows');
  if(!await forward.innerText().then(t=>t.includes('31.1 min')&&t.includes('38.1 min')&&t.includes('81.5')&&t.includes('无法计算原配置')))throw Error('Forward predictions/limitations missing');
 }
 await page.fill('#search','X650');if(await page.locator('#compare tbody tr:visible').count()!==1)throw Error('Search failed');
 await page.locator('#compare a').first().click();if(!await page.locator('#DBM-003').evaluate(e=>e.open))throw Error('Details not open');
 if(!await page.locator('#DBM-003').innerText().then(t=>t.includes('MN4014')&&t.includes('M4006')))throw Error('Reference/candidate missing');
 if(await forward.count()&&!await page.locator('#DBM-003').innerText().then(t=>t.includes('Gemfan')&&t.includes('替代桨估算')&&t.includes('完整输入/响应')))throw Error('Original-configuration evidence missing');
 await page.locator('#DBM-003 summary').click();await page.fill('#search','');
 await page.evaluate(()=>scrollTo(0,0));
 await page.screenshot({path:path.join(out,'agent/report-preview.png')});
 await page.setViewportSize({width:390,height:844});
 if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2))throw Error('Page overflows mobile');
 if(errors.length)throw Error(errors.join('\n'));
 fs.writeFileSync(path.join(out,'agent/ui-verification.json'),JSON.stringify({rows:7,price_rows:await price.count()?7:0,forward_rows:await forward.count()?7:0,search:true,details:true,mobile:true,js_errors:errors},null,2));
 console.log('Verified 7 rows, search, detail evidence, actual motor labels, mobile layout; no JS errors.');
}finally{await browser.close()}
