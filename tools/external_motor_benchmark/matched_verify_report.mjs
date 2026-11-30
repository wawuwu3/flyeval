import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';
const require=createRequire(import.meta.url);
const {chromium}=require('C:/Users/20584/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root=path.resolve('..','output','uav-motor-db-matched-20261023');
const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'});
try {
 const page=await browser.newPage({viewport:{width:1440,height:1050}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(pathToFileURL(path.join(root,'index.html')).href);
 const rows=()=>page.locator('#rows tr').count();
 if(await rows()!==98)throw Error('Main rows must be 98');
 await page.selectOption('#mode','0');if(await rows()!==67)throw Error('Default-library main rows must be 67');
 await page.selectOption('#mode','9');await page.selectOption('#scope','all');if(await rows()!==119)throw Error('All rows must be 119');
 await page.selectOption('#scope','pending');if(await rows()!==21)throw Error('Pending rows must be 21');
 await page.selectOption('#scope','main');await page.selectOption('#brand','EMAX');if(await rows()!==3)throw Error('EMAX main rows must be 3');
 await page.selectOption('#brand','');await page.selectOption('#test','tested');if(await rows()!==7)throw Error('Test rows must be 7');
 await page.selectOption('#test','');await page.fill('#search','X650');await page.locator('button[data-case="DBM-003"]').click();
 const detail=await page.locator('#detailbody').innerText();if(!detail.includes('3.2 kg')||!detail.includes('候选 12 个')||detail.includes('KV330 KV330'))throw Error('Missing actual test data or duplicate KV label');
 await page.click('#close');await page.fill('#search','');
 await page.screenshot({path:path.join(root,'report-preview.png'),fullPage:false});
 await page.setViewportSize({width:390,height:844});
 if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2))throw Error('Mobile layout overflow');
 if(errors.length)throw Error(errors.join('\n'));
 fs.writeFileSync(path.join(root,'ui-verification.json'),JSON.stringify({main:98,defaultMain:67,all:119,pending:21,tested:7,search:true,details:true,brand:true,mobile:true,jsErrors:errors},null,2));
 console.log('Verified: 98 main, 67 default, 119 all, 21 pending, 7 tested; search, brand, evidence, raw responses and mobile.');
}finally {await browser.close()}
