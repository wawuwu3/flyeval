"""Discover merchant sources; preserve responses and reject irrelevant search hits."""
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urljoin,urlparse,parse_qs,unquote
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[2]/'output/motor-price-crawler-20261023/discovery70'
URLS=['https://www.hyperion-world.com/','https://www.hobbycity.com/',
      'https://www.hobby-partz.com/','http://www.hobbypartz.com/',
      'https://www.rcdude.com/','https://www.maxxprod.com/',
      'https://www.bphobbies.com/','https://www.headsuphobby.com/',
      'https://www.nitroplanes.com/','https://www.innov8tivedesigns.com/',
      'https://www.himodel.com/','https://www.brushless.com/',
      'https://www.hobby-lobby.com/','https://www.hobbyking.com/',
      'https://www.hobbyking.com/en_us/',
      'https://www.torcster.de/','https://www.natterer-modellbau.de/',
      'https://www.modellhobby.de/','https://www.derkum-modellbau.com/',
      'https://www.lindinger.at/','https://www.hoelleinshop.com/',
      'https://www.reisenauer.de/','https://www.rc-terminal.de/',
      'https://www.voltmaster.de/','https://www.freakware.de/',
      'https://www.hepf.com/','https://www.eflight.ch/',
      'https://www.hacker-motor.com/','https://www.megamotor.cz/',
      'https://www.highendrc.com/','https://www.maytech.cn/',
      'https://www.maytechelectronics.com/','https://maytech.cn/',
      'https://www.hobbysupplies.com.au/','https://www.hobbyshop.cz/',
      'https://www.pelikandaniel.com/','https://www.rcmarket.org/',
      'https://www.tppowereurope.com/','https://www.offshoreelectrics.com/',
      'https://www.leopardhobby.com/','https://www.hobbyshop.com.tw/']
URLS += ['https://neuracing.us/','https://www.aircraft-world.com/','https://www.allerc.com/',
         'https://robotbirds.com/','https://www.motionrc.com/','https://www.bighobby.cz/',
         'https://www.topmodel.fr/','https://www.flashrc.com/','https://www.weymuller.fr/',
         'https://www.modellbau-berlinski.de/','https://www.hobbydirekt.de/',
         'https://www.electricwingman.com/','https://www.f3aunlimited.com/',
         'https://www.helidirect.com/','https://www.flying-hobby.com/',
         'https://www.horejsi.cz/','https://www.rc-terminal.de/',
         'https://www.rc-wing.com/','https://www.mikrokopter.de/','https://www.sdshobby.com/']
TOKENS=re.compile('motor|brushless|outrunner|inrunner|antrieb|elektro|hly|keda|hyperion|typhoon|maytech|电机',re.I)

def probe(url):
    try:
        session=requests.Session();session.headers['User-Agent']='MotorPriceResearch/1.0'
        ru=urljoin(url,'/robots.txt');r=session.get(ru,timeout=(7,12))
        if r.status_code in (401,403,429):return dict(url=url,error='robots HTTP '+str(r.status_code))
        rp=RobotFileParser();rp.parse(['User-agent: *','Allow: /']if r.status_code==404 else r.text.splitlines())
        if not rp.can_fetch('MotorPriceResearch',url):return dict(url=url,error='robots disallowed')
        r=session.get(url,timeout=(7,16));body=r.text
        sha=hashlib.sha256(r.content).hexdigest();key=hashlib.sha256(url.encode()).hexdigest()
        (ROOT/(key+'.body')).write_bytes(r.content)
        b=BeautifulSoup(body,'html.parser')
        challenge=bool(re.search(r'captcha|just a moment|access denied|verify you are human',b.title.get_text()if b.title else'',re.I))
        links=[dict(url=urljoin(r.url,a['href']),text=a.get_text(' ',strip=True))for a in b.find_all('a',href=True)if TOKENS.search(a['href']+' '+a.get_text())]
        return dict(url=url,final_url=r.url,status=r.status_code,title=b.title.get_text()if b.title else'',
                    links=links if r.status_code==200 and not challenge else[],evidence=str(ROOT/(key+'.body')),
                    sha256=sha,encoding=r.encoding,retrieved_at=datetime.now().isoformat(),challenge=challenge,
                    currencies=re.findall(r'Shopify.currency\s*=\s*(\{[^;]+\})',body))
    except Exception as e:return dict(url=url,error=str(e))

def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    file=ROOT/'sources.json';data=json.loads(file.read_text(encoding='utf-8'))if file.exists()else[]
    seen={x['url']for x in data}
    with ThreadPoolExecutor(5)as pool:
        futures=[pool.submit(probe,u)for u in URLS if u not in seen]
        for f in as_completed(futures):
            r=f.result();data.append(r);file.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
            print(json.dumps({k:r.get(k)for k in ['url','status','title','error','currencies']}|{'motor_links':len(r.get('links',[]))},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
