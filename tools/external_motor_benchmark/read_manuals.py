import hashlib,json,time,sys
from pathlib import Path
import requests,fitz
OUT=Path(__file__).resolve().parents[3]/'output/uav-motor-benchmark-20261023'
sys.stdout.reconfigure(encoding='utf-8')
urls={
 'gaia160_manual':'https://f.foxtech.com/fpv/S70713/GAIA-160MP-Pixhawk-user-manual-202303.pdf',
 'rhea160_manual':'https://f.foxtech.com/fpv/S90907/Rhea-160-user-manual-202303.pdf'
}
for name,url in urls.items():
 p=OUT/'sources'/(name+'.pdf')
 try:
  if not p.exists():
   r=requests.get(url,timeout=35);r.raise_for_status();p.write_bytes(r.content)
   p.with_suffix('.json').write_text(json.dumps(dict(url=url,bytes=len(r.content),sha256=hashlib.sha256(r.content).hexdigest(),fetched_at_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())),indent=2),encoding='utf-8')
  d=fitz.open(p);texts=[]
  for i,page in enumerate(d):
   t=page.get_text();texts.append(f'PAGE {i+1}\n{t}')
   if any(x in t.lower() for x in ['specification','endurance','flight time','take-off weight','hovering']):
    print(name,'page',i+1,'\n',t[:8500],flush=True)
    if i<6:page.get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save(OUT/'sources'/f'{name}_p{i+1}.png')
  p.with_suffix('.txt').write_text('\n\n'.join(texts),encoding='utf-8')
 except Exception as e:print(name,'ERROR',str(e),flush=True)
