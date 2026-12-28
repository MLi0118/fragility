from engine import *
out=[]
for label in ['0','1','2','3','4','5','6','7','8','9','_joint1650','_joint3000']:
    d=json.loads(Path(f'plan{label}.json').read_text())
    B=d['B']; ns=['P','Q','R'] if label.startswith('_') else [d['name']]
    for name in ns:
        for e in [.00025,3/2200]:
            seed=19441710+len(out)*5
            a=trials(name,d['n'],B,d['K'],d['L'],seed,10000,e)
            safe=evaluate(a,B,d['rule'])
            # Under iid errors across jobs, unknowns are actual permanent flags
            # in the observed iid distribution, no marginalization over s needed.
            a[:,1]=0
            improved=evaluate(a,B,d['rule'])
            count=replay(trials(name,d['n0'],B,1,0,seed+1,10000,e,cs=np.array([1000],np.int32)),B,d['j0'])
            out.append(dict(plan=label,name=name,B=B,err=e,conservative=safe.mean(),iid=improved.mean(),count=count.mean(),reps=len(a)))
save('missing.csv',out)
