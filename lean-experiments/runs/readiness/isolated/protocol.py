"""Frozen inferential functions. Values in {0,1} denote success and failure. None denotes unresolved."""
from pathlib import Path
import sys,hashlib,json,random,itertools,secrets,time
from collections import Counter
from fractions import Fraction as F
D=Path(__file__).resolve().parent
P=D.parent
E=P/'extension'
O=P/'overnight'
sys.path.extend([str(E),str(O),str(P)])
# Fixed study tags. Maximum allowance is in full generation equivalents.
SET={'dm':('deepseek','mini',3840,30000),'gw':('goedel','workbook',2400,20000),
     'dw':('deepseek','workbook',1440,12000),'gm':('goedel','mini',1440,12000)}
def denom(tag,arm):return 40 if (tag,arm)==('dm','wide') else 280
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def key(*a):return int(hashlib.sha256(json.dumps(a).encode()).hexdigest()[:32],16)
def save(path,data):
    f=path.with_suffix('.tmp')
    f.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False))
    f.replace(path)
def population(tag):return read(E/'external.json' if SET[tag][1]=='mini' else P/'population.json')
def schedule(tag,seed):
    model,name,n,cap=SET[tag]
    book=population(tag)
    return dict(master=seed,n=n,tag=tag,model=model,workload=name,cap=cap,
        indices=[random.Random(key(seed,'draw',i)).randrange(len(book)) for i in range(n)])
def bindings():
    f=['PLAN.md','protocol.py','generate_study.py','isolate.py','calibrate.py','report.py','freeze.py','sliced-4.json',
       '../overnight/table-8-all-0.18.json','../overnight/study.py','../overnight/check_timeout.py','../extension/external.json',
       '../extension/extended_guard.py','../lock.json','../population.json']
    return {x:sha(D/x) for x in f}
def verify(tag):
    root=D/tag
    Fz=read(D/'freeze.json')
    assert Fz['bindings']==bindings()
    assert [sha(root/f) for f in ('schedule.json','tickets.json')]==Fz[tag]['files']
    p=read(root/'schedule.json');assert p==schedule(tag,p['master'])
    return p
def verdict(d):return None if d['status']=='unknown' else int(d['status']!='solved')
def screening(c):
    # All four original endings, with exact absorption at EOS.
    s=[verdict(c['outcomes'][a]) for a in 'ASTU']
    n=len(c['streams']['A'])
    return s,n>1,n>2
def requests(s,live64,live128):
    # Collect complete action controls after failure, plus any remaining possible mixed screen.
    if all(v==0 for v in s):return ''
    return 'BE' if live64 else 'B'
def rangeof(z):
    f=z.count(1)
    return range(f,f+z.count(None)+1)
def eligible(s,live64,live128,b,e):
    if b==0 or not live64:return False
    if not live128:return s[0]!=0 and e!=1
    return any(0<j<4 or (j==4 and e!=1) for j in rangeof(s))
def table(which):
    return read(D/'sliced-4.json' if which=='wide' else O/'table-8-all-0.18.json')
T={w:table(w) for w in ('mid','wide')}
def unit(w,k,h,l=0):
    return T[w]['scores'][(k*21+h)*10+l] if w=='wide' else T[w]['values'][k*21+h]
def attainable(s,live64,live128,b,e,tape):
    if not eligible(s,live64,live128,b,e):
        assert not tape
        return []
    assert len(tape)==8
    q,r,z=[],[],[]
    for row in tape:
        q.append(row['B']);r+=[row['S'],row['T']];z.append(row['E'])
    # In the trigger branch reference failure is forced, early success forced only at J=4.
    J=[4] if not live128 else rangeof(s)
    return [(j,k+1,h+j,l) for j in J if j>0 and (j<4 or e!=1)
            for k in rangeof(q) for h in ([16] if not live128 else rangeof(r))
            for l in rangeof(z+([e] if j<4 else [0]))]
def values(cells):
    return dict(mid=max((unit('mid',k,h) for j,k,h,l in cells if j<4),default=0),
                wide=max((unit('wide',k,h,l) for j,k,h,l in cells),default=0))
def price(arm,u,ticket):
    s=T[arm]['scale']
    assert 0<=u<=s and 0<=ticket<s
    return [0,9,20][int(ticket<2*u)+int(ticket+s<2*u)]
