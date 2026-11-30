"""Prioritize public T-MOTOR retailer catalogs; preserve shared host cooldowns."""
import argparse,json,re,sqlite3,time
from pathlib import Path
from urllib.parse import urlparse
from motor_price_crawler import Crawler,Database,dump,money,has_brand,now,verified_price

ROOT=Path(__file__).resolve().parents[2]/'output/motor-price-crawler-20261023'
SITES=[('GetFPV','https://www.getfpv.com/'),
       ('ReadyMadeRC','https://www.readymaderc.com/'),
       ('Flying Tech','https://www.flyingtech.co.uk/'),
       ('Quadrocopter','https://www.quadrocopter.com/'),
       ('Foxtech','https://www.foxtechfpv.com/'),
       ('RobotShop','https://www.robotshop.com/'),
       ('Unmanned Tech','https://www.unmannedtechshop.co.uk/'),
       ('FPV24','https://www.fpv24.com/en/'),
       ('Rotorama','https://www.rotorama.com/'),
       ('HobbyRC','https://www.hobbyrc.co.uk/'),
       ('Kopterworx','https://www.kopterworx.com/'),
       ('Droneshop','https://www.droneshop.nl/'),
       ('Multirotorparts','https://www.multirotorparts.com/'),
       ('Flyduino','https://flyduino.net/'),
       ('MultiWiiCopter','https://www.multiwiicopter.com/'),
       ('RC Innovations','https://rc-innovations.es/')]
LEGACY_SITES=[('Hobby-Wing','https://www.hobby-wing.com/'),
              ('DronesVision','https://www.dronesvision.net/'),
              ('Aerobertics','https://www.aerobertics.be/'),
              ('ERC Market','https://www.ercmarket.com/'),
              ('RadioC','https://www.radioc.co.uk/'),
              ('RC Tiger Motor','https://www.rctigermotor.co.uk/'),
              ('Unmanned RC','https://www.unmannedrc.com/'),
              ('RC Quadcopters','https://www.rc-quadcopters.eu/')]
UK_SITES=[('Fast Lad','https://www.fast-lad.co.uk/store/'),
          ('Midland Helicopters','https://www.modelhelicopters.co.uk/'),
          ('Kings Lynn Model Shop','https://www.kingslynnmodelshop.co.uk/'),
          ('Align Trex','https://www.align-trex.co.uk/'),
          ('Electricwingman','https://www.electricwingman.com/')]
SPECIALIST_SITES=[('RCTech','https://www.rctech.de/'),
                  ('Copterfarm','https://www.copterfarm.de/'),
                  ('Rotorgeeks','https://www.rotorgeeks.com/'),
                  ('RaceDayQuads','https://www.racedayquads.com/'),
                  ('Quadcopters UK','https://www.quadcopters.co.uk/')]
ADDITIONAL_SITES=[('Goodluckbuy','https://www.goodluckbuy.com/'),
                  ('FPVModel','https://www.fpvmodel.com/'),
                  ('Helipal','https://www.helipal.com/'),
                  ('HobbyGulf','https://www.hobbygulf.com/'),
                  ('Robot Marketplace','https://www.robotmarketplace.com/'),
                  ('Drone Matters','https://www.dronematters.com/')]


def progress_report():
    rows=[r for r in Database().rows()[1]if r['brand']=='T-MOTOR']
    priced=[r for r in rows if verified_price(r)]
    keys=['num','type','KV','price_amount','price_currency','price_cny','price_source_name','price_source_url','price_checked_at']
    result=dict(checked_at=now(),total=len(rows),priced=len(priced),coverage=len(priced)/len(rows),
                baseline_priced=65,added_since_focus=len(priced)-65,
                missing=[{k:r[k]for k in ['num','type','KV']}for r in rows if not verified_price(r)],
                prices=[{k:r[k]for k in keys}for r in priced])
    dump(ROOT/'tmotor-price-progress.json',result)
    lines=['# T-MOTOR 电机价格专项','',
           f"数据库共 {len(rows)} 行，有价 {len(priced)} 行（{len(priced)/len(rows):.2%}），尚缺 {len(rows)-len(priced)} 行。专项开始时有价 65 行，本轮新增 {len(priced)-65} 行。",'',
           '按品牌和完整型号匹配，按用户要求忽略 KV；保留代际、Pro、Antigravity 等区别，只补价格，不改动力参数。多只装总价不直接作为单只价。',
           '本轮已新增 MT4006、MT4008、MT2208、AT2206 和 AT2216。MT4008 的旧绕组后缀保存在证据中，基础型号由商品标签与 KV 规格交叉确认。',
           '价格和来源见 tmotor-price-progress.json。缺价记录包括仍待查证的型号，不代表全部停产。',
           '全库 70% 目标继续有效，本次 T-MOTOR 专项未完成该目标。','',
           '以下按数据库记录逐行列出新增价格，包含同型号的不同 KV 和重复记录。缺货公开标价在来源名中注明。','',
           '| 型号 | 原币单价 | 折合人民币 | 来源 |','|---|---:|---:|---|']
    for r in priced:
        if r.get('price_checked_at','')>='2026-10-23 14:28:00':
            lines.append(f"| {r['type']} | {r['price_amount']} {r['price_currency']} | {r['price_cny']} | [{r['price_source_name']}]({r['price_source_url']}) |")
    (ROOT/'T-MOTOR专项进展.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items()if k not in ['prices','missing']},ensure_ascii=False),flush=True)


class TmotorCrawler(Crawler):
    @staticmethod
    def accessory_url(url):
        path=urlparse(url).path
        return bool(re.search(r'helices?|propellers?|accessor|spares?|esc(?:/|-|$)|powerboards|/(?:en/)?shop/ns\d+x',path,re.I))

    def discover_links(self,url,name,depth,links):
        # Keep brand catalogs and exact missing models ahead of generic motors.
        scoped=[]
        for u,t in links:
            if '%3e' in u.lower() or '>' in u:continue
            text=u+' '+t
            target=self.target_link(name,t)
            branded=has_brand(t,'T-MOTOR')or bool(re.search(r't-?motor|tiger-?motor',urlparse(u).path,re.I))
            if self.accessory_url(u):continue
            if branded or target or(depth==0 and re.search(r'motor|shop|catalog|products',urlparse(u).path,re.I)):
                scoped.append((u,t))
        super().discover_links(url,name,depth,scoped)
        for u,t in scoped:
            if self.target_link(name,t):self.enqueue(u,name,depth+1,-200)
            elif has_brand(t,'T-MOTOR')and '/category/'in u:self.enqueue(u,name,depth+1,-100)

def main():
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');p.add_argument('--max-pages',type=int,default=600)
    p.add_argument('--retry-expired-hosts',action='store_true')
    p.add_argument('--reparse-only',action='store_true');p.add_argument('--report-only',action='store_true');group=p.add_mutually_exclusive_group()
    group.add_argument('--new-retail',action='store_true');group.add_argument('--legacy-retail',action='store_true')
    group.add_argument('--uk-retail',action='store_true');group.add_argument('--specialist-retail',action='store_true')
    group.add_argument('--additional-retail',action='store_true');args=p.parse_args()
    if args.report_only:progress_report();return
    out=ROOT/('tmotor-focus-additional'if args.additional_retail else'tmotor-focus-specialist'if args.specialist_retail else'tmotor-focus-uk'if args.uk_retail else'tmotor-focus-legacy'if args.legacy_retail else'tmotor-focus-new'if args.new_retail else'tmotor-focus');out.mkdir(exist_ok=True)
    cfg=out/'sources.json'
    dump(cfg,dict(sources=[dict(name=n,brand='T-MOTOR',url=u)for n,u in (ADDITIONAL_SITES if args.additional_retail else SPECIALIST_SITES if args.specialist_retail else UK_SITES if args.uk_retail else LEGACY_SITES if args.legacy_retail else SITES[7:]if args.new_retail else SITES[:7])]))
    a=argparse.Namespace(output=str(out),sources=str(cfg),brands=['T-MOTOR'],max_pages=args.max_pages,
        per_host=160,depth=5,workers=4,delay=2,apply=args.apply,retry_errors=False,
        target_coverage=.70,checkpoint_pages=30,seed_catalog=None,rediscover_cache=False)
    c=TmotorCrawler(a)
    try:
        # A new output directory must never bypass a pause recorded by another run.
        for file in ROOT.rglob('crawl-state.sqlite3'):
            if file.resolve()==(out/'crawl-state.sqlite3').resolve():continue
            db=sqlite3.connect(file)
            for h,t,r in db.execute('select host,until_time,reason from hosts where until_time>?',(time.time(),)):
                current=c.state.execute('select until_time from hosts where host=?',(h,)).fetchone()
                if not current or current[0]<t:c.state.execute('insert or replace into hosts values(?,?,?)',(h,t,r))
            db.close()
        c.state.execute("update pages set status='pending'where status='running'");c.state.commit()
        accessory_jobs=[(u,)for u, in c.state.execute("select url from pages where status='pending'").fetchall()if c.accessory_url(u)]
        if accessory_jobs:
            c.state.executemany("update pages set status='excluded_non_product',error='Explicit propeller/accessory/electronics URL in motor-only crawl' where url=? and status='pending'",accessory_jobs)
            c.state.commit()
        if args.retry_expired_hosts:c.retry_expired_hosts()
        if args.reparse_only:c.reparse_cache()
        else:c.crawl()
        c.checkpoint()
        rows=[r for r in Database().rows()[1]if r['brand']=='T-MOTOR']
        dump(out/'tmotor-progress.json',dict(total=len(rows),priced=sum(verified_price(r)for r in rows),
            missing=[{k:r[k]for k in ['num','type','KV']}for r in rows if not verified_price(r)]))
        progress_report()
    finally:c.state.close()

if __name__=='__main__':main()
