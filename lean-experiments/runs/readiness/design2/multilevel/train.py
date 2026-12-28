from engine import *
def choose(name,B,seed):
    scan=list(csv.DictReader(open(f'scan-{name}-{B}.csv')))
    j0=int(max(scan,key=lambda r:float(r['p']))['j'])
    maxj=int(scan[-1]['j'])
    options=sorted(set([j0,max(1,j0-2),min(j0+2,maxj),min(j0+4,maxj),min(maxj,int(j0*1.5)+1),min(maxj,int(j0*2)+1)]))
    rows=[];allrules=[]
    for j in options:
        n=nmin(j)
        for K,L in [(1,0),(2,4),(3,8),(4,16)]:
            a=trials(name,n,B,K,L,seed+n+K*10000,3000)
            if (a[:,2]<=2*B).mean()<.05:continue
            rule,r=lp(n,B,a)
            b=trials(name,n,B,K,L,seed+n+K*10000+100000,3000)
            q=evaluate(b,B,rule).mean()
            rows.append(dict(name=name,B=B,n=n,j=j,K=K,L=L,train=r,score=q,replay=replay(b,B,j).mean()))
    save(f'train-{name}-{B}.csv',rows)
    print(max(rows,key=lambda t:t['score']),flush=True)
jobs=[('P',1650),('Q',1650),('R',1650),('deepseek-0',1650),('deepseek-0',3000),('tie0.01',3000),('R',3000),('R',5000),('Q',3000),('tie0.01',5000)]
if __name__=='__main__':
    for i,(name,b) in enumerate(jobs):
        if i%3==int(sys.argv[1]):choose(name,b,346512+i*400000)
