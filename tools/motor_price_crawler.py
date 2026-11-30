"""Resumable public motor-price crawler. Run --help; writes require --apply.

HTTP collection only; never imports browser credentials or circumvents logins.
SQLite persists URLs, host cooldowns, raw evidence and product observations.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import hashlib
import html
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import threading
import time
from urllib.parse import urljoin, urlparse, urldefrag, urlencode, parse_qs
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

TZ = timezone(timedelta(hours=8))
PRICE_COLS = ['price','price_amount','price_currency','price_cny','price_source_name',
              'price_source_url','price_checked_at','price_match_status']
PRICE_VERIFICATION_EXCLUSIONS=Path(__file__).resolve().parents[2]/'output/motor-price-crawler-20261023/price-verification-exclusions.json'
PRICE_EVIDENCE_REVIEWS=PRICE_VERIFICATION_EXCLUSIONS.with_name('price-evidence-reviews.json')
PRICE_AUDIT_REVIEW=PRICE_VERIFICATION_EXCLUSIONS.with_name('price-review-needed.json')
PRICE_BASELINE=PRICE_VERIFICATION_EXCLUSIONS.parent.parent/'motor-prices-all-20261022/motor-all-after.json'
BAD = re.compile(r'\b(?:shaft|bearing|adapter|mount|screw|spare|replacement|combo|bundle|kit|geared|gearbox)\b|配件|图纸|议价|定金|订金|电调套装|减速箱', re.I)
PACK = re.compile(r'\b(?:pair|pareja|pack|pcs|pieces?|set of|[2-9]-?pack)\b|\b\d+\s*(?:pcs|pieces?|packs?|pairs?)\b|\b[2-9]\s+motors\b|CW\s*[/&+]\s*CCW\s+SET\b|[两二三四五六八十\d]+只[装/盒]|[两二三四五六八十\d]+\s*[个只]\s*[/／]\s*套|套装',re.I)
SKIP_URL = re.compile(r'logout|login|sign.?in|account|cart|checkout|wishlist|compare|review|contact|privacy|terms|\.pdf(?:$|\?)|\.(?:png|jpe?g|webp|zip|mp4)(?:$|\?)', re.I)
ALIASES = {'T-MOTOR':['T-MOTOR','TMOTOR','T MOTOR','TIGER MOTOR'], 'KDEDirect':['KDEDirect','KDE Direct'],
           'Tomcat':['Tomcat','Tom Cat'], 'E-flite':['E-flite'], 'Tp Power':['TP Power','TPPOWER'],
           'NeuMotors':['NeuMotors','NeuMotor','Neu Motors','Neu'], 'Cobra':['Cobra','Cobra Motors'],
           'EMAX':['EMAX','EMAX USA'], 'SunnySky':['SunnySky','Sunny Sky'],
           'HET(Typhoon)':['HET(Typhoon)','HET','HET-RC','Typhoon'],
           'FSD-Motor':['FSD-Motor','FSD Motor','FSD'], 'Mega Motor':['Mega Motor','Megamotor','Mega'],
           'Exceed RC':['Exceed RC','Exceed'], 'robbe ROXXY':['robbe ROXXY','ROXXY']}

def now(): return datetime.now(TZ).isoformat(timespec='seconds')
def resolve_link(base,href):
    p=urlparse(base)
    if p.hostname=='store.tmotor.com'and href.startswith('cn/'):
        return urljoin(p.scheme+'://'+p.netloc+'/',href)
    return urljoin(base,href)

def strip_specifications(title):
    return re.sub(r'\(\s*\d+(?:\.\d+)?\s*MM\s+SHAFT\s*\)',' ',title,flags=re.I)
@contextmanager
def price_write_lock():
    """Serialize snapshots and writes across independent crawl processes."""
    path=Path(__file__).resolve().parents[2]/'tmp/motor-price-write.lock'
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a+b')as f:
        f.seek(0,2)
        if f.tell()==0:f.write(b'0');f.flush()
        if os.name=='nt':
            import msvcrt
            while True:
                try:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1);break
                except OSError:time.sleep(.25)
            try:yield
            finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            fcntl.flock(f.fileno(),fcntl.LOCK_EX)
            try:yield
            finally:fcntl.flock(f.fileno(),fcntl.LOCK_UN)
def url_identity(url):
    p=urlparse(url);q=parse_qs(p.query)
    if p.hostname=='www.hacker-motor-shop.com'and q.get('a')==['article']and q.get('ProdNr'):
        return p.hostname+'|ProdNr='+q['ProdNr'][0]
    # Odoo adds category/pagination context to the same product link.
    # Only these navigation keys are ignored; variants and categories stay distinct.
    if p.hostname=='rc-innovations.es'and re.fullmatch(r'/(?:en/)?shop/[^/]+-\d+',p.path):
        q={k:v for k,v in q.items()if k not in ('page','category')}
        return p._replace(query=urlencode(sorted(q.items()),doseq=True),fragment='').geturl()
    # Sort order does not create another catalog or another product offer.
    if p.hostname=='www.rctech.de'and 'Sortierung'in q:
        q.pop('Sortierung')
        return p._replace(query=urlencode(sorted(q.items()),doseq=True),fragment='').geturl()
    return url

def non_product_reason(url):
    p=urlparse(url)
    if p.hostname=='www.hacker-motor-shop.com'and p.path.lower()in('/akkusuche.htm','/topfuel-eco-x.htm'):
        return 'Battery finder filter combinations, not motor products'
    if p.hostname=='www.bighobby.cz'and re.search(r':(?:moznosti-dopravy|dotaz|hlidat-cenu)/?$',p.path,re.I):
        return 'Shipping/contact/price-watch action, not a product offer'
    return None
def dump(path, value):
    path = Path(path); tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8'); tmp.replace(path)

@lru_cache(maxsize=100000)
def canonical(value):
    """Ignore KV only. Retain turns, gearing, series and generation suffixes."""
    s = html.unescape(str(value)).upper().replace('*',' ').replace('＝','=')
    s = re.sub(r'\bK\s*/\s*V\b','KV',s)
    s = re.sub(r'\bKV\s*[:=]?\s*\d+(?:\.\d+)?', ' ', s)
    s = re.sub(r'(?<![A-Z0-9])\d+(?:\.\d+)?\s*KV\b', ' ', s)
    s = re.sub(r'\bSPEC\b',' ',s)
    return re.sub(r'[^A-Z0-9.:]+','',s)

@lru_cache(maxsize=200)
def brand_pattern(brand):
    return re.compile(r'(?<![A-Z0-9])(?:'+'|'.join(re.escape(a)for a in ALIASES.get(brand,[brand]))+r')(?![A-Z0-9])',re.I)

def has_brand(text, brand):return bool(brand_pattern(brand).search(text))

@lru_cache(maxsize=100000)
def title_model(title, brand):
    s = strip_specifications(html.unescape(title)).upper()
    s = re.sub(r'(\d+(?:\.\d+)?\s*KV)\s*/\s*\d+(?:\.\d+)?\s*W\b',r'\1',s)
    s = re.sub(r'\bLIMITED\s+EDITION\b','LTD ED',s)
    s = re.sub(r'\b(F3A|F3P)\s+EDITION\b',r'\1',s)
    s = re.sub(r'\((?:PARK|POWER|SPEED)\s*\d+\s*(?:EQUIV\.?|EQUIVALENT)\)', ' ', s)
    s = re.sub(r'\(\s*\d+(?:\.\d+)?\s*W\s*\)', ' ', s)
    s = re.sub(r'\b\d+N\d+P\b|\b\d+\s*POLES?\b',' ',s)
    # BL abbreviates brushless only in the explicit descriptive phrase.
    # An isolated BL may be part of a model/series and must stay.
    s = re.sub(r'\bBL[\s-]+MOTORS?\b',' ',s)
    if brand=='Mega Motor':s=re.sub(r'\bSENSORLESS\b',' ',s)
    if brand=='robbe ROXXY':s=re.sub(r'\bBL\s+(?:OUTRUNNER|INRUNNER)\b',' ',s)
    if brand=='E-flite':
        # Horizon appends the installed connector size after the motor identity.
        # Only this terminal description is removed, not shaft/version/package text.
        s = re.sub(r'[,\:]\s*\d+(?:\.\d+)?\s*MM\s+BULLET(?:\s+CONNECTORS?)?\s*$',' ',s)
    for a in sorted(ALIASES.get(brand,[brand]), key=len, reverse=True):
        s = re.sub(r'(?<![A-Z0-9])'+re.escape(a.upper())+r'(?![A-Z0-9])',' ',s)
    # Only harmless descriptions; version / winding / special edition stays.
    s = re.sub(r'\b(?:BRUSHLESS|OUTRUNNERS?|INRUNNERS?|MULTIROTOR|MULTI-ROTOR|MULTICOPTER|HELICOPTER|MOTOR[S]?|ELECTRIC|AIRPLANE|AIRCRAFT|SERIES|FOR|RC|MODEL|MODELS|KV\s*[:=]?\s*\d+(?:\.\d+)?)\b',' ',s)
    s = re.sub(r'无刷|外转子|内转子|电机|马达',' ',s)
    if brand=='Turnigy':
        s=re.sub(r'\bAERODRIVE\b',' ',s)
        s=re.sub(r'(ROTOMAX\s+\d+)CC\s+SIZE\b',r'\1',s)
    return canonical(s)

def money(value):
    try:
        # JSON/schema values must be unambiguous; do not guess decimal commas.
        d = Decimal(str(value).strip())
        return d if d.is_finite() and d > 0 else None
    except (InvalidOperation, TypeError, ValueError): return None

@lru_cache(maxsize=8)
def _price_exclusions(path,mtime_ns,size):
    data=json.loads(Path(path).read_text(encoding='utf-8'))
    return {str(q['num']):q for q in (data if isinstance(data,list)else data['records'])}

@lru_cache(maxsize=4)
def _baseline_quotes(path,mtime_ns,size):
    return {(str(q['num']),money(q.get('price_cny')),q.get('price_source_url'))
            for q in json.loads(Path(path).read_text(encoding='utf-8'))if money(q.get('price_cny'))}

def price_review_reason(row,include_audit=True):
    """A review applies only to the exact saved quote, never a later replacement."""
    if not row.get('num'):return None
    if include_audit and PRICE_AUDIT_REVIEW.exists():
        stat=PRICE_AUDIT_REVIEW.stat()
        q=_price_exclusions(str(PRICE_AUDIT_REVIEW),stat.st_mtime_ns,stat.st_size).get(str(row['num']))
        if q and q.get('price_cny')and q['url']==row.get('price_source_url')and money(q['price_cny'])==money(row.get('price_cny')):
            return q['reason']
    if PRICE_VERIFICATION_EXCLUSIONS.exists():
        stat=PRICE_VERIFICATION_EXCLUSIONS.stat()
        q=_price_exclusions(str(PRICE_VERIFICATION_EXCLUSIONS),stat.st_mtime_ns,stat.st_size).get(str(row['num']))
        if q and q['url']==row.get('price_source_url')and money(q['price_cny'])==money(row.get('price_cny')):
            return q['reason']
    if (row.get('price_source_name')or'').startswith('淘宝'):
        # The fixed pre-collection snapshot is the task's accepted baseline.
        # Only an unchanged original quote is retained; new imports need review.
        if PRICE_BASELINE.exists():
            stat=PRICE_BASELINE.stat()
            if (str(row['num']),money(row.get('price_cny')),row.get('price_source_url'))in _baseline_quotes(str(PRICE_BASELINE),stat.st_mtime_ns,stat.st_size):return None
        approved=None
        if PRICE_EVIDENCE_REVIEWS.exists():
            stat=PRICE_EVIDENCE_REVIEWS.stat()
            approved=_price_exclusions(str(PRICE_EVIDENCE_REVIEWS),stat.st_mtime_ns,stat.st_size).get(str(row['num']))
        if not approved or approved['url']!=row.get('price_source_url')or money(approved['price_cny'])!=money(row.get('price_cny')):
            return 'Taobao quote needs a review of full product identity, selected price and saved detail evidence; search-list prices are insufficient.'
    return None

def approved_price(row):
    """Explicit user-approved evidence review for this exact saved quote."""
    if not row.get('num') or not money(row.get('price_cny')) or not PRICE_EVIDENCE_REVIEWS.exists():
        return False
    stat = PRICE_EVIDENCE_REVIEWS.stat()
    q = _price_exclusions(str(PRICE_EVIDENCE_REVIEWS), stat.st_mtime_ns, stat.st_size).get(str(row['num']))
    return bool(q and q.get('url') == row.get('price_source_url') and money(q.get('price_cny')) == money(row.get('price_cny')))

def verified_price(row):
    """Count approved quotes even when the source is cross-generation or came from an older import manifest."""
    if not money(row.get('price_cny')):
        return False
    if approved_price(row):
        return True
    return '代次差异' not in (row.get('price_source_name') or '') and not price_review_reason(row)

def walk_ld(value):
    if isinstance(value,list):
        for item in value: yield from walk_ld(item)
    elif isinstance(value,dict):
        yield value
        # Graph nodes, not arbitrary related/recommended products.
        if '@graph' in value: yield from walk_ld(value['@graph'])

def price_offers(product):
    offers=product.get('offers',[])
    if isinstance(offers,dict):offers=[offers]
    for o in offers:
        if not isinstance(o,dict):continue
        typ=o.get('@type','Offer')
        if isinstance(typ,list):typ=' '.join(typ)
        if 'AggregateOffer' in typ or 'lowPrice'in o or 'highPrice'in o:continue
        amount=money(o.get('price'));currency=str(o.get('priceCurrency','')).upper()
        if amount and re.fullmatch('[A-Z]{3}',currency):
            availability=str(o.get('availability')or'').lower()
            yield dict(amount=str(amount),currency=currency,available=None if not availability else 'outofstock'not in availability)

def extract_products(body, url):
    """Product-scoped offers only; never borrow a recommendation's price."""
    b=BeautifulSoup(body,'html.parser');out=[]
    for script in b.select('script[type="application/ld+json"]'):
        try:nodes=list(walk_ld(json.loads(script.string or script.get_text())))
        except (ValueError,TypeError):continue
        for p in nodes:
            types=p.get('@type',[]);types=[types]if isinstance(types,str)else types
            if 'Product'not in types:continue
            name=p.get('name');brand=p.get('brand','')
            if isinstance(brand,dict):brand=brand.get('name','')
            if not isinstance(name,str):continue
            ident=urljoin(url,str(p.get('url')or p.get('@id')or url))
            if urlparse(ident).hostname != urlparse(url).hostname:continue
            for offer in price_offers(p):out.append(dict(offer,title=name,vendor=str(brand),url=ident,method='jsonld_product_offer'))
    # Microdata on an actual Product, scoped before selecting price.
    for p in b.select('[itemtype$="/Product"]'):
        def own(selector):
            return next((n for n in p.select(selector)
                         if n.find_parent(attrs={'itemtype':re.compile(r'/Product$')}) is p),None)
        n=own('[itemprop="name"]');o=own('[itemprop="offers"]')
        if not n or not o:continue
        title=n.get('content')or n.get_text(' ',strip=True)
        am=o.select_one('[itemprop="price"]');cu=o.select_one('[itemprop="priceCurrency"]')
        if am and cu:
            a=money(am.get('content')or am.get_text(strip=True));c=cu.get('content')or cu.get_text(strip=True)
            link=own('[itemprop="url"]')
            ident=(link.get('href')or link.get('content'))if link else None
            # Some related-product cards put the identity only on the name's
            # anchor. They must not inherit the current detail page's URL.
            if not ident:
                anchor=n if n.name=='a'and n.get('href')else n.find('a',href=True)
                if not anchor:
                    anchor=next((a for a in n.parents if a.name=='a'and a.get('href')and p in a.parents),None)
                ident=anchor.get('href')if anchor else None
            if not ident:
                hs=b.find_all('h1')
                if len(hs)!=1 or hs[0].get_text(' ',strip=True)!=title:continue
                ident=url
            ident=urljoin(url,ident)
            stock=o.select_one('[itemprop="availability"]')
            availability=(stock.get('href')or stock.get('content')or stock.get_text())if stock else ''
            available=None if not availability else 'outofstock'not in availability.lower()
            if urlparse(url).hostname=='rc-innovations.es'and re.search(r'\bSIN\s+STOCK\b',p.get_text(' ',strip=True),re.I):available=False
            if a and re.fullmatch('[A-Z]{3}',c)and urlparse(ident).hostname==urlparse(url).hostname:
                out.append(dict(title=title,vendor='',amount=str(a),currency=c,url=ident,method='microdata_product_offer',available=available))
    # OpenGraph product metadata is page-level, with one unambiguous h1.
    hs=b.find_all('h1');am=b.select_one('meta[property="product:price:amount"],meta[property="og:price:amount"]')
    cu=b.select_one('meta[property="product:price:currency"],meta[property="og:price:currency"]')
    if len(hs)==1 and am and cu and money(am.get('content')):
        out.append(dict(title=hs[0].get_text(' ',strip=True),vendor='',amount=str(money(am['content'])),currency=cu['content'],url=url,method='opengraph_product_price',available=None))
    if urlparse(url).hostname=='www.kopterworx.com'and len(hs)==1:
        stock_box=b.select_one('.product-info-main .stock')
        if stock_box and re.search(r'out of stock|not available',stock_box.get_text(' ',strip=True),re.I):
            for product in out:
                if product['title']==hs[0].get_text(' ',strip=True):product['available']=False
    base=b.find('base',href=True)
    linkbase=urljoin(url,base['href']) if base else url
    if urlparse(linkbase).hostname!=urlparse(url).hostname:linkbase=url
    return out,[(resolve_link(linkbase,a['href']),a.get_text(' ',strip=True))for a in b.find_all('a',href=True)]

def site_products(body,url):
    """Explicit, product-card-scoped adapters for sites without schema offers."""
    host=urlparse(url).hostname
    if host=='www.scorpionsystem.com':
        b=BeautifulSoup(body,'html.parser');h=b.find('h1');price=b.select_one('#productPrice')
        currency=b.select_one('select[name="setCurrency"] option[selected]')
        if not h or not price or not currency or not money(price.get('data-value')):return []
        title=h.get_text(' ',strip=True);stock=b.select_one('.product__backorder')
        return [dict(title=title,vendor='Scorpion',amount=str(money(price['data-value'])),
                     currency=currency.get('value'),url=url,method='scorpion_detail_selected_currency',
                     available=not bool(stock and re.search(r'out of stock|back.?order',stock.get_text(),re.I)))]
    if host in ('www.rctimer.com','shop.dualsky.com'):
        currencies=set(re.findall(r'"currency"\s*:\s*"([A-Z]{3})"',body))
        if len(currencies)!=1:return []
        b=BeautifulSoup(body,'html.parser');out=[];currency=currencies.pop()
        for card in b.select('.prod_box'):
            a=card.select_one('.pro_name a[title][href]');price=card.select_one('.pro_price .price_data.PriceColor')
            if not a or not price or not money(price.get('data')):continue
            out.append(dict(title=a['title'],vendor='RCTimer'if host=='www.rctimer.com'else'Dualsky',
                            amount=str(money(price['data'])),currency=currency,url=urljoin(url,a['href']),
                            method='manufacturer_product_card',available=None))
        return out
    if urlparse(url).hostname not in ('hobbyking.com','www.hobbyking.com'):return []
    b=BeautifulSoup(body,'html.parser');out=[]
    for card in b.select('a.hbk-product-card[href]'):
        n=card.select_one('[class*="productName"]')
        price=card.select_one('[class*="productPrice"]')
        if not n or not price:continue
        text=price.get_text(' ',strip=True)
        m=re.fullmatch(r'(HK\$|US\$|USD|EUR|€|GBP|£)\s*([0-9,]+\.[0-9]{2})',text)
        if not m:continue
        c={'HK$':'HKD','US$':'USD','USD':'USD','EUR':'EUR','€':'EUR','GBP':'GBP','£':'GBP'}[m[1]]
        out.append(dict(title=n.get_text(' ',strip=True),vendor='',amount=m[2].replace(',',''),currency=c,
                        url=urljoin(url,card['href']),method='hobbyking_product_card',available=None))
    return out

def corroborated_models(products,body,url):
    """Normalize a bare RPM/V suffix only when the detail page proves its meaning."""
    if urlparse(url).hostname=='dronesvision.net':
        b=BeautifulSoup(body,'html.parser');h=b.select_one('h1.product_title');detail=b.select_one('#tab-description')
        title=h.get_text(' ',strip=True)if h else ''
        m=re.fullmatch(r'Tiger Motor T-Motor MT Series (MT4008)-(\d+) (\d+)kv',title,re.I)
        tags={a.get_text(' ',strip=True).upper()for a in b.select('.product_meta .tagged_as a')}
        kv=re.search(r'\bKV[\s.…·:]+(\d+)\b',detail.get_text(' ',strip=True))if detail else None
        # This seller explicitly tags the base model and KV. Do not infer this
        # alias from the numeric winding suffix alone, or on other merchants.
        if m and {m[1].upper(),m[3]+'KV','T-MOTOR'}<=tags and kv and kv[1]==m[3]:
            return [dict(p,verified_model_titles=['T-Motor '+m[1]+' KV'+m[3]],
                         model_evidence='Product model tag '+m[1]+'; KV tag and specification '+m[3]+' agree; original winding suffix -'+m[2]+' retained in title')
                    if p['title'].strip()==title else p for p in products]
        return products
    if urlparse(url).hostname=='store.tmotor.com':
        h=BeautifulSoup(body,'html.parser').find('h1')
        if h and PACK.search(h.get_text(' ',strip=True)):
            # The manufacturer's schema can omit the quantity shown in its h1.
            return [dict(p,pack_evidence=h.get_text(' ',strip=True))for p in products]
        return products
    if urlparse(url).hostname=='www.leomotion.com'and re.search(r'/produkt/l\d{4}-',url):
        b=BeautifulSoup(body,'html.parser');h=b.find('h1')
        if not h:return products
        title=h.get_text(' ',strip=True);out=[]
        # Own-brand L-series sold by Leomotion; schema names the OEM, Neutronics.
        if not re.fullmatch(r'L\d{4}-\d{3,5}(?:-V\d+)?',title,re.I):return products
        for p in products:
            if p['title'].strip()==title and p.get('vendor')=='Neutronics Enterprises, Inc.':
                p=dict(p,original_vendor=p['vendor'],vendor='Leomotion',
                       brand_evidence='Official Leomotion L-series product page; schema identifies OEM Neutronics')
                m=re.fullmatch(r'(L\d{4})-(\d{3,5})',title,re.I)
                kv=re.search(r'\bKv\s+([\d\u2019\x27 ]+)\s+U/V\s+Kv\b',b.get_text(' ',strip=True))
                if m and kv and int(re.sub(r'\D','',kv[1]))==int(m[2]):
                    p['verified_model_titles']=[m[1]+' KV'+m[2]]
                    p['model_evidence']='Official detail specification: Kv '+kv[1]+' U/V'
            out.append(p)
        return out
    if urlparse(url).hostname not in ('torcster.de','natterer-modellbau.de'):return products
    b=BeautifulSoup(body,'html.parser');h=b.find('h1')
    if not h:return products
    title=h.get_text(' ',strip=True)
    m=re.fullmatch(r'(Torcster Brushless (?:Gold|Blue|Black|Purple) [A-Z]\d+[A-Z]?/\d+)-(\d+)\s+\d+(?:[.,]\d+)?g',title,re.I)
    text=b.get_text(' ',strip=True)
    if not m or 'Leerlaufdrehzahl/Volt'not in text:return products
    kv=re.search(r'U/min-1\*?\s*(?:ca\.?\s*)?(\d+)',text)
    if not kv or kv[1]!=m[2]:return products
    out=[]
    for p in products:
        if p['title'].strip()==title:
            p=dict(p,original_title=title,title=m[1]+' KV'+m[2],
                   model_evidence='Detail specification: no-load RPM/Volt = '+kv[1])
        out.append(p)
    return out

class Database:
    def __init__(self):
        self.name=os.getenv('RFLYSIM_DB_NAME','bdm258386620_db')
        self.exe=os.getenv('RFLYSIM_MYSQL_EXE',r'C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe')
    def query(self,sql):
        env=dict(os.environ);env['MYSQL_PWD']=env.get('RFLYSIM_DB_PASSWORD','')
        cmd=[self.exe,'-h',env.get('RFLYSIM_DB_HOST','127.0.0.1'),'-u',env.get('RFLYSIM_DB_USER','root'),'--default-character-set=utf8','--batch','--raw','--skip-column-names',self.name]
        p=subprocess.run(cmd,input=sql.encode('utf-8'),capture_output=True,env=env,timeout=90)
        if p.returncode:raise RuntimeError(p.stderr.decode('utf-8',errors='replace')[:1000])
        return p.stdout.decode('utf-8').splitlines()
    def rows(self):
        cols=[s.split('\t')[0]for s in self.query('SHOW COLUMNS FROM motor;')]
        data=[dict(zip(cols,[None if v=='NULL'else v for v in s.split('\t')]))for s in self.query('SELECT * FROM motor ORDER BY num;')]
        return cols,data

class Crawler:
    def __init__(self,args):
        self.args=args;self.root=Path(args.output).resolve();self.root.mkdir(parents=True,exist_ok=True)
        self.evidence=self.root/'evidence';self.evidence.mkdir(exist_ok=True)
        self.state=sqlite3.connect(self.root/'crawl-state.sqlite3',check_same_thread=False)
        self.lock=threading.RLock();self.host_locks=defaultdict(threading.Lock);self.next_time={};self.robots={};self.local=threading.local()
        self.state.executescript('''CREATE TABLE IF NOT EXISTS pages(url TEXT PRIMARY KEY, source TEXT, depth INTEGER, status TEXT DEFAULT 'pending', error TEXT, fetched_at TEXT, evidence TEXT, sha256 TEXT);
        CREATE TABLE IF NOT EXISTS products(key TEXT PRIMARY KEY, source TEXT, evidence_url TEXT, data TEXT);
        CREATE TABLE IF NOT EXISTS hosts(host TEXT PRIMARY KEY, until_time REAL, reason TEXT);
        CREATE TABLE IF NOT EXISTS searches(brand TEXT,model TEXT,url TEXT,status TEXT,PRIMARY KEY(brand,model));''')
        if 'priority' not in [r[1]for r in self.state.execute('PRAGMA table_info(pages)')]:
            self.state.execute('ALTER TABLE pages ADD COLUMN priority INTEGER DEFAULT 0');self.state.commit()
        self.sources=json.loads(Path(args.sources).read_text(encoding='utf-8'))['sources']
        self.byname={s['name']:s for s in self.sources}
        if len(self.byname)!=len(self.sources):raise ValueError('Duplicate source name')
        self.db=Database();self.cols,self.data=self.db.rows()
        self.missing=[r for r in self.data if not money(r['price_cny'])]
        self.index=defaultdict(list)
        for r in self.missing:self.index[(r['brand'],canonical(r['type']))].append(r)
        self.models_by_brand=defaultdict(set)
        for brand,model in self.index:
            if model:self.models_by_brand[brand].add(model)
        self.allbrands=sorted({r['brand']for r in self.data})
        self.fx={};self.visited=0;self.link_patterns={}

    def coverage(self):
        rows=self.db.rows()[1];total=len(rows);priced=sum(verified_price(r)for r in rows)
        raw_priced=sum(bool(money(r['price_cny']))for r in rows);target=math.ceil(total*self.args.target_coverage)
        progress=dict(checked_at=now(),total=total,priced=priced,target=target,
                      raw_priced=raw_priced,excluded_unverified_prices=raw_priced-priced,
                      excluded_reference_prices=sum(bool(money(r['price_cny']))and '代次差异'in(r.get('price_source_name')or'')for r in rows),
                      coverage=priced/total,remaining_to_target=max(0,target-priced),reached=priced>=target)
        dump(self.root/'coverage-progress.json',progress)
        return progress

    def checkpoint(self):
        candidates=self.candidates();added=self.apply(candidates)if self.args.apply else 0
        self.report(added,candidates)
        progress=self.coverage();print(json.dumps(dict(event='coverage_checkpoint',**progress),ensure_ascii=False),flush=True)
        # Refresh only after writes so subsequent batches exclude already priced rows.
        if added:
            self.cols,self.data=self.db.rows();self.missing=[r for r in self.data if not money(r['price_cny'])]
            self.index.clear();self.models_by_brand.clear()
            for r in self.missing:
                m=canonical(r['type']);self.index[(r['brand'],m)].append(r)
                if m:self.models_by_brand[r['brand']].add(m)
            self.link_patterns.clear();self.target_link.cache_clear()
        return progress['reached']

    def session(self):
        if not hasattr(self.local,'session'):
            self.local.session=requests.Session();self.local.session.headers.update({'User-Agent':'MotorPriceResearch/1.0 (public product prices; respects robots.txt)','Accept-Language':'en-US,en;q=0.8,zh-CN;q=0.5'})
        return self.local.session

    def http(self,url,robots=True):
        host=urlparse(url).netloc
        with self.host_locks[host]:
            with self.lock:r=self.state.execute('SELECT until_time,reason FROM hosts WHERE host=?',(host,)).fetchone()
            if r and r[0]>time.time():raise RuntimeError('host_cooldown: '+r[1])
            if robots and host not in self.robots:
                ru=urlparse(url)._replace(path='/robots.txt',params='',query='',fragment='').geturl()
                rp=RobotFileParser();rp.set_url(ru)
                rr=self.session().get(ru,timeout=(8,18))
                if rr.status_code in (401,403,429,503):self.pause(host,rr.status_code,rr.headers.get('Retry-After'));raise RuntimeError('robots_unavailable_http_'+str(rr.status_code))
                if rr.status_code==404:rp.parse(['User-agent: *','Allow: /'])
                else:rr.raise_for_status();rp.parse(rr.text.splitlines())
                self.robots[host]=rp
            if robots and not self.robots[host].can_fetch('MotorPriceResearch',url):raise RuntimeError('robots_disallowed')
            delay=max(self.args.delay,(self.robots[host].crawl_delay('MotorPriceResearch')or self.robots[host].crawl_delay('*')or 0))if robots else self.args.delay
            remain=self.next_time.get(host,0)-time.monotonic()
            if remain>0:time.sleep(remain)
            self.next_time[host]=time.monotonic()+delay
            response=self.session().get(url,timeout=(8,22))
            if response.status_code in (401,403,429,503):self.pause(host,response.status_code,response.headers.get('Retry-After'))
            response.raise_for_status()
            if len(response.content)>12_000_000:raise RuntimeError('response_too_large')
            if response.encoding in (None,'ISO-8859-1'):response.encoding=response.apparent_encoding
            body=response.text
            if re.search(r'<title[^>]*>[^<]*(?:captcha|access denied|just a moment|登录|安全验证)',body,re.I):
                self.pause(host,'login_or_challenge');raise RuntimeError('login_or_challenge')
            sha=hashlib.sha256(response.content).hexdigest();filename=hashlib.sha256(url.encode()).hexdigest()+'.body'
            (self.evidence/filename).write_bytes(response.content)
            dump(self.evidence/(filename+'.json'),{'url':url,'final_url':response.url,'retrieved_at':now(),'sha256':sha,'encoding':response.encoding})
            return body,str(self.evidence/filename),sha

    def pause(self,host,reason,retry=None):
        seconds=max(86400,int(retry))if retry and retry.isdigit()else 86400
        with self.lock:
            self.state.execute('INSERT OR REPLACE INTO hosts VALUES(?,?,?)',(host,time.time()+seconds,str(reason)));self.state.commit()

    def retry_expired_hosts(self):
        """One public-page retry per host after its recorded HTTP cooldown ends.

        Keep robots denials, login/challenge pages and TLS failures untouched.
        This only changes the local queue; http() still checks robots and pauses.
        """
        stamp=time.time();selected=[];seen=set()
        for url,source,error in self.state.execute("SELECT url,source,error FROM pages WHERE status='blocked' ORDER BY depth,rowid").fetchall():
            host=urlparse(url).netloc
            if host in seen or source not in self.byname:continue
            if not re.search(r'robots_unavailable_http_(?:403|429)|(?:403|429) Client Error',error or''):continue
            if re.search(r'robots_disallowed|login|challenge',error or'',re.I):continue
            cooldown=self.state.execute('SELECT until_time,reason FROM hosts WHERE host=?',(host,)).fetchone()
            if not cooldown or cooldown[0]>stamp:continue
            selected.append(dict(url=url,source=source,previous_error=error,previous_cooldown=cooldown[0],previous_reason=cooldown[1]))
            seen.add(host)
        if selected:
            dump(self.root/('expired-host-retry-'+datetime.now(TZ).strftime('%Y%m%d-%H%M%S')+'.json'),dict(queued_at=now(),pages=selected))
            for item in selected:
                self.state.execute("UPDATE pages SET status='pending',priority=MIN(priority,-250) WHERE url=? AND status='blocked'",(item['url'],))
            self.state.commit()
        return len(selected)

    def enqueue(self,url,source,depth=0,priority=0):
        url=urldefrag(url)[0];p=urlparse(url)
        if p.scheme not in ('http','https')or SKIP_URL.search(url)or len(url)>1500 or non_product_reason(url):return
        if p.hostname=='hobbyking.com'and '/electric-motors/'in p.path:priority=min(priority,-45)
        with self.lock:
            old=self.state.execute('SELECT priority FROM pages WHERE url=?',(url,)).fetchone()
            if old and old[0]<=priority:return
            self.state.execute('INSERT OR IGNORE INTO pages(url,source,depth,priority)VALUES(?,?,?,?)',(url,source,depth,priority))
            self.state.execute('UPDATE pages SET priority=MIN(priority,?) WHERE url=?',(priority,url));self.state.commit()

    def record(self,p,url,source):
        if not p.get('title')or not money(p.get('amount')):return
        p=dict(p,source_name=source,evidence_url=url)
        key=hashlib.sha256((source+'|'+url+'|'+json.dumps(p,sort_keys=True)).encode()).hexdigest()
        with self.lock:self.state.execute('INSERT OR IGNORE INTO products VALUES(?,?,?,?)',(key,source,url,json.dumps(p,ensure_ascii=False)))

    def event(self,value):
        line=json.dumps(dict(at=now(),**value),ensure_ascii=False)
        with self.lock:
            with(self.root/'crawl-events.jsonl').open('a',encoding='utf-8')as f:f.write(line+'\n')
        if value.get('status')!='done' or self.visited%25==0:print(line,flush=True)

    def discover_links(self,url,name,depth,links):
        s=self.byname[name];host=urlparse(url).hostname;current=urlparse(url)
        if depth>=self.args.depth:return
        for u,t in links:
            p=urlparse(u)
            if p.hostname!=host:continue
            target=self.target_link(name,t)
            # Follow real pagination hrefs; page-number anchors have no motor keyword.
            pagination=(p.path==current.path and p.query!=current.query and
                        bool(re.search(r'(?:^|&)(?:page|p|offset|start)=\d+',p.query)))
            relevant=re.search(r'motor|brushless|outrunner|inrunner|antrieb|电机|马达',p.path+' '+t,re.I)
            if host=='neuracing.us'and re.search(r'^/product(?:-category)?/',p.path):relevant=True
            if host=='www.leomotion.com'and re.search(r'/de/(?:kategorie|produkt)/l\d',p.path):relevant=True
            if relevant or target or pagination or(depth==0 and re.search(r'/shop/?$|/catalog/?$|/products/?$',p.path)):
                priority=-55 if pagination else -30 if target else -10 if re.search(r'/products/|/produkt/|a=article',u)else 0
                # Listing pagination is at the same discovery depth as its first page.
                self.enqueue(u,name,depth if pagination else depth+1,priority)

    @lru_cache(maxsize=80000)
    def target_link(self,name,text):
        if name not in self.link_patterns:
            s=self.byname[name]
            models={m for b in s.get('brands',[s.get('brand')])for m in self.models_by_brand[b]if len(m)>=5}
            self.link_patterns[name]=re.compile('|'.join(map(re.escape,sorted(models,key=len,reverse=True))))if models else None
        pattern=self.link_patterns[name]
        return bool(pattern and pattern.search(canonical(text)))

    def process(self,job):
        url,name,depth=job;s=self.byname[name];host=urlparse(url).hostname
        try:
            body,file,sha=self.http(url)
            with self.lock:self.state.execute('UPDATE pages SET status=?,fetched_at=?,evidence=?,sha256=?,error=NULL WHERE url=?',('done',now(),file,sha,url));self.state.commit()
            if '/products.json?'in url:
                products=json.loads(body)['products']
                currency=s.get('currency')
                if not currency:
                    # Shopify JSON omits currency. Require explicit verification.
                    products=[]
                for p in products:
                    if not re.search(r'motor|brushless|antrieb',str(p.get('product_type',''))+' '+p['title'],re.I):continue
                    for v in p['variants']:
                        title=p['title']
                        # Any SKU option besides KV needs explicit matching.
                        vt=v['title']
                        if vt!='Default Title'and not re.fullmatch(r'(?:KV\s*)?\d+(?:\s*KV)?',vt,re.I):title+=' '+vt
                        self.record(dict(title=title,vendor=p['vendor'],amount=v['price'],currency=currency,url=urljoin(s['url'],'/products/'+p['handle']),method='shopify_variant',available=v.get('available'),observed_variant=vt),url,name)
                if len(json.loads(body)['products'])==250:
                    page=int(parse_qs(urlparse(url).query)['page'][0]);self.enqueue(urljoin(s['url'],'/products.json?'+urlencode({'limit':250,'page':page+1})),name,depth,-50)
            elif '/wp-json/wc/store/v1/products?'in url:
                products=json.loads(body)
                if not isinstance(products,list):raise ValueError('Woo products must be a list')
                for p in products:
                    pr=p.get('prices',{})
                    if p.get('type')=='variable' or pr.get('price_range'):continue
                    a=money(pr.get('price'))
                    if not a:continue
                    self.record(dict(title=html.unescape(p['name']),vendor='',amount=str(a/(Decimal(10)**pr['currency_minor_unit'])),currency=pr['currency_code'],url=p['permalink'],method='woo_product',available=p.get('is_in_stock')),url,name)
                if len(products)==100:
                    page=int(parse_qs(urlparse(url).query)['page'][0]);self.enqueue(urljoin(s['url'],'/wp-json/wc/store/v1/products?'+urlencode({'per_page':100,'page':page+1})),name,depth)
            else:
                products,ls=extract_products(body,url)
                products+=site_products(body,url)
                products=corroborated_models(products,body,url)
                for p in products:self.record(p,url,name)
                self.discover_links(url,name,depth,ls)
            with self.lock:self.state.commit()
            self.event({'source':name,'url':url,'status':'done'})
        except Exception as e:
            reason=str(e)[:450]
            with self.lock:self.state.execute('UPDATE pages SET status=?,error=?,fetched_at=? WHERE url=?',('blocked'if any(x in reason for x in ['403','429','401','cooldown','robots','challenge'])else'error',reason,now(),url));self.state.commit()
            self.event({'source':name,'status':'unavailable','reason':reason})

    def seed(self):
        for s in self.sources:
            if self.args.brands and not set(s.get('brands',[s.get('brand')]))&set(self.args.brands):continue
            self.enqueue(s['url'],s['name'],priority=-100)
            for url in s.get('seed_urls',[]):self.enqueue(url,s['name'],priority=-50)
            if s.get('adapter')=='shopify'and s.get('currency'):
                self.enqueue(urljoin(s['url'],'/products.json?limit=250&page=1'),s['name'],priority=-99)
            if s.get('adapter')=='woo':self.enqueue(urljoin(s['url'],'/wp-json/wc/store/v1/products?per_page=100&page=1'),s['name'])
        if self.args.seed_catalog:
            # Old catalog links are discovery hints only. Fetch fresh price evidence.
            for file in Path(self.args.seed_catalog).glob('*crawl.json'):
                pages=json.loads(file.read_text(encoding='utf-8'))
                for page in pages:
                    for s in self.sources:
                        if urlparse(page.get('url','')).hostname!=urlparse(s['url']).hostname:continue
                        models=set().union(*(self.models_by_brand[b] for b in s.get('brands',[s.get('brand')])))
                        for u,t in page.get('links',[]):
                            text_model=canonical(t)
                            if urlparse(u).hostname==urlparse(s['url']).hostname and any(m in text_model for m in models):self.enqueue(u,s['name'],1,-30)
        if self.args.retry_errors:
            self.state.execute("UPDATE pages SET status='pending' WHERE status='error'");self.state.commit()

    def crawl(self):
        self.seed()
        count=Counter();last_checkpoint=0
        if self.coverage()['reached']:return
        done_ids={url_identity(u)for u, in self.state.execute("SELECT url FROM pages WHERE status='done'")}
        # Preserve already queued non-product actions with an explicit reason.
        excluded=[(reason,u)for u, in self.state.execute("SELECT url FROM pages WHERE status='pending'").fetchall()
                  if (reason:=non_product_reason(u))]
        if excluded:
            self.state.executemany("UPDATE pages SET status='excluded_non_product',error=? WHERE url=? AND status='pending'",excluded)
            self.state.commit()
        with ThreadPoolExecutor(max_workers=self.args.workers)as pool:
            futures={};active_hosts=set()
            while self.visited<self.args.max_pages or futures:
                checkpoint_due=self.args.checkpoint_pages and self.visited-last_checkpoint>=self.args.checkpoint_pages
                if checkpoint_due and not futures:
                    if self.checkpoint():break
                    last_checkpoint=self.visited;checkpoint_due=False
                with self.lock:
                    pending=self.state.execute("SELECT url,source,depth,priority,rowid FROM pages WHERE status='pending'").fetchall()
                    paused={h for h,t in self.state.execute('SELECT host,until_time FROM hosts')if t>time.time()}
                jobs=[r[:3]for r in sorted(pending,key=lambda r:(count[urlparse(r[0]).netloc],r[3],r[2],r[4]))]
                eligible=[];hosts=set(active_hosts)
                for j in jobs:
                    if checkpoint_due or len(futures)+len(eligible)>=self.args.workers or self.visited+len(eligible)>=self.args.max_pages:break
                    if j[1]not in self.byname:continue
                    if url_identity(j[0])in done_ids:
                        with self.lock:self.state.execute("UPDATE pages SET status='duplicate' WHERE url=?",(j[0],));self.state.commit()
                        continue
                    if self.args.brands and not set(self.byname[j[1]].get('brands',[self.byname[j[1]].get('brand')]))&set(self.args.brands):continue
                    h=urlparse(j[0]).netloc
                    if h in hosts or count[h]>=self.args.per_host:continue
                    if h in paused:continue
                    eligible.append(j);hosts.add(h)
                for j in eligible:
                    with self.lock:self.state.execute("UPDATE pages SET status='running' WHERE url=?",(j[0],));self.state.commit()
                    host=urlparse(j[0]).netloc;count[host]+=1;self.visited+=1
                    active_hosts.add(host);futures[pool.submit(self.process,j)]=j
                if not futures:break
                completed,_=wait(futures,timeout=1,return_when=FIRST_COMPLETED)
                for f in completed:
                    j=futures.pop(f);f.result();active_hosts.discard(urlparse(j[0]).netloc)
                    with self.lock:r=self.state.execute('SELECT status FROM pages WHERE url=?',(j[0],)).fetchone()
                    if r and r[0]=='done':done_ids.add(url_identity(j[0]))

    def candidates(self):
        # Current reference rates, not silently reusing yesterday's cached FX.
        try:
            body,_,_=self.http('https://api.frankfurter.dev/v1/latest?base=CNY',robots=False)
            fx=json.loads(body);self.fx={'CNY':Decimal(1),**{c:Decimal(1)/Decimal(str(v))for c,v in fx['rates'].items()}}
            dump(self.root/'exchange-rate.json',fx)
        except Exception as e:
            dump(self.root/'exchange-rate-error.json',{'checked_at':now(),'error':str(e)})
            self.fx={'CNY':Decimal(1)}
        hits=defaultdict(list);rejected=Counter();microdata_evidence={}
        for _,source,url,raw in self.state.execute('SELECT * FROM products'):
            if source not in self.byname:continue
            p=json.loads(raw);s=self.byname[source];title=p['title']
            if BAD.search(strip_specifications(title))or PACK.search(title)or PACK.search(p.get('pack_evidence','')):rejected['accessory_bundle_or_pack']+=1;continue
            brands=s.get('brands',[s.get('brand')])
            if not brands or brands==[None]:brands=self.allbrands
            matched=[]
            for brand in brands:
                # Retailer domains alone never establish a manufacturer's name.
                vendor=p.get('vendor','').strip()
                if vendor and not has_brand(vendor,brand):continue
                single=len(brands)==1 and s.get('brand')==brand and s.get('brand_authoritative',False)
                if s.get('brand_model_pattern') and re.match(s['brand_model_pattern'],title,re.I):single=True
                if not single and not has_brand(title+' '+p.get('vendor',''),brand):continue
                for model_title in [title]+p.get('verified_model_titles',[]):
                    model=title_model(model_title,brand)
                    for r in self.index.get((brand,model),[]):matched.append((r,model))
            if not matched:rejected['no_exact_brand_model']+=1;continue
            if p.get('method')=='microdata_product_offer':
                # Old cached observations may predate scope/link repairs.
                # Revalidate only matching observations, without merchant HTTP.
                evidence=p.get('evidence_url',url)
                if evidence not in microdata_evidence:
                    page=self.state.execute("SELECT evidence,sha256 FROM pages WHERE url=? AND status='done'",(evidence,)).fetchone()
                    supported=set()
                    if page and page[0]and Path(page[0]).exists():
                        raw=Path(page[0]).read_bytes()
                        if hashlib.sha256(raw).hexdigest()==page[1]:
                            meta=json.loads(Path(page[0]+'.json').read_text(encoding='utf-8'))
                            body=raw.decode(meta.get('encoding')or'utf-8',errors='replace')
                            for v in corroborated_models(extract_products(body,evidence)[0],body,evidence):
                                if v.get('method')=='microdata_product_offer':
                                    supported.add((v['title'],money(v['amount']),v['currency'],v['url']))
                    microdata_evidence[evidence]=supported
                if (title,money(p['amount']),p['currency'],p['url'])not in microdata_evidence[evidence]:
                    rejected['cached_offer_identity_not_supported']+=1;continue
            if p['currency']not in self.fx:rejected['no_verified_fx']+=1;continue
            for r,model in matched:
                cny=(Decimal(p['amount'])*self.fx[p['currency']]).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
                hits[r['num']].append(dict(p,num=r['num'],brand=r['brand'],database_type=r['type'],model=model,price_cny=str(cny),fx_date=fx.get('date') if p['currency']!='CNY' else None))
        candidates=[]
        for num,quotes in hits.items():
            # Prefer in-stock, then CNY. No lowest-price inference across models.
            q=sorted(quotes,key=lambda q:(q.get('available')is False,q['currency']!='CNY',q['source_name'],q['url']))[0]
            candidates.append(q)
        dump(self.root/'candidates.json',candidates);dump(self.root/'rejected-summary.json',dict(rejected));return candidates

    def reparse_cache(self):
        for i,(url,source,file) in enumerate(self.state.execute("SELECT url,source,evidence FROM pages WHERE status='done' AND evidence IS NOT NULL").fetchall(),1):
            s=self.byname.get(source)
            if not s or '.json?'in url or '/wp-json/'in url:continue
            if self.args.brands and not set(s.get('brands',[s.get('brand')]))&set(self.args.brands):continue
            meta=json.loads(Path(file+'.json').read_text(encoding='utf-8'))
            body=Path(file).read_bytes().decode(meta.get('encoding')or'utf-8',errors='replace')
            products,links=extract_products(body,url)
            for product in corroborated_models(products+site_products(body,url),body,url):self.record(product,url,source)
            if self.args.rediscover_cache:
                row=self.state.execute('SELECT depth FROM pages WHERE url=?',(url,)).fetchone()
                self.discover_links(url,source,row[0],links)
            self.state.commit()
            if i%100==0:print(json.dumps(dict(event='cache_reparsed',pages=i),ensure_ascii=False),flush=True)

    def apply(self,candidates):
        if not candidates:return 0
        with price_write_lock():return self._apply_locked(candidates)

    def _apply_locked(self,candidates):
        cols,before=self.db.rows();old={r['num']:r for r in before}
        batch=self.root/('batch-'+datetime.now(TZ).strftime('%Y%m%d-%H%M%S'));batch.mkdir()
        dump(batch/'motor-all-before.json',before);dump(batch/'planned-manifest.json',candidates)
        def sql(v):return 'NULL'if v is None else "'"+str(v).replace('\\','\\\\').replace("'","''")+"'"
        stamp=datetime.now(TZ).strftime('%Y-%m-%d %H:%M:%S');statements=['SET time_zone="+08:00";','LOCK TABLES motor WRITE,motor_price_observation WRITE;'];rollback=[];applied=[]
        for q in candidates:
            r=old[q['num']]
            if money(r['price_cny']):continue
            assert r['brand']==q['brand']and canonical(r['type'])==q['model']
            page=self.state.execute('SELECT evidence,sha256 FROM pages WHERE url=? AND status=?',(q['evidence_url'],'done')).fetchone()
            assert page and hashlib.sha256(Path(page[0]).read_bytes()).hexdigest()==page[1]
            source=q['source_name']+('（缺货公开标价）'if q.get('available')is False else'')
            assert len(source)<=120 and len(q['url'])<=1000 and re.fullmatch('[A-Z]{3}',q['currency'])
            values=[q['price_cny'],q['amount'],q['currency'],q['price_cny'],source,q['url'],stamp,'model_kv_ignored']
            guard=' AND '.join('`'+c+'` <=> '+sql(r[c])for c in cols)
            statements+=['UPDATE motor SET '+','.join('`'+c+'`='+sql(v)for c,v in zip(PRICE_COLS,values))+' WHERE '+guard+';','SELECT ROW_COUNT();']
            statements.append('INSERT INTO motor_price_observation(motor_num,brand,model,amount,currency,price_cny,source_name,source_url,match_method,checked_at) SELECT num,brand,type,price_amount,price_currency,price_cny,price_source_name,price_source_url,\'crawler_exact_model_kv_ignored\',price_checked_at FROM motor WHERE num='+sql(r['num'])+' AND price_checked_at='+sql(stamp)+';')
            rollback.append('UPDATE motor SET '+','.join('`'+c+'`='+sql(r[c])for c in PRICE_COLS)+' WHERE num='+sql(r['num'])+' AND price_checked_at='+sql(stamp)+' AND price_source_url='+sql(q['url'])+';')
            applied.append(dict(q,checked_at=stamp,evidence_file=page[0],evidence_sha256=page[1]))
        statements.append('UNLOCK TABLES;')
        (batch/'apply.sql').write_text('\n'.join(statements),encoding='utf-8')
        (batch/'rollback-price-fields.sql').write_text('USE `'+self.db.name+'`;\n'+'\n'.join(rollback),encoding='utf-8')
        result=self.db.query('\n'.join(statements));assert len(result)==len(applied)and all(s=='1'for s in result),result
        _,after=self.db.rows();idx={r['num']:r for r in after};touched={q['num']:q for q in applied};assert len(before)==len(after)
        for r in before:
            for c in cols:
                if c not in PRICE_COLS or r['num']not in touched:assert idx[r['num']][c]==r[c],(r['num'],c)
        for q in applied:
            a=idx[q['num']];assert Decimal(a['price_cny'])==Decimal(q['price_cny'])and a['price_source_url']==q['url']
        dump(batch/'applied-manifest.json',applied);dump(batch/'motor-updated-readback.json',[idx[q['num']]for q in applied]);return len(applied)

    def report(self,added,candidates):
        _,data=self.db.rows();remaining=[{k:r[k]for k in ['num','brand','type','KV']}for r in data if not verified_price(r)]
        dump(self.root/'remaining-unpriced.json',remaining)
        statuses=dict(self.state.execute('SELECT status,COUNT(*)FROM pages GROUP BY status').fetchall())
        errors=[dict(url=u,source=s,status=st,error=e)for u,s,st,e in self.state.execute("SELECT url,source,status,error FROM pages WHERE status IN ('blocked','error')")]
        dump(self.root/'unavailable-sources.json',errors)
        raw_priced=sum(bool(money(r['price_cny']))for r in data)
        summary=dict(checked_at=now(),total=len(data),priced=len(data)-len(remaining),raw_priced=raw_priced,
                     excluded_unverified_prices=raw_priced-(len(data)-len(remaining)),
                     excluded_reference_prices=sum(bool(money(r['price_cny']))and '代次差异'in(r.get('price_source_name')or'')for r in data),remaining=len(remaining),added=added,candidate_rows=len(candidates),page_statuses=statuses,all_non_price_fields_unchanged=True if added else 'no_database_updates',remaining_by_brand=dict(Counter(r['brand']for r in remaining)))
        dump(self.root/'summary.json',summary)
        text=['# 电机价格爬虫运行结果','',f"采集时间：{summary['checked_at']}。本次新增 {added} 条；全库核实有价 {summary['priced']} / {len(data)}；剩余 {len(remaining)} 条。",
              f"数据库非空价格 {raw_priced} 条，共 {summary['excluded_unverified_prices']} 条参考/待核报价不计入核实覆盖率，其中来源注明跨代次参考报价 {summary['excluded_reference_prices']} 条。",'',
              '品牌＋完整型号匹配，忽略 KV。版本、绕组、系列名保留；不更改动力参数。仅使用商品本身的明确货币与价格，范围价、配件、套装和多只装不自动采用。',
              '缺价清单包括尚未取得有效报价和尚未完成逐型号核查的记录，不能视作全部无货/停产。',
              'SQLite 保存待处理 URL 和采集结果；再次运行会继续。401/403/429、登录或验证页会暂停对应站点，不绕过。默认只采集，--apply 才写库；已有核实价格不覆盖。','',
              '详见 summary.json、candidates.json、remaining-unpriced.json、unavailable-sources.json 及 batch-* 写前备份/回退 SQL。', '',
              '## 网页状态','',*['- '+k+'：'+str(v)for k,v in statuses.items()]]
        (self.root/'运行报告.md').write_text('\n'.join(text)+'\n',encoding='utf-8');print(json.dumps(summary,ensure_ascii=False),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sources',default=str(Path(__file__).with_name('motor_price_sources.json')))
    p.add_argument('--output',default=str(Path(__file__).resolve().parents[2]/'output/motor-price-crawler-20261023'))
    p.add_argument('--brands',nargs='+');p.add_argument('--max-pages',type=int,default=600);p.add_argument('--per-host',type=int,default=90)
    p.add_argument('--depth',type=int,default=3);p.add_argument('--workers',type=int,default=4);p.add_argument('--delay',type=float,default=1.5)
    p.add_argument('--retry-errors',action='store_true');p.add_argument('--apply',action='store_true');p.add_argument('--reprocess-only',action='store_true')
    p.add_argument('--retry-expired-hosts',action='store_true',help='Retry one blocked public URL per expired HTTP cooldown; keep robots/login/TLS denials')
    p.add_argument('--seed-catalog',help='Directory of prior *crawl.json files; only reuses product links, fetches new evidence')
    p.add_argument('--reparse-cache',action='store_true',help='Re-extract product observations from saved HTML without new page requests')
    p.add_argument('--rediscover-cache',action='store_true',help='Reparse cache and enqueue real pagination/product links using current rules')
    p.add_argument('--target-coverage',type=float,default=.70)
    p.add_argument('--checkpoint-pages',type=int,default=100)
    args=p.parse_args()
    if args.workers<1 or args.workers>8 or args.delay<1 or args.max_pages<0:p.error('workers 1..8; delay >=1; max-pages >=0')
    if not 0<args.target_coverage<=1 or args.checkpoint_pages<0:p.error('target-coverage in (0,1]; checkpoint-pages >=0')
    c=Crawler(args)
    try:
        # Interrupted in-flight jobs are safe to replay; done pages stay done.
        c.state.execute("UPDATE pages SET status='pending' WHERE status='running'");c.state.commit()
        if args.retry_expired_hosts:c.retry_expired_hosts()
        if args.reparse_cache or args.rediscover_cache:
            c.reparse_cache()
            if c.checkpoint():return
        if not args.reprocess_only:c.crawl()
        c.checkpoint()
    finally:c.state.close()

if __name__=='__main__':main()
