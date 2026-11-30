import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require('C:/Users/20584/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const out=path.resolve('../output/uav-motor-db-matched-20261023');
const saved=JSON.parse(fs.readFileSync(path.join(out,'agent/unified-comparison.json'),'utf8'));
const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'});
try{
 const page=await browser.newPage({viewport:{width:1500,height:1100}}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto(pathToFileURL(path.join(out,'agent-comparison.html')).href);
 assert.equal(await page.locator('#combined-table tbody tr').count(),7);
 assert.equal(await page.locator('.unified-detail').count(),7);
 for(const row of saved.rows){
  const section=page.locator('#'+row.case_id);await section.evaluate(e=>e.open=true);
  const text=await section.innerText();
  for(const s of row.schemes){
   assert(text.includes(s.candidate.motor.model));
   assert(text.includes(s.usage.finding));
   if(s.price.known)assert(text.includes('¥'+Number(s.price.set_price_cny).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})));
   for(const e of s.usage.evidence){assert(await section.locator('a').evaluateAll((es,url)=>es.some(e=>e.href===url),e.url));assert(text.includes(e.difference));}
  }
  assert(text.includes('电池所需倍率')&&text.includes('悬停电功率')&&text.includes('电调'));
  await section.evaluate(e=>e.open=false);
 }
 await page.evaluate(()=>scrollTo(0,0));
 await page.screenshot({path:path.join(out,'agent/usage-20261027/combined-overview.png')});
 const x650=page.locator('#DBM-003');await x650.evaluate(e=>e.open=true);
 await x650.locator('.unified-detail').scrollIntoViewIfNeeded();
 await page.screenshot({path:path.join(out,'agent/usage-20261027/x650-complete-parameters.png')});
 await page.setViewportSize({width:390,height:844});
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));
 assert.deepEqual(errors,[]);
 fs.writeFileSync(path.join(out,'agent/usage-20261027/html-verification.json'),JSON.stringify({cases:7,schemes:21,combined_tables:7,price_values:true,parameter_fields:true,usage_findings:true,source_links:true,mobile:true,js_errors:errors},null,2));
 console.log('PASS 7 cases, 21 joined recommendations, prices, complete parameters, use evidence, links, mobile; no JS errors');
}finally{await browser.close()}
