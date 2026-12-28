from train import *
def build(name,B,seed):
    # More finely search baseline around the best coarse-grid contenders.
    rows=list(csv.DictReader(open(f'scan-{name}-{B}.csv')))
    js=sorted({int(r['j'])+delta for r in sorted(rows,key=lambda r:-float(r['p']))[:4] for delta in (-1,0,1) if int(r['j'])+delta>=0})
    estimates=[]
    for j in js:
        n=nmin(j)
        v=trials(name,n,B,1,0,seed+n,6500,cs=np.array([1000],np.int32))
        estimates.append((float(replay(v,B,j).mean()),n,j))
    s,n0,j0=max(estimates)
    choices=list(csv.DictReader(open(f'train-{name}-{B}.csv')))
    best=sorted(choices,key=lambda r:-float(r['score']))[0]
    n,K,L=int(best['n']),int(best['K']),int(best['L'])
    r,_=lp(n,B,trials(name,n,B,K,L,seed+40101,24000))
    return dict(name=name,B=B,n=n,K=K,L=L,n0=n0,j0=j0,queue_scan=estimates,rule=r)
def test(plan,name,seed,err=0.,reps=20000,depth=1000000):
    n,K,L,B=[plan[k] for k in ['n','K','L','B']]
    a=trials(name,n,B,K,L,seed,reps,err,depth)
    p=evaluate(a,B,plan['rule'])
    n0,j0=plan['n0'],plan['j0']
    b=trials(name,n0,B,1,0,seed+111,reps,err,depth,cs=np.array([1000],np.int32))
    q=replay(b,B,j0)
    j=int(binom.ppf(.05,n,.04))-1
    same=replay(a,B,j)
    dif=p.mean()-q.mean()
    half=1.96*np.sqrt((p.var()+q.var())/reps)
    short=sum((a[:,0]==int(s)).mean()*sum(u for _,m,c,u in opts if c>0 and m<int(s)) for s,opts in plan['rule'].items())
    return dict(design=plan['name'],world=name,G=gain(name),B=B,n=n,K=K,L=L,n_count=n0,j_count=j0,err=err,reps=reps,
           multilevel=p.mean(),count=q.mean(),difference=dif,lo=dif-half,hi=dif+half,all_same_n=same.mean(),partial=short)
def run(i):
    name,B=jobs[i]
    plan=build(name,B,11927709+i*60000)
    (D/f'plan{i}.json').write_text(json.dumps(plan,indent=1))
    r=[test(plan,name,901388+i*900)]
    for k,other in enumerate(['P','Q','R','deepseek-0','deepseek-1','null','tie0.02','tie0.01']):
        if other==name:continue
        r.append(test(plan,other,901400+i*900+k,reps=4000))
    for ix,e in enumerate([.00025,3/2200]):
        r.append(test(plan,name,901600+i*900+ix,e,reps=6000))
    save(f'result{i}.csv',r)
    print(i,r[0],flush=True)
if __name__=='__main__':
    for i in range(len(jobs)):
        if i%3==int(sys.argv[1]):run(i)
