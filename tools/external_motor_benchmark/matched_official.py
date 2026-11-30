from matched_research import *
def main():
 trees=[]
 for p in RAW.glob('*.json'):
  m=json.loads(p.read_text(encoding='utf-8'))
  if 'api.github.com/repos/' not in m.get('url','') or m.get('error'):continue
  d=json.loads(Path(m['path']).read_text(encoding='utf-8'))
  repo='PX4/PX4-user_guide/main' if '/PX4/' in m['url'] else 'ArduPilot/ardupilot_wiki/master'
  for x in d.get('tree',[]):
   s=x['path']
   if repo.startswith('PX4'):
    ok=s.startswith(('en/frames_multicopter/','en/frames_vtol/'))and s.endswith('.md')
   else:ok=s.startswith('copter/source/docs/')and s.endswith('.rst')and re.search('build|reference-frames|common-rtf|djiframe',s)
   if ok:trees.append('https://raw.githubusercontent.com/'+repo+'/'+s)
 rows=[]
 for m in batch(trees):
  if m.get('error'):continue
  text=Path(m['path']).read_text(encoding='utf-8');rows.append(dict(url=m['url'],text=text,source=m))
 (OUT/'official_builds.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
 for r in rows:
  ls=r['text'].splitlines();hits=[(i,l)for i,l in enumerate(ls)if re.search('motor|sunny|weight|hover|flight time',l,re.I)]
  if hits:print(r['url'],'\n','\n'.join(l for i,l in hits),flush=True)
if __name__=='__main__':main()
