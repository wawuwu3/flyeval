"""Build source-scoped evidence and add separate knowledge tables to local MySQL.

Never fills original motor/ESC/propeller/battery parameters. A source excerpt is
not a verified installation decision, and KV/version mismatches are excluded.
"""
from __future__ import annotations
import argparse, collections, hashlib, html, json, re, sys
from pathlib import Path
from urllib.parse import urlparse
from collect_motor_knowledge import OUT, Database, title_model, official, now, save, sha, TOPIC, normurl

RULES=[
 ('battery_voltage_range',r'^voltage range$'),
 ('battery_voltage_limit',r'^(?:max\.?\s*(?:operating\s*)?voltage|max\.?\s*betriebsspannung)$'),
 ('battery_cell_limit',r'^(?:max\.?\s*li[ -]?po\s*cells?|li[ -]?po|cell count|no\.?\s*of\s*cells|zellenzahl|anzahl.*zellen|支持锂电|锂电节数)$'),
 ('esc_timing',r'^(?:motor (?:advance )?timing|timing.*|empfohlenes timing.*|进角)$'),
 ('esc_drive_frequency',r'^(?:motor drive frequency|drive frequency|pwm frequency|empfohlene taktfrequenz.*)$'),
 ('esc_recommendation',r'^(?:recommended (?:esc|speed controller)|(?:speed )?controller\s*\[?a\]?|reglerempfehlung.*|推荐电调)$'),
 ('propeller_size_statement',r'^(?:propeller size|桨径范围)$'),
 ('propeller_recommendation',r'^(?:recommended propellers?|recommended prop(?:\(inch\))?|推荐桨叶)$'),
 ('motor_current_limit',r'^(?:max(?:imum)?\.?\s*(?:continuous|peak)?\s*current\*?|max\.?\s*dauerstrom.*|最大电流)$'),
 ('mount_pattern',r'^(?:mount pattern|befestigung|安装孔距)$'),
 ('shaft_diameter',r'^(?:shaft diameter|wellendurchmesser|轴径)$'),
]

def identity_key(text,brand):
 # These are naming conventions, not removal of a generation or winding.
 if brand=='KDEDirect':text=re.sub(r'\b(KDE\d+[A-Z]+)-(\d{2,5})\b',r'\1 KV\2',text,flags=re.I)
 if brand=='Himax':text=re.sub(r'\bContra[ -]Rotating Motor and Propeller Combo\b','',text,flags=re.I)
 return title_model(text,brand)

def number(s):
 try:return float(re.sub(r"[,\s'’]",'',s))
 except ValueError:return None
def kv_values(text):
 patterns=[r'\bKV\s*[:=\-]?\s*([\d][\d,\s\x27’]*\d|\d)',r'(?<![\d.])([\d][\d,\x27’]*\d|\d)\s*KV\b']
 values=set()
 for p in patterns:
  for m in re.finditer(p,text,re.I):
   n=number(m[1])
   if n and 10<=n<=100000:values.add(n)
 return values
def technical_kv(doc):
 values=set()
 for table in doc.get('tables',[]):
  for row in table:
   if row and re.fullmatch(r'(?:motor\s*)?kv(?:\s*value)?(?:\s*\(.*\))?|leerlaufdrehzahl pro volt\s*\(kv\)',row[0].strip(),re.I):
    for cell in row[1:3]:
     m=re.search(r'[\d][\d,\x27’]*(?:\.\d+)?',cell)
     if m and number(m[0]):values.add(number(m[0]))
 # Some sites encode technical specifications as separate label/value elements.
 lines=doc.get('text','').splitlines()
 for i,line in enumerate(lines[:-1]):
  if re.fullmatch(r'(?:motor\s*)?kv(?:\s*value)?(?:\s*\(.*\))?|leerlaufdrehzahl pro volt\s*\(kv\)',line.strip(),re.I):
   m=re.match(r'([\d][\d,\x27’]*(?:\.\d+)?)',lines[i+1])
   if m and number(m[1]):values.add(number(m[1]))
 return values
def model_titles(doc):
 if doc.get('h1'):return doc['h1'][:2]
 t=doc.get('title','');return [t.split(' | ')[0],t.split(' - ')[0]]
def match_motor(row,doc):
 """Require full winding/version identity plus explicit KV for variant evidence."""
 key=identity_key(row['type'],row['brand']);expected=number(str(row.get('KV')or''))
 titles=model_titles(doc)
 identical=[t for t in titles if identity_key(t,row['brand'])==key]
 if identical:
  in_title=set().union(*(kv_values(t)for t in identical))
  if in_title and expected not in in_title:return 'different_kv'
  if len(in_title)>1:return 'multi_variant_requires_scope'
  if expected in in_title:return 'exact_variant'
  technical=technical_kv(doc)
  if expected in technical and len(technical)==1:return 'exact_variant'
  if expected in technical:return 'multi_variant_requires_scope'
  if technical:return 'different_kv'
  return 'family_only'
 # Broad family links are discovery aids, never compatible-configuration claims.
 for t in titles:
  k=identity_key(t,row['brand'])
  short=min(len(key),len(k))
  if short>=5 and (key.startswith(k)or k.startswith(key)):return 'family_only'
 return 'model_mismatch'

def relevant_excerpt(text,pattern,limit=3):
 lines=[l.strip()for l in text.splitlines()if l.strip()];out=[];last=-20
 for i,line in enumerate(lines):
  if pattern.search(line)and i-last>5:
   passage='\n'.join(lines[max(0,i-1):min(len(lines),i+7)])
   if len(passage)>25:out.append(passage[:1800]);last=i
  if len(out)>=limit:break
 return out
def facts(row,doc):
 """Explicit source statements only. Original units and conditions are retained."""
 result=[];seen=set();n=str(row['num'])
 notes=[]
 lines=doc.get('text','').splitlines()
 for i,line in enumerate(lines):
  if re.match(r'^\s*\*\s*:|^\s*Caution\b|^\s*注意[：:]',line,re.I):notes.append('\n'.join(lines[i:i+3])[:1800])
 def add(category,kind,quote,field=None,value=None):
  key=(category,kind,quote)
  if key in seen:return
  seen.add(key)
  result.append({'id':sha(n+'|'+doc['id']+'|'+repr(key)),'motor_num':n,'source_id':doc['id'],'category':category,'kind':kind,'field':field,'value_text':value,'quote':quote,'status':'source_explicit_not_independently_validated','source_url':doc['url']})
 for table in doc.get('tables',[]):
  # Multi-KV tables need row/column-level scope; retain as document, not a rule.
  allkv=kv_values(' '.join(' '.join(r)for r in table))
  if len(allkv)>1:continue
  for cells in table:
   if len(cells)<2:continue
   label=cells[0].strip()
   for field,pattern in RULES:
    if re.fullmatch(pattern,label,re.I):
     value=' | '.join(cells[1:])
     # Column headings such as Propeller | Voltage | Current are not values.
     if not value.strip()or not re.search(r'\d',value):continue
     cat='battery'if field.startswith('battery')else'esc'if field.startswith('esc')else'propeller'if field.startswith('propeller')else'operating_limit'
     quote=' | '.join(cells)
     if notes:quote+='\n[Source notes]\n'+'\n'.join(notes[:3])
     add(cat,'explicit_specification',quote,field,value)
  flat='\n'.join(' | '.join(r)for r in table)
  if TOPIC['propeller'].search(flat)and re.search(r'voltage|\bLiPo\b|\bcurrent\b|电压|电流',flat,re.I):
   # Keep headers with measured combinations, never turn a test into a limit.
   quote=flat if len(flat)<=6500 else flat[:6500]+'\n[table excerpt truncated; see full source table]'
   add('propeller','published_setup_or_test_table',quote)
   if TOPIC['battery'].search(flat):add('battery','published_setup_or_test_table',quote)
   if re.search(r'controller|regler|\bESC\b|电调',flat,re.I):add('esc','published_setup_or_test_table',quote)
 # Preserve nearby source wording; these are excerpts, not parsed thresholds.
 primary=re.split(r'\n(?:Related Products|We Also Recommend|Customers Also Bought|Kunden, die diesen Artikel gekauft haben[^\n]*)\n',doc['text'],maxsplit=1,flags=re.I)[0]
 for category,pattern in TOPIC.items():
  for passage in relevant_excerpt(primary,pattern):add(category,'source_excerpt',passage)
 return result

def load(out):
 rows=json.loads((out/'priced-motor-snapshot.json').read_text(encoding='utf-8'))
 docs=[json.loads(p.read_text(encoding='utf-8'))for p in (out/'documents').glob('*.json')]
 return rows,docs
def build(out):
 rows,docs=load(out);product=[d for d in docs if d['kind']=='product'];byurl={d['url']:d for d in docs};bykey=collections.defaultdict(list)
 for d in product:
  for brand in set(r['brand']for r in rows):
   for t in model_titles(d):bykey[brand,identity_key(t,brand)].append(d)
 links=[];evidence=[];coverage=[];seenlinks=set();attachments=collections.defaultdict(list)
 for d in docs:
  if d.get('parent_url'):attachments[d['parent_url']].append(d)
 for d in product:
  attached={a['id']:a for a in attachments[d['url']]}
  for link in d.get('attachments',[])+d.get('technical_links',[]):
   a=byurl.get(normurl(link['url']))
   if a:attached[a['id']]=a
  attachments[d['url']]=list(attached.values())
 for row in rows:
  n=str(row['num']);key=identity_key(row['type'],row['brand'])
  candidates={d['id']:d for d in bykey.get((row['brand'],key),[])}
  price=byurl.get(normurl(row.get('price_source_url')or''))
  if price:candidates[price['id']]=price
  counts=collections.Counter();cats=set();issues=[]
  for d in candidates.values():
   scope=match_motor(row,d)
   # A coincidentally identical model from another brand is not evidence.
   brandmentioned=re.sub(r'[^a-z0-9]','',row['brand'].lower())in re.sub(r'[^a-z0-9]','',(d['title']+' '+' '.join(d.get('h1',[]))).lower())
   if not(official(row['brand'],d['url'])or brandmentioned or d==price):continue
   link={'motor_num':n,'source_id':d['id'],'scope':scope,'authority':'manufacturer'if official(row['brand'],d['url'])else'dealer_or_third_party'}
   pair=(n,d['id'])
   if pair not in seenlinks:links.append(link);seenlinks.add(pair)
   counts[scope]+=1
   if scope=='exact_variant':
    fs=facts(row,d);evidence.extend(fs);cats.update(f['category']for f in fs)
   elif d==price:issues.append('价格来源的型号/KV未通过严格一致性校验，不作为兼容条件')
   for a in attachments.get(d['url'],[]):
    pair=(n,a['id'])
    if pair not in seenlinks:
     links.append({'motor_num':n,'source_id':a['id'],'scope':'linked_attachment_exact_product'if scope=='exact_variant'else'linked_attachment_unverified_product','authority':'manufacturer'if official(row['brand'],d['url'])else'dealer_or_third_party'});seenlinks.add(pair)
    if scope=='exact_variant':counts['linked_attachments']+=1
  if not counts['exact_variant']:issues.append('未取得完整型号与KV一致的可用正文，不能确认兼容条件')
  if not row.get('price_source_url'):issues.append('原价格记录未附来源URL')
  coverage.append({'motor_num':n,'brand':row['brand'],'model':row['type'],'kv':row.get('KV'),'price_cny':row.get('price_cny'),'exact_variant_sources':counts['exact_variant'],'family_only_sources':counts['family_only'],'attachments':counts['linked_attachments'],'categories':sorted(cats),'gaps':[k for k in TOPIC if k not in cats],'issues':issues,'status':'source_evidence_available'if counts['exact_variant']else'needs_source_verification'})
 save(out/'motor-source-links.json',links);save(out/'compatibility-evidence.json',evidence);save(out/'coverage.json',coverage)
 # Only exact product sources and their explicitly labelled attachments enter
 # the suggested RAG corpus; family-only and mismatched sources are excluded.
 eligible=collections.defaultdict(list)
 for l in links:
  if l['scope']in('exact_variant','linked_attachment_exact_product'):eligible[l['source_id']].append({'motor_num':l['motor_num'],'scope':l['scope']})
 with(out/'rag-corpus.jsonl').open('w',encoding='utf-8')as f:
  for d in docs:
   if d['id']not in eligible:continue
   paras=d['text'].splitlines();start=0;chunk=[];length=0
   for line in paras+['']:
    if length>1400 or(line==''and chunk):
     obj={'id':sha(d['id']+'|'+str(start)),'source_id':d['id'],'url':d['url'],'title':d['title'],'retrieved_at':d['retrieved_at'],'sha256':d['sha256'],'motor_links':eligible[d['id']],'chunk_index':start,'text':'\n'.join(chunk),'use_policy':'source evidence only; linked manuals may cover a series; preserve test conditions; not compatibility approval'}
     f.write(json.dumps(obj,ensure_ascii=False)+'\n');start+=1;chunk=[];length=0
    if line:chunk.append(line);length+=len(line)
 summary={'generated_at':now(),'priced_motor_records':len(rows),'priced_distinct_models':len(set((r['brand'],r['type'])for r in rows)),'brands':len(set(r['brand']for r in rows)),'retrieved_documents':len(docs),'retrieved_pdf_documents':sum(d['raw_path'].endswith('.pdf')for d in docs),'motors_with_exact_variant_sources':sum(c['exact_variant_sources']>0 for c in coverage),'motors_needing_source_verification':sum(c['exact_variant_sources']==0 for c in coverage),'source_links':len(links),'evidence_records':len(evidence),'explicit_specifications':sum(f['kind']=='explicit_specification'for f in evidence),'category_coverage':{k:sum(k in c['categories']for c in coverage)for k in TOPIC},'by_brand':{b:{'total':sum(c['brand']==b for c in coverage),'exact_source':sum(c['brand']==b and c['exact_variant_sources']>0 for c in coverage)}for b in sorted(set(r['brand']for r in rows))}}
 save(out/'summary.json',summary);report(out,summary,coverage,links,evidence,docs)
 summary['distinct_document_contents']=len(set(d['sha256']for d in docs))
 summary['distinct_pdf_contents']=len(set(d['sha256']for d in docs if d['raw_path'].endswith('.pdf')))
 save(out/'summary.json',summary)
 # Include exact de-duplication counts in the written report as well.
 with(out/'补充报告.md').open('a',encoding='utf-8')as f:
  f.write('\n按正文SHA256去重：'+str(summary['distinct_document_contents'])+' 份不同内容；PDF '+str(summary['distinct_pdf_contents'])+' 份不同文件。相同说明书可能由多个产品页面或带不同查询参数的URL引用。\n')
 return summary

def report(out,s,coverage,links,evidence,docs):
 rows=['# 有价格电机的公开资料补充报告','',f"采集/构建时间：{s['generated_at']}",'','## 结果','',f"- 范围：{s['priced_motor_records']} 条带价格电机记录，{s['priced_distinct_models']} 个品牌/型号组合，{s['brands']} 个品牌。",f"- 成功获取公开文档 {s['retrieved_documents']} 份，其中 PDF {s['retrieved_pdf_documents']} 份。",f"- 完整型号及 KV 一致的来源覆盖 {s['motors_with_exact_variant_sources']} 条；仍需来源核实 {s['motors_needing_source_verification']} 条。",f"- 提取带来源原文证据 {s['evidence_records']} 条，其中结构化明确规格 {s['explicit_specifications']} 条。",'','## 使用边界','','1. 本次新增独立知识关联表，不更改 motor、esc、propeller、battery、remodel 的原始参数与价格。','2. exact_variant 只表示文档完整型号/KV匹配，不表示已通过实物装配、仿真或飞行验证。','3. 原文摘录按电调、螺旋桨、电池、运行限制分类；分类命中不代表各项兼容条件均完整。','4. 厂家给出的测试组合、规格限制与推荐搭配分别保留。测试过的桨/电压组合不自动成为所有工况的可用范围。','5. 未找到资料、被登录/robots/HTTP限制阻挡、KV/版本不一致的记录保留缺口，不猜测填数值。','6. 通用散热、线序、安装、连接器、总电流与电池放电能力仍须结合完整系统校验。仅凭单电机规格不能确认整机兼容。','7. rag-corpus.jsonl 是带来源的文本语料，尚未建立向量索引或接入模型回答。','','## 品牌覆盖','','| 品牌 | 带价格记录 | 型号与KV匹配来源 |','|---|---:|---:|']
 rows += [f"| {b} | {v['total']} | {v['exact_source']} |"for b,v in s['by_brand'].items()]
 rows+=['','## 文件','','- `浏览资料.html`：按型号搜索，查看原文摘录和来源。','- `coverage.json`：全部目标记录及各类资料缺口。','- `compatibility-evidence.json`：兼容相关原文/明确规格，逐条关联来源。','- `motor-source-links.json`：电机与来源的匹配范围。','- `documents/`、`evidence/`：文档解析结果、网页/PDF原件及哈希。','- `rag-corpus.jsonl`：排除型号不符页面的RAG候选语料。','- `before-motor-esc-propeller-battery-remodel.sql`：本次操作前原表备份。','- `knowledge-import.sql`、`rollback.sql`：新增知识数据的导入/回退SQL。','','报告中的数量仅表示实际抓取与证据覆盖，不是实验性能指标或完整兼容认证。','']
 (out/'补充报告.md').write_text('\n'.join(rows),encoding='utf-8')
 bymotor=collections.defaultdict(list);docmap={d['id']:d for d in docs}
 for e in evidence:bymotor[e['motor_num']].append(e)
 sourcebymotor=collections.defaultdict(list)
 for l in links:
  d=docmap[l['source_id']]
  sourcebymotor[l['motor_num']].append({'title':d['title'],'url':d['url'],'scope':l['scope'],'authority':l['authority'],'local':Path(d['raw_path']).relative_to(out).as_posix()})
 data=[dict(c,evidence=bymotor[c['motor_num']],sources=sourcebymotor[c['motor_num']])for c in coverage]
 payload=json.dumps(data,ensure_ascii=False).replace('</','<\\/')
 template='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>电机兼容资料库</title><style>body{font:16px/1.7 "Microsoft YaHei",sans-serif;max-width:1200px;margin:36px auto;padding:0 24px;color:#172435;background:#f4f6fa}h1{font-size:28px}input,select{font:inherit;padding:10px;margin:6px;border:1px solid #bbb;border-radius:6px}article{background:white;padding:20px;margin:16px 0;border-radius:10px}pre{white-space:pre-wrap;font:14px/1.6 Consolas,"Microsoft YaHei",monospace;background:#f5f6f9;padding:12px}a{color:#175eae}small{color:#526071}.tag{display:inline-block;padding:2px 8px;background:#e8eef6;margin:3px;border-radius:4px}summary{cursor:pointer}h2{font-size:20px}</style><h1>有价格电机：兼容条件与公开资料</h1><p>来源原文与规格摘录，保留厂家/商家区别。型号匹配不等于工程兼容认证；未核实项不参与自动判断。</p><p><a href="补充报告.md">补充报告</a> · <a href="coverage.json">完整覆盖与缺口</a> · <a href="rag-corpus.jsonl">RAG 文本语料</a></p><input id="q" placeholder="搜索品牌、型号、KV"><select id="filter"><option value="all">全部记录</option><option value="yes">有型号/KV匹配来源</option><option value="no">待补充来源</option></select><span id="count"></span><div id="list"></div><script>const data=__DATA__;const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));const cat={esc:'电调',propeller:'螺旋桨',battery:'电池',operating_limit:'运行/安装限制'};function draw(){let q=document.querySelector('#q').value.toLowerCase(),f=document.querySelector('#filter').value;let a=data.filter(x=>(x.brand+' '+x.model+' '+x.kv).toLowerCase().includes(q)&&(f==='all'||(f==='yes'?x.exact_variant_sources>0:x.exact_variant_sources===0)));document.querySelector('#count').textContent=` ${a.length} / ${data.length} 条（每次显示前40条，可搜索缩小范围）`;document.querySelector('#list').innerHTML=a.slice(0,40).map(x=>`<article><h2>${esc(x.brand)} ${esc(x.model)}</h2><small>数据库编号 ${esc(x.motor_num)} · 型号/KV匹配来源 ${x.exact_variant_sources} · 关联附件 ${x.attachments}</small><p>${x.categories.map(c=>`<span class="tag">${cat[c]}原文</span>`).join('')}</p>${x.issues.map(i=>`<p>${esc(i)}</p>`).join('')}<details><summary>资料来源 (${x.sources.length})</summary>${x.sources.map(s=>`<p><a href="${esc(s.url)}" target="_blank" rel="noreferrer">${esc(s.title||s.url)}</a><br><small>${esc(s.scope)} · ${esc(s.authority)}</small> · <a href="${esc(s.local)}">原件</a></p>`).join('')}</details>${x.evidence.map(e=>`<details><summary>${cat[e.category]} · ${esc(e.field||e.kind)}</summary><p>来源明确陈述，尚未经独立验证</p><pre>${esc(e.quote)}</pre><a href="${esc(e.source_url)}" target="_blank" rel="noreferrer">查看来源</a></details>`).join('')}</article>`).join('')}document.querySelector('#q').addEventListener('input',draw);document.querySelector('#filter').addEventListener('change',draw);draw();</script></html>'''
 (out/'浏览资料.html').write_text(template.replace('__DATA__',payload),encoding='utf-8')

SCHEMA='''CREATE TABLE IF NOT EXISTS motor_knowledge_source (
 source_id CHAR(64) PRIMARY KEY, source_url TEXT NOT NULL, final_url TEXT NOT NULL,
 title TEXT NOT NULL, document_kind VARCHAR(32) NOT NULL, retrieved_at VARCHAR(40) NOT NULL,
 sha256 CHAR(64) NOT NULL, raw_path TEXT NOT NULL, text_content LONGTEXT NOT NULL,
 metadata_json LONGTEXT NOT NULL, run_id VARCHAR(64) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS motor_knowledge_link (
 motor_num VARCHAR(64) NOT NULL, source_id CHAR(64) NOT NULL,
 match_scope VARCHAR(64) NOT NULL, authority VARCHAR(40) NOT NULL, run_id VARCHAR(64) NOT NULL,
 PRIMARY KEY(motor_num,source_id), KEY idx_source(source_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS motor_compatibility_evidence (
 evidence_id CHAR(64) PRIMARY KEY, motor_num VARCHAR(64) NOT NULL, source_id CHAR(64) NOT NULL,
 category VARCHAR(40) NOT NULL, evidence_kind VARCHAR(64) NOT NULL, field_name VARCHAR(80) NULL,
 value_text TEXT NULL, source_quote MEDIUMTEXT NOT NULL, verification_status VARCHAR(80) NOT NULL,
 run_id VARCHAR(64) NOT NULL, KEY idx_motor_category(motor_num,category), KEY idx_source(source_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS motor_knowledge_coverage (
 motor_num VARCHAR(64) PRIMARY KEY, brand VARCHAR(255) NOT NULL, model VARCHAR(255) NOT NULL,
 status VARCHAR(64) NOT NULL, exact_source_count INT NOT NULL, coverage_json MEDIUMTEXT NOT NULL,
 run_id VARCHAR(64) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
'''
def sqlval(v):
 if v is None:return'NULL'
 return "CONVERT(0x"+str(v).encode('utf-8').hex()+" USING utf8mb4)"if str(v)else"''"
def insert(table,cols,values):
 return 'INSERT INTO '+table+' ('+','.join(cols)+') VALUES ('+','.join(sqlval(v)for v in values)+') ON DUPLICATE KEY UPDATE '+','.join(c+'=VALUES('+c+')'for c in cols[1:])+';\n'
def apply(out):
 rows,docs=load(out);links=json.loads((out/'motor-source-links.json').read_text(encoding='utf-8'));facts_=json.loads((out/'compatibility-evidence.json').read_text(encoding='utf-8'));coverage=json.loads((out/'coverage.json').read_text(encoding='utf-8'))
 runid='motor-knowledge-20261029';db=Database();stmts=[]
 # Preserve all originals, and refuse a stale motor scope if rows changed.
 _,current=db.rows();snapshot={r['num']:r for r in rows}
 for r in current:
  if r['num']in snapshot and r!=snapshot[r['num']]:raise RuntimeError('Original motor changed since snapshot: '+r['num'])
 for d in docs:
  meta={k:v for k,v in d.items()if k not in('text','tables')};meta['tables']=d.get('tables',[])
  stmts.append(insert('motor_knowledge_source',['source_id','source_url','final_url','title','document_kind','retrieved_at','sha256','raw_path','text_content','metadata_json','run_id'],[d['id'],d['url'],d['final_url'],d['title'],d['kind'],d['retrieved_at'],d['sha256'],d['raw_path'],d['text'],json.dumps(meta,ensure_ascii=False),runid]))
 for l in links:stmts.append(insert('motor_knowledge_link',['motor_num','source_id','match_scope','authority','run_id'],[l['motor_num'],l['source_id'],l['scope'],l['authority'],runid]))
 for e in facts_:stmts.append(insert('motor_compatibility_evidence',['evidence_id','motor_num','source_id','category','evidence_kind','field_name','value_text','source_quote','verification_status','run_id'],[e['id'],e['motor_num'],e['source_id'],e['category'],e['kind'],e['field'],e['value_text'],e['quote'],e['status'],runid]))
 for c in coverage:stmts.append(insert('motor_knowledge_coverage',['motor_num','brand','model','status','exact_source_count','coverage_json','run_id'],[c['motor_num'],c['brand'],c['model'],c['status'],c['exact_variant_sources'],json.dumps(c,ensure_ascii=False),runid]))
 (out/'knowledge-import.sql').write_text('SET NAMES utf8mb4;\n'+SCHEMA+'START TRANSACTION;\n'+''.join(stmts)+'COMMIT;\n',encoding='utf-8')
 rollback='START TRANSACTION;\n'+''.join("DELETE FROM "+t+" WHERE run_id='"+runid+"';\n"for t in ['motor_compatibility_evidence','motor_knowledge_link','motor_knowledge_coverage','motor_knowledge_source'])+'COMMIT;\n'
 (out/'rollback.sql').write_text(rollback,encoding='utf-8')
 # One mysql session for atomic data import, no partial multi-session transaction.
 db.query((out/'knowledge-import.sql').read_text(encoding='utf-8'))
 _,after=db.rows()
 if current!=after:raise RuntimeError('Original motor rows changed unexpectedly')
 result={t:int(db.query('SELECT COUNT(*)FROM '+t+" WHERE run_id='"+runid+"';")[0])for t in ['motor_knowledge_source','motor_knowledge_link','motor_compatibility_evidence','motor_knowledge_coverage']}
 result['original_motor_unchanged']=True
 baseline=json.loads((out/'original-tables-digests.json').read_text(encoding='utf-8'))
 checked={}
 for tab,expected in baseline.items():
  data=db.query('SELECT * FROM '+tab+';')
  actual={'rows':len(data),'sha256':sha('\n'.join(sorted(data)))}
  checked[tab]=actual==expected
 result['original_component_tables_unchanged']=checked
 if not all(checked.values()):raise RuntimeError('An original component table differs from the baseline; inspect before further use')
 result['imported_at']=now();save(out/'database-verification.json',result);return result

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=OUT);p.add_argument('--apply',action='store_true');a=p.parse_args()
 print(json.dumps(build(a.output),ensure_ascii=False),flush=True)
 if a.apply:print(json.dumps(apply(a.output),ensure_ascii=False),flush=True)
if __name__=='__main__':
 if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
 main()
