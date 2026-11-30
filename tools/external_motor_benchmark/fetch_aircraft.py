import concurrent.futures
import json
import re
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from collect_sources import fetch, RAW, OUT, clean

def download(items):
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures={pool.submit(fetch,u,n): (n,u) for n,u in items}
        for f in concurrent.futures.as_completed(futures):
            m=f.result()
            print(json.dumps({'name': futures[f][0], **{k:v for k,v in m.items() if k in ('bytes','status','error')}},ensure_ascii=False),flush=True)

if __name__=='__main__':
    download([('foxtech_multirotor','https://store.foxtech.com/uav/multirotor/'),('foxtech_tarot','https://store.foxtech.com/tarot/')])
    items=[]
    for n in ['foxtech_multirotor','foxtech_tarot']:
        path=RAW/(n+'.txt')
        if not path.exists():continue
        s=BeautifulSoup(path.read_text(encoding='utf-8'),'html.parser')
        for a in s.select('.card-title a[href]'):
            url=a['href']; name='foxair_'+url.rstrip('/').split('/')[-1]
            if (name,url)not in items:items.append((name,url))
    root=ET.fromstring((RAW/'iflight_sitemap.txt').read_text(encoding='utf-8'))
    urls=[e.text for e in root.iter() if e.tag.endswith('}loc') and e.text.startswith('https://shop.iflight.com/')]
    chosen=[u for u in urls if re.search(r'BNF|CineLR|Nazgul|Chimera|Helion|ProteK|BumbleBee|AOS|CineFlow|Taurus|DC[357]|XL[578]|MegaBee',u,re.I) and not re.search(r'Frame|Motor|Propeller|Screw|Arm|Canopy|Camera|Mount|Replacement|Parts|Sponge|Plate|Antenna|Guard|Strap|Cable|Kit-|Kit_Pro|Duct|Skin|Filter|Sticker|TPU|Capacitor|Bumper|Wire|Bag|Stand|Adapter|Gimbal|Standoff|Foam|sleeve|Package|Bottom|Top-|Cover|Pillar|Battery|Protector',u,re.I)]
    (OUT/'iflight_candidates_urls.json').write_text(json.dumps(chosen,indent=2),encoding='utf-8')
    for u in chosen:items.append(('ifair_'+u.split('/')[-1],u))
    print('Downloading',len(items),'aircraft pages',flush=True)
    download(items)
    rows=[]
    for n,u in items:
        path=RAW/(n+'.txt')
        if not path.exists():continue
        s=BeautifulSoup(path.read_text(encoding='utf-8'),'html.parser')
        if n.startswith('ifair_'):
            el=s.select_one('#tab-description') or s.select_one('.product-description')
        else:el=s.select_one('#tab-description') or s.select_one('.productView-description')
        el=el or s
        title=s.select_one('h1')
        rows.append(dict(source=n,title=title.get_text(' ',strip=True) if title else n,url=u,body=clean(str(el))))
    (OUT/'aircraft_pages.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    print('saved',len(rows),'pages')
