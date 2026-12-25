#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PYTHONPATH=../..:../aware PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python - <<'PY'
from final import *
from evaluate import run
verifydata()
for f in [3,4]:run(f)
summarize()
stats()
for p in (W/'checks').glob('*.json'):
 v=read(p);assert sha(v['statement']+'\n'+v['body'])==p.stem
 if v['ok']:
  u=read(W/'audits'/p.name)
  assert u['ok'] and u['audit']==v['audit']
for f in ['replication','detail','hints3','hints4','plain','strict_removal','removal']:
 for r in csv.DictReader(open(W/(f+'.csv'))):
  check=read(W/'checks'/(r['key']+'.json'))
  assert fields(check['statement'])[0]==r['pid']
  assert str(int(check['ok']))==r.get('ok',r.get('success')).replace('True','1').replace('False','0')
  if 'removed' in r:assert int(read(W/'checks'/(r['removed']+'.json'))['ok'])==int(r['after'])
print('Proof links and axiom audits passed')
PY
python provenance.py
python analyze.py
python clean.py
python schedule.py
python deadline.py
