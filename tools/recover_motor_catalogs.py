"""Reprocess selected saved evidence using repaired adapters, with no merchant HTTP."""
import argparse,json,sqlite3
from pathlib import Path
from motor_price_crawler import Crawler,dump

def main():
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');g=p.add_mutually_exclusive_group()
    g.add_argument('--catalog-only',action='store_true');g.add_argument('--tmotor',action='store_true')
    g.add_argument('--description-only',action='store_true');args=p.parse_args()
    root=Path(__file__).resolve().parents[2]/'output/motor-price-crawler-20261023'
    sources=json.loads(Path(__file__).with_name('motor_price_sources.json').read_text(encoding='utf-8'))['sources']
    sources+=json.loads((root/'expansion-sources.json').read_text(encoding='utf-8'))['sources']
    if args.tmotor:
        for sub in ['tmotor-focus-new','tmotor-focus-legacy','tmotor-focus-uk']:
            sources+=json.loads((root/sub/'sources.json').read_text(encoding='utf-8'))['sources']
    names={'Horizon / E-flite','HobbyKing / Turnigy','Lindinger','Voltmaster','Höllein','HEPF'}if args.description_only else {'DronesVision','RC Innovations','Electricwingman'}if args.tmotor else {'Kontronik 官网','Lehner 官网'}if args.catalog_only else {'Leomotion 官网','Kontronik 官网','Lehner 官网','Torcster','Natterer'}
    out=root/('description-proof-recovery'if args.description_only else'tmotor-proof-recovery'if args.tmotor else'authority70'if args.catalog_only else'recovery70');out.mkdir(exist_ok=True)
    cfg=out/'sources.json';dump(cfg,dict(sources=[s for s in sources if s['name']in names]))
    a=argparse.Namespace(output=str(out),sources=str(cfg),brands=None,target_coverage=.70,
                        delay=2,apply=args.apply,rediscover_cache=False)
    c=Crawler(a)
    try:
        states=[root/sub/'crawl-state.sqlite3'for sub in ['tmotor-focus-new','tmotor-focus-legacy','tmotor-focus-uk']]if args.tmotor else [root/'crawl-state.sqlite3',root/'expansion70/crawl-state.sqlite3']
        for state in states:
            db=sqlite3.connect(state)
            cols=[r[1]for r in db.execute('pragma table_info(pages)')]
            for row in db.execute("select * from pages where status='done'and evidence is not null"):
                r=dict(zip(cols,row))
                if r['source']not in names:continue
                c.state.execute('insert or ignore into pages('+','.join(cols)+')values('+','.join('?'for _ in cols)+')',row)
            for row in db.execute('select * from products'):
                if not args.tmotor and row[1]in names:c.state.execute('insert or ignore into products values(?,?,?,?)',row)
            c.state.commit();db.close()
        if not (args.catalog_only or args.description_only):c.reparse_cache()
        c.checkpoint()
    finally:c.state.close()

if __name__=='__main__':main()
