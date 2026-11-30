import json,re,sys
from pathlib import Path
OUT=Path(__file__).resolve().parents[3]/'output/uav-motor-benchmark-20261023'
sys.stdout.reconfigure(encoding='utf-8')
if sys.argv[1]=='iflight':
 for r in json.loads((OUT/'aircraft_fast.json').read_text(encoding='utf-8')):
  if not r['source'].startswith('ifair_') or not re.search('Motor:',r['body']):continue
  lines=r['body'].splitlines()
  hits=[l for l in lines if re.search(r'^Motor:|^Weight:|^Takeoff Weight:|^Max Hover|^Propeller|^Wheelbase|^Max Payload|^Payload|Approx\. [0-9]+min',l)]
  print(r['source'],'\n','\n'.join(hits[:12]),flush=True)
elif sys.argv[1]=='sub250':
 from collect_sources import clean
 data=json.loads((OUT/'sources/sub250_products.txt').read_text(encoding='utf-8'))
 for p in data['products']:
  if re.search(r'quadcopter|cinewhoop|whoop|micro quad|micro drone|freestyle',p['title'],re.I) and not re.search(r'frame|motor|case|propeller|spare|mount|accessor',p['title'],re.I):
   b=clean(p['body_html']);lines=b.splitlines();hs=[j for j,l in enumerate(lines)if re.search('motor|weight|flight time|battery|propeller',l,re.I)]
   print(p['handle'],p['title'],'\n',' / '.join(' '.join(lines[j:j+2])[:140]for j in hs[:10]),flush=True)
elif sys.argv[1]=='candidates':
 rs=json.loads((OUT/'candidates.json').read_text(encoding='utf-8'))
 for arg in sys.argv[2:]:
  i=int(arg);print(i,rs[i]['title'],'\n',rs[i]['body'][:18000],flush=True)
