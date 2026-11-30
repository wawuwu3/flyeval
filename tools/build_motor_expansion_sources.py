"""Build source configuration from successfully inspected merchant links."""
import json,argparse
from pathlib import Path
from urllib.parse import urlparse
from motor_price_crawler import Database,dump

root=Path(__file__).resolve().parents[2]/'output/motor-price-crawler-20261023'
brands=sorted({r['brand']for r in Database().rows()[1]})
sites={
 'www.himodel.com':'HiModel', 'www.hoelleinshop.com':'Höllein',
 'www.lindinger.at':'Lindinger','www.natterer-modellbau.de':'Natterer',
 'www.reisenauer.de':'Reisenauer','www.hepf.com':'HEPF',
 'www.voltmaster.de':'Voltmaster','www.offshoreelectrics.com':'Offshore Electrics',
 'www.pelikandaniel.com':'KAVAN / Pelikan Daniel','www.hobbyshop.cz':'Hobbyshop CZ',
 'www.torcster.de':'Torcster','maytech.cn':'Maytech', 'www.maytech.cn':'Maytech',
 'www.freakware.de':'Freakware','neuracing.us':'Neu Racing',
 'www.bighobby.cz':'BigHobby','www.flashrc.com':'Flash RC',
 'www.weymuller.fr':'Weymuller'}
data=json.loads((root/'discovery70/sources.json').read_text(encoding='utf-8'))
out=[];seen=set()
for p in data:
    host=urlparse(p.get('final_url',p['url'])).hostname
    sitekey=host if host in sites else 'www.'+str(host)
    if sitekey not in sites or host in seen or p.get('status')!=200 or p.get('challenge'):continue
    seen.add(host);s=dict(name=sites[sitekey],brands=brands,url=p.get('final_url',p['url']))
    seeds=[]
    for a in p.get('links',[]):
        if urlparse(a['url']).hostname==host and a['url']not in seeds:seeds.append(a['url'])
    s['seed_urls']=seeds[:32]
    if p.get('currencies'):
        currency=json.loads(p['currencies'][0])['active']
        s.update(adapter='shopify',currency=currency)
    if host=='maytech.cn':s.update(brand='Maytech',brands=['Maytech'])
    out.append(s)
p=argparse.ArgumentParser();p.add_argument('--stage2',action='store_true');args=p.parse_args()
if args.stage2:out=[s for s in out if s['name']in ['Neu Racing','BigHobby','Flash RC','Weymuller']]
dump(root/('stage2-sources.json'if args.stage2 else'expansion-sources.json'),dict(sources=out))
print([(s['name'],s['url'],s.get('adapter'),len(s['seed_urls']))for s in out])
