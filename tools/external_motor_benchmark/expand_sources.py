import concurrent.futures
import json
import re
from collect_sources import fetch, RAW, OUT, clean

URLS = {
    'betafpv_products': 'https://betafpv.com/products.json?limit=250',
    'flywoo_products_p2': 'https://flywoo.net/products.json?limit=250&page=2',
    'foxtech_home': 'https://store.foxtech.com/',
    'foxtech_sitemap': 'https://store.foxtech.com/sitemap.xml',
    'foxtech_new': 'https://www.foxtechuav.com/',
    'iflight_home': 'https://shop.iflight.com/',
    'iflight_sitemap': 'https://shop.iflight.com/sitemap.xml',
    'arris_products': 'https://www.arrishobby.com/products.json?limit=250',
    'diatone_products': 'https://www.diatone.us/products.json?limit=250',
    'darwin_products': 'https://darwinfpv.com/products.json?limit=250',
    'speedybee_products': 'https://www.speedybee.com/sitemap.xml',
    'px4_platforms': 'https://docs.px4.io/main/en/frames_multicopter/',
}

if __name__ == '__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(fetch,u,k):k for k,u in URLS.items()}
        for f in concurrent.futures.as_completed(futures):
            m=f.result(); print(json.dumps({'name':futures[f], **{k:v for k,v in m.items() if k in ('bytes','status','error')}},ensure_ascii=False),flush=True)
    rows=[]
    for path in RAW.glob('*products*.txt'):
        try: products=json.loads(path.read_text(encoding='utf-8'))['products']
        except (ValueError,KeyError): continue
        brand=path.stem.replace('_products','')
        for p in products:
            t=p['title']; body=clean(p['body_html'])
            if not re.search(r'drone|whoop|copter|quad|\bBNF\b|\bPNP\b|\bPNF\b|\bkit',t,re.I): continue
            if re.search(r'spare|frame kit|frame$|motor|propeller|camera|mount|battery|case|parts|antenna|GPS|goggle|canopy|upgrade|receiver|screw|cable|strap|landing|accessor|sticker|compass|suitcase|landing|grip',t,re.I): continue
            if not re.search('motor',body,re.I): continue
            rows.append(dict(source=path.stem,title=t,handle=p['handle'],vendor=p.get('vendor'),body=body))
    (OUT/'candidates.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'candidates_review.txt').write_text('\n\n'.join(f"[{i}] {r['source']} {r['title']}\n"+ '\n'.join(r['body'].splitlines()) for i,r in enumerate(rows)),encoding='utf-8')
    print('candidate_count',len(rows))
    print([(r['source'],r['title']) for r in rows][:12])
