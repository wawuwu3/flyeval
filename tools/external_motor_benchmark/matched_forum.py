from matched_research import *
def jload(m):
 if m.get('error'):return {}
 try:return json.loads(Path(m['path']).read_text(encoding='utf-8'))
 except ValueError:return {}
def main():
 queries=['MN4014','MN4010','MN4012','MN3110','MN3508','MN3510','MN5008','MN501S','MN6007','MN601S','MN7005','MN701S','MN801','U8 Lite','Tmotor U5','Tmotor U7','Tmotor U10','Tmotor U11','Tmotor U13','P80','SunnySky X2212','SunnySky X2216','SunnySky X3508','SunnySky X4108','SunnySky V3508','SunnySky V4008','SunnySky X4110','SunnySky X4112','EMAX MT2213','EMAX RS2205','EMAX MT2204','DJI E600','DJI E800','DJI E1200','MN3520','MT4008','MT2814','MN4110','MN4112','MN4116']
 topics={};snippets=[]
 # Low concurrency and cached responses avoid excessive community-server load.
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
  for q,m in zip(queries,pool.map(fetch,['https://discuss.ardupilot.org/search.json?q='+urllib.parse.quote(q)for q in queries])):
   d=jload(m);ts=d.get('topics',[])
   for t in ts:topics[str(t['id'])]=t
   snippets.extend(dict(query=q,**p)for p in d.get('posts',[]))
   print(q,len(ts),m.get('error',''),flush=True)
 (OUT/'forum_discovery.json').write_text(json.dumps(dict(queries=queries,topics=list(topics.values()),posts=snippets),ensure_ascii=False,indent=2),encoding='utf-8')
 print('Unique topics',len(topics),flush=True)
 rows=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
  urls=['https://discuss.ardupilot.org/t/'+t['slug']+'/'+str(t['id'])+'.json'for t in topics.values()]
  for i,m in enumerate(pool.map(fetch,urls)):
   d=jload(m)
   if d.get('post_stream'):
    posts=[]
    for p in d['post_stream'].get('posts',[]):
     body=clean(html.fromstring('<div>'+p.get('cooked','')+'</div>'))
     posts.append(dict(number=p['post_number'],username=p['username'],created_at=p['created_at'],body=body))
    rows.append(dict(id=d['id'],title=d['title'],url=m['url'][:-5],source=m,posts=posts,posts_count=d.get('posts_count')))
   if i%20==0:print('Fetched',i,'/',len(urls),flush=True)
 (OUT/'forum_topics.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
 print('Saved topics',len(rows),flush=True)
if __name__=='__main__':main()
