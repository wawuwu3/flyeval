"""Probe public merchant homepages and list actual motor-category links."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

URLS=['https://www.hobbypartz.com/','https://www.buddyrc.com/',
      'https://www.altitudehobbies.com/','https://alofthobbies.com/',
      'https://www.espritmodel.com/','https://www.motionrc.com/',
      'https://www.getfpv.com/','https://www.rcjuice.com/']

def probe(url):
    try:
        r=requests.get(url,timeout=22,headers={'User-Agent':'MotorPriceResearch/1.0'})
        b=BeautifulSoup(r.text,'html.parser')
        return dict(url=url,final_url=r.url,status=r.status_code,title=b.title.get_text() if b.title else '',
                    links=[dict(url=urljoin(r.url,a['href']),text=a.get_text(' ',strip=True))
                           for a in b.find_all('a',href=True)
                           if any(w in (a['href']+' '+a.get_text()).lower()
                                  for w in ['motor','dualsky','aeolian','suppo','tacon','exceed'])])
    except requests.RequestException as e:return dict(url=url,error=str(e))

if __name__=='__main__':
    data=list(ThreadPoolExecutor(4).map(probe,URLS))
    out=Path(__file__).resolve().parents[2]/'output/motor-price-crawler-20261023/merchant-discovery.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(data,ensure_ascii=False,indent=2))
