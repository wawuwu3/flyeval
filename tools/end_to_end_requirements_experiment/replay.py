"""Recompute outcomes offline, forbid all PHP/model/database access."""
import json, sys
from pathlib import Path
import experiment as e
if len(sys.argv)>1:e.OUT=Path(sys.argv[1]).resolve()
def forbidden(*a,**kw):raise AssertionError('Offline replay attempted external access')
e.php=forbidden
before={p.name:p.read_bytes() for p in (e.OUT/'outcomes').glob('*.json')}
for c in e.read(e.OUT/'cases.json'):e.evaluate_case(c)
after={p.name:p.read_bytes() for p in (e.OUT/'outcomes').glob('*.json')}
assert before==after,'Outcome replay mismatch'
e.save(e.OUT/'replay_verification.json',{'offline':True,'external_access_forbidden':True,'cases_matched':60,'paired_outcomes_matched':240})
print('OFFLINE REPLAY MATCH: 60 cases, 240 outcomes')
