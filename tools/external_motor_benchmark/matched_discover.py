from matched_research import *
def main():
 urls=['https://www.google.com/search?q=T-Motor+MN4014&gbv=1','https://www.bing.com/search?q=T-Motor%20MN4014%20quadcopter&form=QBLH','https://search.brave.com/search?q=MN4014+drone','https://www.sogou.com/web?query=MN4014+无人机','https://www.bing.com/search?q=SunnySky+X2212+drone','https://api.github.com/repos/ArduPilot/ardupilot_wiki/git/trees/master?recursive=1','https://api.github.com/repos/PX4/PX4-user_guide/git/trees/main?recursive=1']
 for m in batch(urls):
  if 'api.github' in m['url'] and not m.get('error'):
   data=json.loads(Path(m['path']).read_text(encoding='utf-8')); paths=[x['path']for x in data.get('tree',[])if re.search(r'build|frame|t-motor|sunnysky|kit',x['path'],re.I)and x['path'].endswith(('.md','.rst'))];print(m['url'],json.dumps(paths,ensure_ascii=False),flush=True)
  else:
   d=doc(m);print(m['url'],m.get('error',''),clean(d)[:16000]if d is not None else '',flush=True)
if __name__=='__main__':main()
