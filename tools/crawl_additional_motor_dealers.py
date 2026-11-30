"""Explore additional public dealers using the guarded motor-price pipeline."""
import argparse
from pathlib import Path
import sqlite3
import time
from motor_price_crawler import Crawler,Database,dump

ROOT=Path(__file__).resolve().parents[2]/'output/motor-price-crawler-20261023'
DEALERS=[('Graves RC','https://www.gravesrc.com/'),
         ('HobbyHobby','https://hobbyhobby.com/'),
         ('Grayson Hobby','https://graysonhobby.com/'),
         ('AMain Hobbies','https://www.amainhobbies.com/'),
         ('Engel Modellbau','https://www.engelmt.de/'),
         ('Modellbau Bichler','https://www.modellbau-bichler.com/')]
SPECIALTY_DEALERS=[('HyperFlight','https://www.hyperflight.co.uk/'),
                   ('Aloft Hobbies','https://alofthobbies.com/'),
                   ('RC Castle','https://www.rc-castle.com/'),
                   ('RC711','https://www.rc711.com/')]
UK_AIRCRAFT_DEALERS=[('Sussex Model Centre','https://www.sussex-model-centre.co.uk/'),
                     ('Wheelspin Models','https://wheelspinmodels.co.uk/'),
                     ('Nexus Models','https://www.nexusmodels.co.uk/')]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--apply',action='store_true');p.add_argument('--max-pages',type=int,default=1200)
    group=p.add_mutually_exclusive_group()
    group.add_argument('--specialty-retail',action='store_true',help='Explore additional model-aircraft dealers; inherit all existing cooldowns')
    group.add_argument('--uk-aircraft-retail',action='store_true',help='Explore UK model-aircraft dealers; inherit all existing cooldowns')
    args=p.parse_args();out=ROOT/('uk-aircraft-dealers70'if args.uk_aircraft_retail else'specialty-dealers70'if args.specialty_retail else'dealers70');out.mkdir(exist_ok=True)
    brands=sorted({r['brand']for r in Database().rows()[1]})
    sources=[dict(name=n,url=u,brands=brands)for n,u in (UK_AIRCRAFT_DEALERS if args.uk_aircraft_retail else SPECIALTY_DEALERS if args.specialty_retail else DEALERS)]
    for source in sources:
        if source['name']=='HyperFlight':
            # Observed public navigation says Direct Drive, without "motor".
            source['seed_urls']=['https://www.hyperflight.co.uk/products.asp?cat=Powertrains&subcat=Direct+Drive']
    cfg=out/'sources.json';dump(cfg,dict(sources=sources))
    a=argparse.Namespace(output=str(out),sources=str(cfg),brands=None,max_pages=args.max_pages,
        per_host=250,depth=6,workers=4,delay=2,apply=args.apply,retry_errors=False,
        target_coverage=.70,checkpoint_pages=50,seed_catalog=None,rediscover_cache=False)
    c=Crawler(a)
    try:
        # A fresh discovery output must not evade another crawler's cooldown.
        for file in ROOT.rglob('crawl-state.sqlite3'):
            if file.resolve()==(out/'crawl-state.sqlite3').resolve():continue
            db=sqlite3.connect(file,timeout=30)
            try:
                for host,until,reason in db.execute('select host,until_time,reason from hosts where until_time>?',(time.time(),)):
                    current=c.state.execute('select until_time from hosts where host=?',(host,)).fetchone()
                    if not current or current[0]<until:c.state.execute('insert or replace into hosts values(?,?,?)',(host,until,reason))
            finally:db.close()
        c.state.execute("update pages set status='pending'where status='running'");c.state.commit()
        c.crawl();c.checkpoint()
    finally:c.state.close()

if __name__=='__main__':main()
