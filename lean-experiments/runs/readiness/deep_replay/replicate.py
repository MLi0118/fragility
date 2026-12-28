from collect import *
from setup_dev import digest
from guard import guard

def run(m):
    root=D/m/'replication'
    root.mkdir(exist_ok=True)
    hits,prior=originals(m)
    main=read(D/m/'plan.json')
    plan=root/'plan.json'
    master=read(plan)['master'] if plan.exists() else secrets.token_hex(32)
    if m=='goedel':
        blocks=[[[230,j] for j in range(t,min(112,t+24))] for t in range(0,112,24)]
    else:
        blocks=[[[i,j] for i in hits for j in range(t,t+4)] for t in range(0,16,4)]
    for k,b in enumerate(blocks):random.Random(seed(master,m,k,'shuffle')).shuffle(b)
    d=dict(master=master,blocks=blocks,plan=sha(D/'REPLICATION.md'),code=sha(D/'replicate.py'),original=sha(D/m/'plan.json'))
    if not plan.exists():save_atomic(plan,d)
    assert read(plan)==d and master!=main['master']
    dec=Decoder(m)
    template={'status':'unknown'}
    samples=[]
    for i,block in enumerate(blocks):
        path=root/f'block-{i}.json'
        if not path.exists():
            items=[build(hits,m,master,k,t) for k,t in block]
            for c in items:c['route']='ST'
            a=gather(dec,items,'ST','replication')
            save_atomic(path,a)
        for c,(k,t) in zip(read(path)['cases'],block,strict=True):
            assert (c['index'],c['t'])==(k,t) and hits[k]['ends']['A'][:128]==c['ends']['A']
            samples.append(dict(c,row=hits[k]['row'],outcomes=dict(S=template,T=template)))
        guard(dec.cpu,prior+samples)
        print(m,i,len(samples),flush=True)
    save_atomic(root/'done.json',dict(sha=sha(plan),pairs=len(samples)))
if __name__=='__main__':
    assert __debug__
    m=sys.argv[1]
    assert m in ('goedel','deepseek')
    if m=='deepseek':assert (D/'goedel/replication/done.json').exists()
    run(m)
