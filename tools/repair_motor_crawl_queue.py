"""Repair URLs derived from observed links, preserving the old queue records."""
import sqlite3
from pathlib import Path
from urllib.parse import urlparse

root=Path(__file__).resolve().parents[2]/'output/motor-price-crawler-20261023'
c=sqlite3.connect(root/'crawl-state.sqlite3',timeout=30)
rows=c.execute("select url,source,depth,priority from pages where status in ('pending','error')").fetchall()
n=0
for u,s,d,p in rows:
    parsed=urlparse(u)
    if parsed.hostname!='store.tmotor.com'or parsed.path.count('/cn/')<2:continue
    path='/cn/'+parsed.path.rsplit('/cn/',1)[1]
    corrected=parsed._replace(path=path).geturl()
    c.execute('insert or ignore into pages(url,source,depth,priority)values(?,?,?,?)',(corrected,s,d,min(p,-35)))
    c.execute("update pages set status='invalid_link',error=? where url=?",('Repeated language prefix; corrected queue URL: '+corrected,u))
    n+=1
c.commit();c.close();print('Corrected T-MOTOR queue records:',n)
