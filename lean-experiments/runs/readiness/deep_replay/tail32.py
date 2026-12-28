from collect import *
from guard import guard
from judge import Judge

def eligible(m):
    states={}
    for j in range(10):
        f=D/m
        for c,v in zip(read(f/f'block-{j:02}.json')['cases'],read(f/f'verdicts-{j:02}.json')['outcomes'],strict=True):
            assert all(z['status']!='unknown' for z in v.values())
            states.setdefault(c['index'],{})[c['t']]=int(any(v[a]['status']=='solved' for a in 'ST'))-int(v['B']['status']=='solved')
    ids=[]
    for i,r in states.items():
        if len(r)==16 and min(sum(r[k] for k in range(t+1)) for t in range(16))>=0:ids.append(i)
    assert len(ids)==7
    return sorted(ids)
def generate_tail(m):
    hits,prior=originals(m)
    f=D/m/'tail'
    f.mkdir(exist_ok=True)
    target=f/'plan.json'
    master=read(target)['master'] if target.exists() else secrets.token_hex(32)
    tasks=[[i,t] for i in eligible(m) for t in range(16,32)]
    random.Random(seed(master,m,'order')).shuffle(tasks)
    plan=dict(model=m,master=master,blocks=[tasks[j:j+24] for j in range(0,112,24)],source=sha(D/'tail32.py'),plan=sha(D/'TAIL.md'))
    if not target.exists():save_atomic(target,plan)
    assert plan==read(target)
    dec=Decoder(m)
    for j,block in enumerate(plan['blocks']):
        path=f/f'block-{j}.json'
        if not path.exists():
            cs=[build(hits,m,master,i,t) for i,t in block]
            save_atomic(path,gather(dec,cs,'BST','tail'))
        print(m,j,len(block),flush=True)
    save_atomic(f/'done.json',dict(plan=sha(target)))
def verify_tail(m,parity):
    f=D/m/'tail'
    hits,prior=originals(m)
    while not (f/'plan.json').exists():time.sleep(2)
    plan=read(f/'plan.json')
    with Judge(m) as judge:
        for j,b in enumerate(plan['blocks']):
            if j%2!=parity:continue
            path=f/f'block-{j}.json'
            while not path.exists():time.sleep(2)
            out=f/f'verdicts-{j}.json'
            cs=read(path)['cases']
            if not out.exists():
                labels=[{a:judge.check(hits[c['index']]['row'],c['ends'][a]) for a in 'BST'} for c in cs]
                save_atomic(out,dict(sha=sha(path),out=labels))
            z=read(out)
            assert z['sha']==sha(path)
            merged=[]
            for (i,t),c,v in zip(b,cs,z['out'],strict=True):
                assert (c['index'],c['t'])==(i,t) and c['ends']['A']==hits[i]['ends']['A'][:128]
                assert c['key']==seed(plan['master'],m,'new',i,t)
                merged.append(dict(c,row=hits[i]['row'],outcomes=v))
            guard(judge.cpu,prior+merged)
            print(m,j,len(merged),'checked',flush=True)
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    if sys.argv[1]=='generate':
        assert sys.argv[2] in ['goedel','deepseek']
        generate_tail(sys.argv[2])
    elif sys.argv[1]=='verify':
        for m in ['goedel','deepseek']:verify_tail(m,int(sys.argv[2]))
