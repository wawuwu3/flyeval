"""Prevent price attribution to another motor, version or accessory."""
import unittest
import sqlite3
import tempfile
import time
import threading
import json
import hashlib
from unittest.mock import patch
from pathlib import Path
from motor_price_crawler import canonical, title_model, extract_products, site_products, url_identity, money, BAD, PACK, resolve_link,strip_specifications,corroborated_models,Crawler,verified_price,non_product_reason
from types import SimpleNamespace


class MatchingTests(unittest.TestCase):
    def test_audit_pending_quotes_refresh_without_circular_exclusion(self):
        from motor_price_crawler import price_review_reason
        with tempfile.TemporaryDirectory()as folder:
            file=Path(folder)/'audit.json'
            q=dict(num='1',url='https://example.com/kira',price_cny='12',reason='Geared package mismatch')
            file.write_text(json.dumps([q]),encoding='utf-8')
            r=dict(num='1',price_source_url=q['url'],price_cny='12',price_source_name='Official')
            with patch('motor_price_crawler.PRICE_AUDIT_REVIEW',file):
                self.assertFalse(verified_price(r))
                self.assertIsNone(price_review_reason(r,include_audit=False))
                self.assertTrue(verified_price(dict(r,price_cny='13')))
                file.write_text('[]',encoding='utf-8')
                self.assertTrue(verified_price(r))

    def test_incomplete_import_is_traceable_but_remains_pending(self):
        from audit_motor_price_crawl import normalize_manifest_quote,quote_evidence_reason
        row=dict(num='2553',brand='Kontronik',price_source_url='https://example.com/kira')
        q=normalize_manifest_quote(dict(num='2553',name='KIRA 400-27 5,2:1',price_cny='2836.34'),row)
        self.assertEqual(q['url'],row['price_source_url'])
        self.assertEqual(q['title'],'KIRA 400-27 5,2:1')
        self.assertIn('url, title, brand',q['manifest_review_reason'])
        self.assertIsNotNone(quote_evidence_reason(q,Path('.'),{}))
        full=dict(num='2553',brand='Kontronik',url='https://example.com/detail',title='KIRA 400')
        self.assertNotIn('manifest_review_reason',normalize_manifest_quote(full,row))

    def test_http_503_pauses_host_and_respects_longer_retry_after(self):
        c=Crawler.__new__(Crawler);c.state=sqlite3.connect(':memory:')
        c.state.execute('CREATE TABLE hosts(host TEXT PRIMARY KEY,until_time REAL,reason TEXT)')
        c.lock=threading.RLock();c.host_locks={'shop.example':threading.Lock()}
        c.robots={'shop.example':SimpleNamespace(can_fetch=lambda *a:True,crawl_delay=lambda *a:None)}
        c.args=SimpleNamespace(delay=1);c.next_time={}
        def unavailable():raise RuntimeError('503 service unavailable')
        response=SimpleNamespace(status_code=503,headers={'Retry-After':'172800'},raise_for_status=unavailable)
        requests=[]
        def get(url,**kwargs):requests.append(url);return response
        c.session=lambda:SimpleNamespace(get=get)
        before=time.time()
        with self.assertRaisesRegex(RuntimeError,'503 service unavailable'):c.http('https://shop.example/motor')
        row=c.state.execute('SELECT until_time,reason FROM hosts WHERE host=?',('shop.example',)).fetchone()
        self.assertGreaterEqual(row[0],before+172800)
        self.assertEqual(row[1],'503')
        with self.assertRaisesRegex(RuntimeError,'host_cooldown'):c.http('https://shop.example/another')
        self.assertEqual(requests,['https://shop.example/motor'])
        c.state.close()

    def test_expired_http_retry_preserves_other_access_restrictions(self):
        c=Crawler.__new__(Crawler);c.byname={'S':{}};c.state=sqlite3.connect(':memory:')
        c.state.executescript('CREATE TABLE pages(url TEXT,source TEXT,error TEXT,status TEXT,depth INTEGER,priority INTEGER);CREATE TABLE hosts(host TEXT,until_time REAL,reason TEXT);')
        cases=[('expired.example','429 Client Error',-1,True),('active.example','403 Client Error',3600,False),
               ('robots.example','robots_disallowed',-1,False),('login.example','403 Client Error login_or_challenge',-1,False),
               ('tls.example','SSL certificate error',-1,False),('missing.example','403 Client Error',None,False)]
        for host,error,delay,_ in cases:
            c.state.execute('INSERT INTO pages VALUES(?,?,?,?,?,?)',('https://'+host+'/','S',error,'blocked',0,0))
            if delay is not None:c.state.execute('INSERT INTO hosts VALUES(?,?,?)',(host,time.time()+delay,'429'))
        c.state.execute('INSERT INTO pages VALUES(?,?,?,?,?,?)',('https://expired.example/another','S','429 Client Error','blocked',1,0))
        with tempfile.TemporaryDirectory()as folder:
            c.root=Path(folder)
            self.assertEqual(c.retry_expired_hosts(),1)
            self.assertEqual(c.state.execute("SELECT url FROM pages WHERE status='pending'").fetchall(),[('https://expired.example/',)])
            self.assertEqual(len(list(c.root.glob('expired-host-retry-*.json'))),1)
        c.state.close()

    def test_reference_generation_price_is_not_verified_coverage(self):
        self.assertTrue(verified_price(dict(price_cny='700',price_source_name='Merchant（缺货公开标价）')))
        self.assertFalse(verified_price(dict(price_cny='700',price_source_name='Merchant（同型号代次差异，按保留页报价）')))
        self.assertFalse(verified_price(dict(price_cny=None,price_source_name='Merchant')))

    def test_review_exclusion_is_bound_to_the_exact_quote_and_refreshes(self):
        with tempfile.TemporaryDirectory()as folder:
            file=Path(folder)/'review.json'
            q=dict(num='1',url='https://merchant.example/motor',price_cny='12',reason='Unverified package')
            file.write_text(json.dumps(dict(records=[q])),encoding='utf-8')
            r=dict(num='1',price_source_url=q['url'],price_cny='12.00',price_source_name='Merchant')
            with patch('motor_price_crawler.PRICE_VERIFICATION_EXCLUSIONS',file):
                self.assertFalse(verified_price(r))
                self.assertTrue(verified_price(dict(r,price_cny='13')))
                self.assertTrue(verified_price(dict(r,price_source_url='https://merchant.example/replacement')))
                file.write_text(json.dumps(dict(records=[])),encoding='utf-8')
                self.assertTrue(verified_price(r))

    def test_new_taobao_quotes_stay_pending_until_detail_evidence_review(self):
        with tempfile.TemporaryDirectory()as folder:
            missing=Path(folder)/'missing.json';approved=Path(folder)/'approved.json'
            r=dict(num='1',price_source_url='https://item.taobao.com/item.htm?id=123',price_cny='12.00',price_source_name='淘宝-Motor')
            with patch('motor_price_crawler.PRICE_VERIFICATION_EXCLUSIONS',missing),patch('motor_price_crawler.PRICE_EVIDENCE_REVIEWS',approved):
                self.assertFalse(verified_price(r))
                approved.write_text(json.dumps(dict(records=[dict(num='1',url=r['price_source_url'],price_cny='12')])),encoding='utf-8')
                self.assertTrue(verified_price(r))
                self.assertFalse(verified_price(dict(r,price_cny='13')))
                self.assertFalse(verified_price(dict(r,price_source_url='https://item.taobao.com/item.htm?id=456')))

    def test_accepted_baseline_does_not_authorize_new_taobao_quotes(self):
        with tempfile.TemporaryDirectory()as folder:
            baseline=Path(folder)/'baseline.json';missing=Path(folder)/'missing.json'
            r=dict(num='1',price_source_url='https://item.taobao.com/item.htm?id=123',price_cny='12.00',price_source_name='淘宝-Motor')
            baseline.write_text(json.dumps([r]),encoding='utf-8')
            with patch('motor_price_crawler.PRICE_BASELINE',baseline),patch('motor_price_crawler.PRICE_VERIFICATION_EXCLUSIONS',missing),patch('motor_price_crawler.PRICE_EVIDENCE_REVIEWS',missing):
                self.assertTrue(verified_price(r))
                self.assertFalse(verified_price(dict(r,price_cny='13')))
                self.assertFalse(verified_price(dict(r,price_source_url='https://item.taobao.com/item.htm?id=456')))

    def test_audit_rejects_search_only_and_tampered_price_evidence(self):
        from audit_motor_price_crawl import quote_evidence_reason
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder);file=root/'detail.body';file.write_bytes(b'product scoped offer')
            q=dict(num='1',url='https://merchant.example/motor',price_cny='12')
            self.assertIsNotNone(quote_evidence_reason(dict(q,note='淘宝搜索单只价'),root,{}))
            self.assertIsNotNone(quote_evidence_reason(q,root,{}))
            proof=dict(q,evidence_file=str(file),evidence_sha256=hashlib.sha256(file.read_bytes()).hexdigest())
            self.assertIsNone(quote_evidence_reason(proof,root,{}))
            file.write_bytes(b'different product or different price')
            self.assertIsNotNone(quote_evidence_reason(proof,root,{}))

    def test_audited_detail_review_cannot_validate_another_quote(self):
        from audit_motor_price_crawl import quote_evidence_reason
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder);file=root/'reviewed.png';file.write_bytes(b'reviewed screenshot bytes')
            q=dict(num='1',url='https://merchant.example/motor',price_cny='12',note='搜索结果，后有详情复核')
            review=dict(q,evidence_file=str(file),evidence_sha256=hashlib.sha256(file.read_bytes()).hexdigest())
            self.assertIsNone(quote_evidence_reason(q,root,{'1':review}))
            self.assertIsNotNone(quote_evidence_reason(dict(q,price_cny='13'),root,{'1':review}))
            self.assertIsNotNone(quote_evidence_reason(dict(q,url='https://merchant.example/other'),root,{'1':review}))

    def test_ignore_kv_only(self):
        self.assertEqual(canonical('MT2814 KV1000'), canonical('MT2814 900KV'))
        self.assertEqual(title_model('Cobra C-2208/20 Brushless Motor 2000KV', 'Cobra'), canonical('C-2208/20'))
        self.assertNotEqual(canonical('C-2208/20'), canonical('CM-2208/20'))
        self.assertNotEqual(canonical('A30-10L V3'), canonical('A30-10L V4'))
        self.assertNotEqual(canonical('MT2814'), canonical('Antigravity MT2814'))
        self.assertNotEqual(canonical('1020-10'), canonical('1020-11'))

    def test_price_scope(self):
        body='''<h1>Motor without price</h1><div class="recommend">$12</div>
        <script type="application/ld+json">{"@type":"Product","name":"Other motor",
        "offers":{"price":"25.00","priceCurrency":"USD"}}</script>'''
        p, _=extract_products(body,'https://example.com/motor')
        self.assertEqual([q['title'] for q in p], ['Other motor'])

    def test_explicit_brushless_and_eflite_connector_descriptions(self):
        self.assertEqual(title_model('D-Power BL-Motor AL 63-03 Brushless Motor','D-Power'),canonical('AL 63-03 KV250'))
        self.assertEqual(title_model('ROXXY BL MOTOR C63-62-10','robbe ROXXY'),canonical('C63-62-10 KV250'))
        self.assertEqual(title_model('E-flite Power 46 Brushless Outrunner Motor, 670Kv, 3.5mm Bullet','E-flite'),canonical('Power 46 KV670'))
        self.assertEqual(title_model('E-flite Park 300 Brushless Outrunner Motor, 1380Kv: 2mm Bullet Connectors','E-flite'),canonical('Park 300 KV1380'))
        for title in ['D-Power AL 63-03 BL','D-Power BL-Motor AL 63-03 V2',
                      'D-Power BL-Motor AL 63-03 Luftschraubenmitnehmer']:
            self.assertNotEqual(title_model(title,'D-Power'),canonical('AL 63-03'))
        for title in ['E-flite Power 46 V2, 670KV: 3.5mm Bullet',
                      'E-flite Power 46, 670KV: 3.5mm shaft',
                      'E-flite Power 46, 670KV: 3.5mm Bullet Set']:
            self.assertNotEqual(title_model(title,'E-flite'),canonical('Power 46'))
        self.assertNotEqual(title_model('Other Power 46: 3.5mm Bullet','Other'),canonical('Power 46'))

    def test_unit_and_technology_descriptions_keep_winding_and_versions(self):
        self.assertEqual(title_model('MEGA AC-N 22/45/3E BRUSHLESS MOTOR 640 K/V','Mega Motor'),canonical('ACn 22/45/3E KV640'))
        self.assertEqual(title_model('MEGA AC-N 16/15/3 SENSORLESS BRUSHLESS MOTOR','Mega Motor'),canonical('ACn 16/15/3 KV2800'))
        self.assertNotEqual(title_model('MEGA AC-N 22/30/2E SENSORLESS BRUSHLESS MOTOR','Mega Motor'),canonical('ACn 22/30/2 KV1920'))
        self.assertEqual(title_model('ROXXY C22-14-31 BL OUTRUNNER','robbe ROXXY'),canonical('C22-14-31 KV2280'))
        self.assertEqual(title_model('Turnigy AX-2204C 1450KV/70W Brushless Outrunner Motor','Turnigy'),canonical('AX-2204C KV1400'))
        self.assertNotEqual(title_model('Turnigy AX-2204C V2 1450KV/70W Brushless Motor','Turnigy'),canonical('AX-2204C KV1400'))

    def test_aggregate_or_external_not_trusted(self):
        body='''<script type="application/ld+json">[{"@type":"Product","name":"A",
        "offers":{"@type":"AggregateOffer","lowPrice":"1","highPrice":"90","priceCurrency":"USD"}},
        {"@type":"Product","name":"B","url":"https://other.example.com/a",
        "offers":{"price":"8","priceCurrency":"USD"}}]</script>'''
        self.assertEqual(extract_products(body,'https://example.com/a')[0], [])

    def test_money_and_accessory(self):
        for v in ['0','-1','nan','Infinity','12,50','10-20',None]:
            self.assertIsNone(money(v))
        for t in ['A30 shaft','A30 bearing','A30 combo','A30 订金']:
            self.assertIsNotNone(BAD.search(t))

    def test_currency_and_offer_required(self):
        body='''<script type="application/ld+json">{"@type":"Product","name":"A30",
        "offers":{"price":"12"}}</script>'''
        self.assertEqual(extract_products(body,'https://example.com/a')[0], [])

    def test_scoped_hobbyking_card(self):
        body='''<a class="hbk-product-card" href="/a.html"><p class="xyz_productName">Turnigy D2826-6 2200KV Brushless Motor</p>
        <span class="xyz_productPrice">HK$120.50</span></a><div>other price HK$1.00</div>'''
        q=site_products(body,'https://hobbyking.com/category')[0]
        self.assertEqual((q['amount'],q['currency']),('120.50','HKD'))
        self.assertEqual(title_model(q['title'],'Turnigy'),canonical('D2826-6 KV1400'))
        self.assertEqual(site_products(body,'https://other.example.com/category'),[])

    def test_product_url_deduplication(self):
        a='https://www.hacker-motor-shop.com/A/A/A.htm?a=article&ProdNr=123&p=5'
        b='https://www.hacker-motor-shop.com/A.htm?a=article&ProdNr=123&p=7'
        self.assertEqual(url_identity(a),url_identity(b))

    def test_navigation_context_does_not_recrawl_same_product(self):
        base='https://rc-innovations.es/shop/mn4120-400kv-12008'
        self.assertEqual(url_identity(base+'?page=2&category=532'),url_identity(base))
        self.assertNotEqual(url_identity(base+'?variant=1'),url_identity(base+'?variant=2'))
        category='https://rc-innovations.es/shop/category/motores-532'
        self.assertNotEqual(url_identity(category+'?page=1'),url_identity(category+'?page=2'))
        listing='https://www.rctech.de/flugelektronik/motoren::t-motor'
        self.assertEqual(url_identity(listing+'?Sortierung=7'),url_identity(listing+'?Sortierung=9'))
        self.assertNotEqual(url_identity(listing+'?Sortierung=7&s=1'),url_identity(listing+'?Sortierung=7&s=2'))

    def test_exclude_only_confirmed_non_product_actions(self):
        self.assertTrue(non_product_reason('https://www.hacker-motor-shop.com/akkusuche.htm?a=catalog&filter=k302'))
        self.assertTrue(non_product_reason('https://www.bighobby.cz/stridavy-elektromotor-c3536:moznosti-dopravy/'))
        self.assertTrue(non_product_reason('https://www.bighobby.cz/stridavy-elektromotor-c3536:dotaz/'))
        for u in ['https://www.hacker-motor-shop.com/A30.htm?a=article&ProdNr=123',
                  'https://www.bighobby.cz/stridavy-elektromotor-c3536/',
                  'https://www.bighobby.cz/elektricke-motory/?page=2',
                  'https://other.example/akkusuche.htm']:
            self.assertIsNone(non_product_reason(u))

    def test_tmotor_accessory_queue_keeps_motor_variants(self):
        from tmotor_focus import TmotorCrawler
        for u in ['https://rc-innovations.es/en/shop/ns16x6-1-tmotor-ns16x6-1-pair-12325?category=685',
                  'https://www.aerobertics.be/en/product/tm12x6pfw/t-motor-helice-3d-fiber-12x6',
                  'https://example.com/tmotor-propeller-15']:
            self.assertTrue(TmotorCrawler.accessory_url(u))
        for u in ['https://rc-innovations.es/shop/mn4120-400kv-12008',
                  'https://hepf.com/T-Motor-AT4130-langer-Schaft-KV300',
                  'https://www.rctech.de/flugelektronik/motoren::t-motor']:
            self.assertFalse(TmotorCrawler.accessory_url(u))

    def test_manufacturer_card_currency_and_title(self):
        body='''<script>var cfg={"currency":"USD"};</script><div class="prod_box">
        <div class="pro_name"><a title="RCTimer 5010 360KV Multirotor Motor" href="/5010.html">truncated</a></div>
        <div class="pro_price"><span class="price_data PriceColor" data="15.99">15.99</span>
        <del><span class="price_data" data="25.99">25.99</span></del></div></div>'''
        q=site_products(body,'https://www.rctimer.com/motors')[0]
        self.assertEqual((q['title'],q['amount'],q['currency']),('RCTimer 5010 360KV Multirotor Motor','15.99','USD'))
        self.assertEqual(site_products(body.replace('"currency":"USD"','"language":"en"'),'https://www.rctimer.com/motors'),[])

    def test_multiple_packs(self):
        for title in ['M2208 2PCS','M2208 2-piece pack','M2208 pair','M2208 两只装','M2208 (2 motors)','M2208 CW/CCW Set','Antigravity MN4004 KV300-2个/套','T-Motor Antigravity MT2814 710KV (Pareja)']:
            self.assertIsNotNone(PACK.search(title))

    def test_microdata_product_link_and_stock_stay_scoped(self):
        body='''<form itemtype="http://schema.org/Product"><a itemprop="url" href="/mt4006"></a>
        <a itemprop="name">T-Motor MT4006 740KV</a><div itemprop="offers">
        <span itemprop="price">59.0</span><span itemprop="priceCurrency">EUR</span></div></form>
        <form itemtype="http://schema.org/Product"><span>SIN STOCK</span><a itemprop="url" href="/other"></a>
        <a itemprop="name">T-Motor Other</a><div itemprop="offers"><span itemprop="price">99</span>
        <span itemprop="priceCurrency">EUR</span></div></form>'''
        a,b=extract_products(body,'https://rc-innovations.es/shop/category/motores')[0]
        self.assertEqual((a['title'],a['amount'],a['url']),('T-Motor MT4006 740KV','59.0','https://rc-innovations.es/mt4006'))
        self.assertIsNone(a['available'])
        self.assertIs(b['available'],False)
        self.assertEqual(extract_products(body.replace('href="/mt4006"','href="https://other.example/mt4006"'),'https://rc-innovations.es/shop/category/motores')[0],[b])

    def test_tmotor_pack_quantity_in_h1_is_not_lost_in_schema(self):
        p=dict(title='Antigravity MN4004 KV300 无人机电机',amount='899',currency='CNY')
        q=corroborated_models([p],'<h1>Antigravity MN4004 KV300-2个/套</h1>','https://store.tmotor.com/cn/product/mn4004.html')[0]
        self.assertIsNotNone(PACK.search(q['pack_evidence']))
        self.assertEqual(corroborated_models([p],'<h1>MN4004</h1>','https://store.tmotor.com/cn/product/mn4004.html'),[p])

    def test_nested_product_identity_and_offer_do_not_leak(self):
        body='''<div itemtype="https://schema.org/Product"><h1 itemprop="name">D-Power AL 28-09</h1>
        <div itemtype="https://schema.org/Product"><a href="/al28-14"><span itemprop="name">D-Power AL 28-14</span></a>
        <div itemprop="offers"><meta itemprop="price" content="27.90"><meta itemprop="priceCurrency" content="EUR"></div></div></div>'''
        products=extract_products(body,'https://hepf.com/al28-09')[0]
        self.assertEqual(len(products),1)
        self.assertEqual((products[0]['title'],products[0]['url']),('D-Power AL 28-14','https://hepf.com/al28-14'))
        # A related item without its own URL cannot claim the current page.
        self.assertEqual(extract_products(body.replace('<a href="/al28-14">','<a>'),'https://hepf.com/al28-09')[0],[])

    def test_kopterworx_reused_slug_and_detail_stock(self):
        # Merchant reuses an old adapter URL for a motor; inspect page identity.
        url='https://www.kopterworx.com/kw2-pro-5mm-adapter-cables-long.html'
        page='''<body itemtype="http://schema.org/Product"><h1 itemprop="name">Tmotor MT 2216 V2.0</h1>
        <div class="product-info-main"><div class="stock unavailable">Out of stock / Not Available</div>
        <span itemprop="offers"><meta itemprop="price" content="31.720001">
        <meta itemprop="priceCurrency" content="EUR"></span></div>
        <div class="recommendation">Other motor in stock</div>
        <meta property="product:price:amount" content="31.720001">
        <meta property="product:price:currency" content="EUR"></body>'''
        products=extract_products(page,url)[0];q=products[0]
        self.assertEqual((q['title'],q['amount'],q['currency'],q['url']),('Tmotor MT 2216 V2.0','31.720001','EUR',url))
        self.assertIs(q['available'],False)
        self.assertEqual(len(products),2)
        self.assertTrue(all(p['available'] is False for p in products))
        self.assertIsNone(extract_products(page.replace('class="stock unavailable"','class="unrelated"'),url)[0][0]['available'])

    def test_tmotor_old_winding_alias_requires_model_tag_and_specification(self):
        p=dict(title='Tiger Motor T-Motor MT Series MT4008-18 380kv',amount='68.70',currency='USD')
        page='''<h1 class="product_title">Tiger Motor T-Motor MT Series MT4008-18 380kv</h1>
        <div class="product_meta"><span class="tagged_as"><a>MT4008</a><a>380KV</a><a>T-Motor</a></span></div>
        <div id="tab-description">Specifications: KV…………380 Configu ration 18N24P</div>'''
        q=corroborated_models([p],page,'https://dronesvision.net/product/mt4008')[0]
        self.assertEqual(q['verified_model_titles'],['T-Motor MT4008 KV380'])
        self.assertEqual(q['title'],p['title'])
        self.assertEqual(corroborated_models([p],page.replace('KV…………380','KV…………600'),'https://dronesvision.net/product/mt4008'),[p])
        self.assertEqual(corroborated_models([p],page.replace('<a>MT4008</a>',''),'https://dronesvision.net/product/mt4008'),[p])
        self.assertEqual(corroborated_models([p],page,'https://other.example/product/mt4008'),[p])

    def test_tmotor_root_relative_language_path(self):
        self.assertEqual(resolve_link('https://store.tmotor.com/cn/categorys/a','cn/product/m.html'),
                         'https://store.tmotor.com/cn/product/m.html')

    def test_scorpion_current_price_and_currency(self):
        body='''<h1>Scorpion HK-2520-1580KV motor (3.5mm shaft)</h1>
        <select name="setCurrency"><option value="USD" selected>USD</option><option value="HKD">HKD</option></select>
        <div class="product__price--old">$99.99</div><span id="productPrice" data-value="69.99">69.99</span>'''
        q=site_products(body,'https://www.scorpionsystem.com/catalog/m')[0]
        self.assertEqual((q['amount'],q['currency']),('69.99','USD'))
        self.assertIsNone(BAD.search(strip_specifications(q['title'])))
        self.assertEqual(title_model(q['title'],'Scorpion'),canonical('HK-2520 KV1360'))
        self.assertIsNotNone(BAD.search(strip_specifications('HK-2520 Replacement shaft')))

    def test_torcster_suffix_requires_detail_corroboration(self):
        title='Torcster Brushless Gold A2204/14-1700 19g'
        page='<h1>'+title+'</h1><table><tr><td>U/min-1*</td><td>ca. 1700</td></tr></table><p>*Leerlaufdrehzahl/Volt</p>'
        products=[dict(title=title,amount='19.90',currency='EUR')]
        q=corroborated_models(products,page,'https://torcster.de/motor')[0]
        self.assertEqual(title_model(q['title'],'Torcster'),canonical('Gold A2204/14 KV1700'))
        self.assertEqual(q['original_title'],title)
        self.assertEqual(corroborated_models(products,page.replace('ca. 1700','ca. 1900'),'https://torcster.de/motor'),products)
        self.assertEqual(corroborated_models(products,page,'https://other.example/motor'),products)

    def test_pagination_without_motor_keyword(self):
        c=Crawler.__new__(Crawler);c.args=SimpleNamespace(depth=4)
        c.byname={'S':dict(brands=['B'])};c.models_by_brand={'B':{'A2204'}};c.link_patterns={}
        queued=[];c.enqueue=lambda *a:queued.append(a)
        c.discover_links('https://example.com/catalog?page=1','S',2,
                         [('https://example.com/catalog?page=2','2'),('https://elsewhere.com/catalog?page=2','Next')])
        self.assertEqual(queued,[('https://example.com/catalog?page=2','S',2,-55)])

    def test_leomotion_oem_and_kv_require_official_product_proof(self):
        p=dict(title=' L4060-0950',vendor='Neutronics Enterprises, Inc.',amount='329',currency='CHF')
        page="<h1>L4060-0950</h1><table><tr><td>Kv</td><td>950 U/V</td><td>Kv</td></tr></table>"
        q=corroborated_models([p],page,'https://www.leomotion.com/de/produkt/l4060-0950')[0]
        self.assertEqual(q['vendor'],'Leomotion')
        self.assertEqual(q['verified_model_titles'],['L4060 KV0950'])
        self.assertEqual(q['original_vendor'],p['vendor'])
        self.assertNotIn('verified_model_titles',corroborated_models([p],page.replace('950 U/V','920 U/V'),'https://www.leomotion.com/de/produkt/l4060-0950')[0])
        self.assertEqual(corroborated_models([p],page,'https://other.example/de/produkt/l4060-0950'),[p])
        pv=dict(p,title='L3031-1450-V2')
        q=corroborated_models([pv],page.replace('L4060-0950','L3031-1450-V2'),'https://www.leomotion.com/de/produkt/l3031-1450-v2')[0]
        self.assertEqual(q['title'],'L3031-1450-V2')
        self.assertNotIn('verified_model_titles',q)


if __name__=='__main__':unittest.main()
