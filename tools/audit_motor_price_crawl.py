"""Compare this collection run with its initial snapshot; smoke-test selection."""
import argparse
from collections import Counter
import json
import hashlib
import math
import os
from pathlib import Path
import sqlite3
import subprocess
from motor_price_crawler import Database, PRICE_COLS, dump, money, now,price_write_lock,verified_price,canonical,title_model,price_review_reason,PRICE_EVIDENCE_REVIEWS

def normalize_manifest_quote(quote,row):
    """Trace legacy imports without treating fallback fields as verified proof."""
    q=dict(quote)
    missing=[k for k in ('url','title','brand')if not q.get(k)]
    q['url']=q.get('url')or q.get('ref_url')or row.get('price_source_url')or''
    q['title']=q.get('title')or q.get('name')or q.get('ref_type')or''
    q['brand']=q.get('brand')or row['brand']
    if missing:q['manifest_review_reason']='Imported manifest lacks explicit '+', '.join(missing)+'; fallback fields are for tracing only, not verified evidence.'
    return q


def quote_evidence_reason(q,root,reviews):
    """Check saved price evidence; a search result or missing receipt is pending."""
    proof=q
    approved=reviews.get(str(q['num']))
    if approved and approved['url']==q['url']and money(approved['price_cny'])==money(q['price_cny']):proof=approved
    elif '搜索'in q.get('note',''):
        return 'Only a search-list quote is recorded; product detail price is not verified.'
    file=proof.get('evidence_file');sha=proof.get('evidence_sha256')
    if not file or not sha:return 'Missing saved price evidence file or SHA256; needs review.'
    file=Path(file)
    if not file.is_absolute():file=root/file
    if not file.is_file():return 'Saved price evidence file is missing.'
    if hashlib.sha256(file.read_bytes()).hexdigest()!=sha:return 'Saved price evidence SHA256 does not match.'
    return None


def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',required=True)
    parser.add_argument('--output',required=True)
    args=parser.parse_args();root=Path(args.output).resolve()
    before=json.loads(Path(args.baseline).read_text(encoding='utf-8'))
    cols,after=Database().rows();idx={r['num']:r for r in after}
    manifests=[];manifest_files={}
    for f in root.rglob('applied-manifest.json'):
        if f.parent.name.startswith('batch-'):
            entries=[normalize_manifest_quote(q,idx[q['num']])for q in json.loads(f.read_text(encoding='utf-8'))];manifests+=entries
            for q in entries:manifest_files[q['num']]=str(f)
    touched={q['num']for q in manifests}
    assert len(touched)==len(manifests)
    assert len(before)==len(after)==len(idx)
    added=[]
    for r in before:
        a=idx[r['num']]
        for c in cols:
            if c not in PRICE_COLS or r['num']not in touched:assert a[c]==r[c],(r['num'],c)
        if money(r['price_cny']):assert all(a[c]==r[c]for c in PRICE_COLS)
        elif money(a['price_cny']):added.append(a)
    assert {r['num']for r in added}==touched
    for q in manifests:
        assert money(idx[q['num']]['price_cny'])==money(q['price_cny'])
        assert idx[q['num']]['price_source_url']==q['url']
    review=[]
    evidence_reviews={str(q['num']):q for q in json.loads(PRICE_EVIDENCE_REVIEWS.read_text(encoding='utf-8'))['records']}if PRICE_EVIDENCE_REVIEWS.exists()else{}
    for q in manifests:
        titles=[q['title']]+q.get('verified_model_titles',[])
        database_type=q.get('database_type',q.get('type',idx[q['num']]['type']))
        exact=any(title_model(t,q['brand'])==canonical(database_type)for t in titles)
        # Reassess independently; the previous audit must not perpetuate itself.
        reason=price_review_reason(idx[q['num']],include_audit=False)or q.get('manifest_review_reason')
        if not exact:reason=reason or'Complete model/title mismatch; versions, windings and series cannot be dropped.'
        if '代次差异'in(idx[q['num']].get('price_source_name')or''):reason=reason or'Cross-generation reference quote.'
        reason=reason or quote_evidence_reason(q,root,evidence_reviews)
        if reason:
            review.append(dict(num=q['num'],brand=q['brand'],database_type=database_type,
                               source_title=q['title'],url=q['url'],price_cny=q['price_cny'],exact_title_match=exact,
                               manifest=manifest_files[q['num']],reason=reason))
    excluded={q['num']for q in review}
    raw_added=added;added=[r for r in raw_added if r['num']not in excluded]
    dump(root/'price-review-needed.json',review)

    env=dict(os.environ,RFLYSIM_DB_HOST='127.0.0.1',RFLYSIM_DB_USER='root',RFLYSIM_DB_PASSWORD='',RFLYSIM_DB_NAME='bdm258386620_db')
    site=Path(r'C:\wamp\www\rflysim.com')
    result=subprocess.run([r'C:\wamp\bin\php\php5.5.12\php.exe',str(site/'php/run_recalc_cli_test.php'),
                           str(site/'php/ReCalcReq_v2.php'),'4:1,0,3,20,0,3,0,0'],
                          cwd=site,env=env,capture_output=True,timeout=60)
    text=result.stdout.decode('utf-8',errors='replace');(root/'local-selection-smoke.txt').write_text(text,encoding='utf-8')
    fields=text.strip().split(';');items=[s for s in fields[3:]if s.strip()]
    expected=json.loads((site/'php/config/selection_v2_defaults.json').read_text(encoding='utf-8-sig'))['candidate_limits']['visible_top_k']
    smoke=dict(exit_code=result.returncode,error_code=fields[1].strip()if len(fields)>1 else'parse_error',
               item_count=len(items),expected=expected,priced_items=sum(len(i.split(','))>9 and bool(i.split(',')[9].strip())for i in items))
    smoke['passed']=result.returncode==0 and smoke['error_code']=='' and len(items)==expected and smoke['priced_items']>0
    dump(root/'local-selection-smoke.json',smoke)
    urls=set();observations=0;errors=[]
    for f in root.rglob('crawl-state.sqlite3'):
        c=sqlite3.connect(f)
        urls.update(u for u, in c.execute("SELECT url FROM pages WHERE status='done'"))
        observations+=c.execute('SELECT COUNT(*) FROM products').fetchone()[0]
        errors += [dict(url=u,source=s,status=st,error=e)for u,s,st,e in c.execute("SELECT url,source,status,error FROM pages WHERE status IN ('error','blocked')")]
        c.close()
    remaining=[{k:r[k]for k in ['num','brand','type','KV']}for r in after if not verified_price(r)or r['num']in excluded]
    stats=dict(checked_at=now(),total=len(after),initial_priced=sum(bool(money(r['price_cny']))for r in before),
               newly_priced=len(added),priced=len(after)-len(remaining),remaining=len(remaining),
               raw_priced=sum(bool(money(r['price_cny']))for r in after),excluded_unverified_prices=len(review),
               excluded_reference_prices=sum(bool(money(r['price_cny']))and '代次差异'in(r.get('price_source_name')or'')for r in after),
               newly_raw_priced=len(raw_added),
               new_by_brand=dict(Counter(r['brand']for r in added)),unique_successful_pages=len(urls),
               collected_product_observations=observations,all_non_price_fields_unchanged=True,
               preexisting_prices_unchanged=True,selection_smoke=smoke)
    stats.update(coverage=stats['priced']/len(after),target=math.ceil(len(after)*.70),remaining_to_target=max(0,math.ceil(len(after)*.70)-stats['priced']))
    assert stats['priced']==stats['initial_priced']+stats['newly_priced'],'Coverage and baseline-plus-verified-additions disagree'
    assert stats['raw_priced']-stats['excluded_unverified_prices']==stats['priced'],'Raw and verified coverage disagree'
    dump(root/'audit-summary.json',stats);dump(root/'motor-all-after.json',after)
    dump(root/'newly-priced.json',added);dump(root/'remaining-unpriced.json',remaining)
    dump(root/'unavailable-sources-all.json',errors)
    lines=['# 电机价格爬虫采集结果','',f"检查时间：{stats['checked_at']}。尚未全部补齐。",'',
           f"全库 {len(after)} 条；本轮新增 {len(added)} 条，累计核实 {stats['priced']} 条，仍有 {len(remaining)} 条待补。",
           f"数据库非空价格 {stats['raw_priced']} 条，其中 {len(review)} 条参考/待核报价另列 price-review-needed.json，不计入核实覆盖率；本次未覆盖这些记录。",
           f"已保存 {len(urls)} 个不同 URL 的成功响应。商品观察含重复来源和不匹配商品，不代表同等数量的匹配型号。",'',
           '仅按品牌和完整型号匹配，忽略 KV。只改价格字段，型号、KV、动力参数及已有核实价格均通过全表对比。',
           '保留原币、人民币折算、商品链接、采集时间、网页证据和参考汇率日期。是否含税以网页说明为准，未额外估算运费税费，不保证库存或成交。',
           '保留版本、绕组和专有系列差异；配件、套装、范围价及多只装不会直接按单电机价格写入。','',
           '## 本轮新增','', '| 品牌 | 新增条数 |','|---|---:|',
           *[f'| {b} | {n} |'for b,n in stats['new_by_brand'].items()],'',
           f"选型接口检查：{'通过'if smoke['passed']else'未通过'}，返回 {len(items)} 个方案，其中 {smoke['priced_items']} 个含电机价格。",'',
           '## 尚待采集','',
           '剩余清单包含未完成逐型号查询，以及尚未取得明确报价的记录，不能统一认定为停产或无货。',
           '来源配置包括品牌官网及扩展零售商，并非已覆盖数据库全部品牌；新增网站可在来源配置中扩展。',
           '部分站点出现 HTTP 403/429 或 robots.txt 限制，具体 URL 和原因保存在 unavailable-sources-all.json。',
           '搜索服务返回验证页或不相关结果时未采用搜索摘要价格。淘宝动态登录页面需可用的授权接口或继续人工核查。',
           '每批 batch-* 保存写前快照、原值保护 SQL、回退价格字段 SQL 和写后证据。',
           '再次执行爬虫会继续待处理队列；不能把尚未执行的队列计为已经核实。']
    (root/'采集结果.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(stats,ensure_ascii=False));assert smoke['passed'],smoke


def main():
    with price_write_lock():run()

if __name__=='__main__':main()
