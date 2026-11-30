"""Review a merchant's reused URL and annotate verified out-of-stock prices.

No price, source URL, timestamp, or aircraft parameter is changed. Keep the
original crawl manifest and append a separate guarded correction record.
"""
import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

from bs4 import BeautifulSoup
from motor_price_crawler import Database, PRICE_COLS, TZ, dump, extract_products, money, now, price_write_lock


def literal(value):
    return 'NULL' if value is None else "'"+str(value).replace('\\','\\\\').replace("'","''")+"'"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[2]/'output/motor-price-crawler-20261023'
    original=root/'tmotor-focus-new/batch-20261023-155552/applied-manifest.json'
    quotes=json.loads(original.read_text(encoding='utf-8'))
    assert {q['num']for q in quotes}=={'4646','4647','4648'}
    q=quotes[0];raw=Path(q['evidence_file']).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==q['evidence_sha256']
    body=raw.decode('utf-8');soup=BeautifulSoup(body,'html.parser')
    assert soup.h1.get_text(' ',strip=True)=='Tmotor MT 2216 V2.0'
    description=soup.select_one('#description').get_text(' ',strip=True)
    assert all(t in description for t in ['800 rpm / V','Mechanical power: 200 W','approx 75g'])
    assert any('mt2216' in img.get('src','') for img in soup.select('.gallery-placeholder img'))
    products=extract_products(body,q['evidence_url'])[0]
    verified=[p for p in products if p['title']==q['title'] and money(p['amount'])==money(q['amount']) and p['currency']==q['currency']]
    assert verified and all(p['available'] is False for p in verified)
    review=dict(reviewed_at=now(),original_manifest=str(original),nums=[p['num']for p in quotes],
                evidence_file=q['evidence_file'],evidence_sha256=q['evidence_sha256'],
                conclusion='Price belongs to MT2216 V2.0 despite the reused cable URL. H1, motor photo, motor specifications and scoped Offer agree. Public price is out of stock.',
                product=verified[0],price_change=False)
    if not args.apply:
        print(json.dumps(review,ensure_ascii=False));return
    with price_write_lock():
        db=Database();cols,before=db.rows();idx={r['num']:r for r in before}
        source='Kopterworx（缺货公开标价）';nums={q['num']for q in quotes}
        if all(idx[n]['price_source_name']==source for n in nums):
            print('Already annotated; no database updates.');return
        out=root/('stock-review-'+datetime.now(TZ).strftime('%Y%m%d-%H%M%S'));out.mkdir()
        dump(out/'motor-all-before.json',before);dump(out/'review.json',review)
        sql=['LOCK TABLES motor WRITE,motor_price_observation WRITE;'];rollback=[]
        for q in quotes:
            row=idx[q['num']]
            assert row['price_source_name']=='Kopterworx' and row['price_source_url']==q['url']
            assert row['price_checked_at']==q['checked_at'] and money(row['price_cny'])==money(q['price_cny'])
            guard=' AND '.join('`'+c+'` <=> '+literal(row[c])for c in cols)
            sql+=['UPDATE motor SET price_source_name='+literal(source)+' WHERE '+guard+';','SELECT ROW_COUNT();']
            sql.append("INSERT INTO motor_price_observation(motor_num,brand,model,amount,currency,price_cny,source_name,source_url,match_method,checked_at) SELECT num,brand,type,price_amount,price_currency,price_cny,price_source_name,price_source_url,'stock_evidence_review',price_checked_at FROM motor WHERE num="+literal(q['num'])+' AND price_source_name='+literal(source)+';')
            rollback.append('UPDATE motor SET price_source_name='+literal(row['price_source_name'])+' WHERE num='+literal(q['num'])+' AND price_source_name='+literal(source)+' AND price_checked_at='+literal(row['price_checked_at'])+';')
        sql.append('UNLOCK TABLES;')
        (out/'apply.sql').write_text('\n'.join(sql),encoding='utf-8')
        (out/'rollback.sql').write_text('\n'.join(rollback),encoding='utf-8')
        assert db.query('\n'.join(sql))==['1']*len(quotes)
        _,after=db.rows();updated={r['num']:r for r in after}
        assert len(before)==len(after)
        for row in before:
            for c in cols:
                expected=source if row['num']in nums and c=='price_source_name' else row[c]
                assert updated[row['num']][c]==expected,(row['num'],c)
        dump(out/'motor-updated-readback.json',[updated[n]for n in sorted(nums)])
        print(json.dumps(dict(output=str(out),annotated=len(quotes),priced=sum(bool(money(r['price_cny']))for r in after)),ensure_ascii=False))


if __name__=='__main__':main()
