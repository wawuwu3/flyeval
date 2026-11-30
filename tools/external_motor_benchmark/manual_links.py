import json,re
from pathlib import Path
from lxml import html
OUT=Path(__file__).resolve().parents[3]/'output/uav-motor-benchmark-20261023'
for p in (OUT/'sources').glob('foxair_*.txt'):
 if not re.search('rhea|gaia|hover-3|t960|t810',p.stem):continue
 s=html.fromstring(p.read_bytes());els=s.xpath('//*[@id="tab-description"]');el=els[0] if els else s
 print(p.stem,flush=True)
 for a in el.xpath('.//a[@href]'):
  u=a.get('href')
  if re.search(r'pdf|manual|download',u,re.I):print(' '.join(a.text_content().split()),u,flush=True)
 for im in el.xpath('.//img'):
  alt=im.get('alt','')
  if re.search('spec|parameter|weight|flight|time',alt,re.I):print('IMAGE',alt,im.get('src'),flush=True)
