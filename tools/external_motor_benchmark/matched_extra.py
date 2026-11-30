from matched_research import *
from matched_forum import jload
def main():
 topics={}
 for q in ['X2212','X2216','X4108','RS2205','E600','U5 KV400']:
  m=fetch('https://discuss.ardupilot.org/search.json?q='+urllib.parse.quote(q));d=jload(m)
  print(q,len(d.get('topics',[])),m.get('error',''),flush=True)
  if '429' in m.get('error',''):break
  for t in d.get('topics',[]):topics[t['id']]=t
  time.sleep(4)
 (OUT/'extra_discovery.json').write_text(json.dumps(list(topics.values()),ensure_ascii=False,indent=2),encoding='utf-8')
 for i,t in enumerate(topics.values()):
  m=fetch('https://discuss.ardupilot.org/t/'+t['slug']+'/'+str(t['id'])+'.json')
  if '429'in m.get('error',''):break
  if i%10==0:print('Extra topics',i,'/',len(topics),flush=True)
  time.sleep(.4)
if __name__=='__main__':main()
