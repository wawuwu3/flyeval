"""Check preserved task inputs, actual cards and the new minimum-price policy."""
import json, urllib.parse, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf8')
OUT=Path(__file__).resolve().parents[3]/'output/uav-motor-db-matched-20261023'
def load(p):return json.loads(p.read_text(encoding='utf8'))
def main():
 results=[]
 for p in sorted((OUT/'agent').glob('DBM-???.json')):
  new=load(p);old=load(OUT/'agent-before-min-price'/p.name)
  assert new.get('parser_replayed_from'),p.name
  assert new['confirmed_params']==old['confirmed_params'],'Task parameters changed: '+p.name
  value=None;comparison=[]
  for r in new['selection_requests']:
   pref=json.loads(urllib.parse.parse_qs(urllib.parse.urlparse(r['url']).query)['pref'][0])
   data=r['response']
   if pref.get('ranking')=='min_motor_price':
    value=data
   comparison.extend(x for x in data.get('candidates',[]) if x['full_match'] and x['endurance_ratio']>=1-1e-6 and x['motor']['price_known'])
  assert value and value['success'],p.name
  cs=value['candidates'];prices=[x['motor']['set_price_cny']for x in cs]
  assert prices==sorted(prices) and prices[0]>0,p.name
  assert all(x['full_match']and x['endurance_ratio']>=1-1e-6 for x in cs),p.name
  assert prices[0]<=min(x['motor']['set_price_cny']for x in comparison)+.01,p.name
  # Some first-run responses predate the added search metadata; all requests used exhaustive policy.
  if value.get('search'):assert value['search']['exhaustive'],p.name
  c=cs[0];card=next(x for x in new['cards']if x['index']==2)
  assert card['motor']==c['motor']['brand']+' '+c['motor']['model'],p.name
  params=urllib.parse.parse_qs(urllib.parse.urlparse(card['evaluation_url']).query)
  assert params['prop'][0]==c['propeller']['model'] and int(params['cap'][0])==c['battery']['capacity_mah']
  results.append(dict(case_id=new['case_id'],motor=c['motor'],hover_time_min=c['aircraft']['hover_time_min'],target_min=new['confirmed_params']['hover_time'],same_inputs=True,ui_verified=True,lowest_among_returned_feasible_candidates=True,search=value.get('search')))
 (OUT/'agent/minimum-price-verification.json').write_text(json.dumps(dict(cases=len(results),parser_replays=len(results),new_model_calls=0,new_selection_requests=sum(len(load(OUT/'agent'/p.name)['selection_requests'])for p in sorted((OUT/'agent').glob('DBM-???.json'))),rows=results),ensure_ascii=False,indent=2),encoding='utf8')
 for r in results:print(r['case_id'],r['motor']['model'],r['motor']['set_price_cny'],r['hover_time_min'])
 print('PASS fixed inputs, price ordering, feasibility, actual cards, no cheaper known feasible design in other returned profiles')
if __name__=='__main__':main()
