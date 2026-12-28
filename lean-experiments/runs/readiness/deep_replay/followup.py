from collision import *
def check(m,seen):
    folder=D/m/'replication'
    plan=read(folder/'plan.json')
    assert read(folder/'done.json')['pairs']==(112 if m=='goedel' else 240)
    assert hashlib.sha256((D/'REPLICATION.md').read_bytes()).hexdigest()==plan['plan']
    cls=defaultdict(list)
    def key(*x):return int(hashlib.sha256(json.dumps(x).encode()).hexdigest()[:32],16)
    total=Counter()
    hist=sum([read(p)['cases'] for p in sorted((D.parent/'confirmation'/m).glob('group*.json'))],[])
    for j,block in enumerate(plan['blocks']):
        raw=read(folder/f'block-{j}.json')
        if m=='deepseek':
            v=read(folder/f'verdicts-{j}.json')
            assert hashlib.sha256((folder/f'block-{j}.json').read_bytes()).hexdigest()==v['sha']
            labels=v['out']
        else:labels=[None]*len(block)
        for c,(i,t),o in zip(raw['cases'],block,labels,strict=True):
            assert hist[i]['ends']['A'][:128]==c['ends']['A']
            for a in 'ST':
                s=c['streams'][a][0]
                assert s['seed']==key(key(plan['master'],m,'new',i,t),a,128) and s['seed'] not in seen
                seen.add(s['seed'])
                assert c['ends'][a]==c['ends']['A']+s['tokens']
                if o:total[o[a]['status']]+=1
                cls[i].append(tuple(c['ends'][a]) if o is None else flag(o[a]['status']))
    if total['unknown']:
        print(m,'inconclusive',total)
        return
    pm=np.array([F(1)],dtype=object);obs=0
    for i,y in cls.items():
        n=len(y)//2
        if m=='goedel':
            assert n==112 and i==230
            pm=pmf_equal(y)
            obs=sum(a==b for a,b in zip(y[::2],y[1::2]))
        else:
            assert n==16 and len(cls)==15
            h=sum(y)
            obs+=sum(a*b for a,b in zip(y[::2],y[1::2]))
            w=[F(comb(n,b)*comb(n-b,h-2*b)*2**(h-2*b),comb(2*n,h)) if 0<=h-2*b<=n-b else F(0) for b in range(n+1)]
            pm=np.convolve(pm,w)
    assert sum(pm)==1
    mean=sum(k*w for k,w in enumerate(pm))
    p=sum(w for k,w in enumerate(pm) if abs(k-mean)>=abs(obs-mean))
    print(m,'observed',obs,'expected',float(mean),'p',float(p),'labels',total)
if __name__=='__main__':
    seen=set()
    for m in ('goedel','deepseek'):
        for path in [D/m,D.parent/'confirmation'/m]:
            for p in sorted(path.glob('block-*.json' if path.name==m and path.parent==D else 'group-*.json')):
                for c in read(p)['cases']:
                    for seg in c['streams'].values():
                        for z in seg:
                            assert z['seed'] not in seen
                            seen.add(z['seed'])
    for m in sys.argv[1:]:check(m,seen)
    print('new and historical unique streams',len(seen))
