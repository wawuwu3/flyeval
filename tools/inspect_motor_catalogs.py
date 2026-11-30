"""Read-only adapter diagnostics over saved evidence."""
import json,sqlite3,re
from pathlib import Path
from bs4 import BeautifulSoup
from motor_price_crawler import Database,money
root=Path(__file__).resolve().parents[2]/'output/motor-price-crawler-20261023'
c=sqlite3.connect(root/'expansion70/crawl-state.sqlite3')
for source in ['Maytech','HEPF','Voltmaster','Torcster','Offshore Electrics','Reisenauer','Lindinger']:
    print('\nSOURCE',source)
    for raw, in c.execute('select data from products where source=? limit 12',(source,)):
        p=json.loads(raw);print({k:p.get(k)for k in ['title','vendor','amount','currency','url']})
    for u,f in c.execute('select url,evidence from pages where source=? and evidence is not null',(source,)):
        if source=='Torcster'and 'A2204' in u or source=='Reisenauer'and 'LC500' in u or source=='Offshore Electrics'and 'leo-' in u:
            b=BeautifulSoup(Path(f).read_bytes(),'html.parser')
            print('PAGE',u,b.get_text(' ',strip=True)[-16000:])
            print('META',[str(x)[:700]for x in b.select('[itemprop],meta[property]')][:20])
            break
for brand in ['Maytech','Torcster','NeuMotors','HLY','FSD-Motor','Leopard','Scorpion']:
    rows=[r for r in Database().rows()[1]if r['brand']==brand and not money(r['price_cny'])]
    print('\nDB',brand,[r['type']for r in rows][:45])
