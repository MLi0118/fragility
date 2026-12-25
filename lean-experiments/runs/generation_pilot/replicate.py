from exits import *
from after import done
def drop(r):
    try:st=inspect(r['body'])
    except ValueError:st=[]
    p=''.join(s['text'] for s in st[:-1])
    if p.strip():
        pad=next(len(l)-len(l.lstrip()) for l in p.splitlines() if l.strip() and not l.strip().startswith('--'))
        return p+' '*pad+'all_goals ('+close()+')'
    return '  '+close()
def collect_arm(arm):
    for model in ['goedel','deepseek','3c']:
        is3=model=='3c'
        folder=R/('phase3c' if is3 else 'phase4')
        root=folder if is3 else folder/model
        t=512 if is3 else 256
        for r in read(folder/'protocol.json')['rows']:
            pid=r['problem_id']
            prefix=str(arm) if is3 else 'ab'[arm]
            path=root/'verified'/pid/f'{prefix}_{t}.json'
            if not path.exists():continue
            v=read(path)
            if v['stopped'] or v['status']=='solved':continue
            yield model,t,dict(pid=pid,split=r['split'],statement=r['statement'],body=v.get('body') or '')
def stream():
    for m,t,r in collect_arm(1):
        yield m,t,r,'b_drop',drop(r)
        yield m,t,r,'b_direct','  '+close()
    # Stronger from-scratch control, targeted at unintroduced binders and conjunctions.
    for arm in (0,1):
        for m,t,r in collect_arm(arm):
            yield m,t,r,'ab'[arm]+'_intro','  intros\n  try simp_all\n  all_goals ('+close()+')'
if __name__=='__main__':
    while not done('search'):time.sleep(2)
    batch('replica',stream(),4)
