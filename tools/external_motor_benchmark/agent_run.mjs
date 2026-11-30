// Exercise UI and selection endpoints. --replay-parser reuses archived parser output for a controlled rerun.
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require('C:/Users/20584/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const out=path.resolve('../output/uav-motor-db-matched-20261023/agent');
const replayParser=process.argv.includes('--replay-parser');
fs.mkdirSync(out,{recursive:true});
const cases=fs.readFileSync(path.join(out,'../cases.jsonl'),'utf8').trim().split('\n').map(JSON.parse).filter(x=>x.main_sample&&x.evaluation);
const purposes=['悬停续航','最大载重','机动特技','航拍摄影','高速前飞','植保作业','货运运输','行业巡检','勘探侦查'];
const names={4:'四旋翼',6:'六旋翼',8:'八旋翼'};
const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'});
try {
 for(const c of cases.slice(0,Number(process.argv[2]||cases.length))){
  const dest=path.join(out,c.case_id+'.json');if(fs.existsSync(dest)&&!replayParser)continue;
  const previous=replayParser?JSON.parse(fs.readFileSync(path.join(out,'../agent-before-min-price',c.case_id+'.json'),'utf8')):null;
  const t=c.evaluation;
  const prompt=`请为${names[t.axes]}无人机选择动力系统，每个机臂一副桨，用途为${purposes[t.purpose]}。包含电池的整机起飞总重为${t.weight_kg}kg，目标悬停时间为${t.time_min}分钟，电池使用${t.battery_type===2?'Li-ion三元锂':'普通LiPo'}。本轮统一按起飞地海拔0米、普通开放机架、气动外形一般、气动系数2.4进行比较，使用全部数据库。请给出均衡、续航优先和性价比三种方案。`;
  const rec={case_id:c.case_id,prompt,source_condition:t,started_at_utc:new Date().toISOString(),parser:null,selection_requests:[],js_errors:[],http_errors:[]};
  const page=await browser.newPage({viewport:{width:1440,height:1100}});
  if(previous){
   rec.parser_replayed_from='agent-before-min-price/'+c.case_id+'.json';
   await page.route('**/php/SelectionV2AiParse.php',route=>route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(previous.parser.response)}));
  }
  const pending=[];let selecting=false;
  page.on('pageerror',e=>rec.js_errors.push(e.message));
  page.on('response',r=>{
   const u=r.url();if(u.includes('/php/SelectionV2AiParse.php')||selecting&&u.includes('/php/ReCalcReq_v2.php')){
    pending.push((async()=>{let body;try{body=await r.json()}catch{body={error:'non_json_response'}};
     const req={url:u,http_status:r.status(),request_body:r.request().postData(),response:body};
     if(u.includes('AiParse.php'))rec.parser=req;else rec.selection_requests.push(req);
    })());
   }
  });
  try {
   await page.goto('http://127.0.0.1:8783/recalc.html');
   await page.locator('.uav-assistant-textarea').fill(prompt);
   await page.locator('.uav-assistant-send').click();
   await page.locator('.uav-mission-confirm').waitFor({state:'visible',timeout:90000});
   rec.confirmed_params=await page.locator('.uav-mission-message').last().evaluate(el=>window.jQuery(el).data('missionParams'));
   rec.summary_text=await page.locator('.uav-mission-message').last().innerText();
   selecting=true;
   await page.locator('.uav-mission-confirm').last().click();
   await page.locator('.uav-ai-solutions-message').waitFor({state:'visible',timeout:240000});
   rec.cards=await page.locator('.uav-ai-solution').evaluateAll(es=>es.map(e=>({class:e.className,index:Number(e.dataset.solutionIndex),motor:e.querySelector('h3').textContent,text:e.innerText,evaluation_url:e.querySelector('.uav-ai-evaluate').getAttribute('href')})));
   rec.success=rec.cards.length===3;
   if(c.case_id==='DBM-003')await page.screenshot({path:path.join(out,'x650-agent-ui.png'),fullPage:true});
  }catch(e){rec.success=false;rec.error=e.message;rec.page_text=(await page.locator('body').innerText()).slice(-16000)}
  await Promise.allSettled(pending);rec.finished_at_utc=new Date().toISOString();
  fs.writeFileSync(dest,JSON.stringify(rec,null,2));
  console.log(JSON.stringify({case_id:c.case_id,success:rec.success,parser:rec.parser?.response?.source,warning:rec.parser?.response?.warning,requests:rec.selection_requests.length,motors:rec.cards?.map(x=>x.motor),error:rec.error}));
  await page.close();
 }
}finally{await browser.close()}
