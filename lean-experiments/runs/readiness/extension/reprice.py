"""Preserve original claims separately from the post-run verification checks."""
from fresh import inventory,read,D,O,Counter
from scores import F,upper,bound,binary,multi,rounded,S
from collections import defaultdict
from pathlib import Path
import sys,json,csv
def fail(s):return None if s=='unknown' else int(s!='solved')
def price(x,u):return rounded(F(1) if x is None else x,u)
def recalc(tape,active64,wide):
    # A new route may lack planned observations. Count against passage in that case.
    y=[tape.get((-1,a)) for a in 'ASTU']
    if None in y:return None
    j=sum(y)
    if j==0:return F(0)
    if j==4:
        if not wide or not active64:return F(0)
        if tape.get((0,'E')) is None:return None
        if tape[0,'E']==1:return F(0)
    if tape.get((999,'B')) is None:return None
    if not tape[999,'B']:return F(0)
    q=[tape.get((t,'B')) for t in range(8)]
    x=[tape.get((t,a)) for t in range(8) for a in 'ST']
    if None in q+x:return None
    if not wide:return binary(sum(q)+1,j+sum(x))
    z=[tape.get((t,'E')) for t in range(9)]
    if None in z:return None
    return multi(sum(q)+1,j+sum(x),sum(z))
def activate(tag,partial=False):
    root=(O/'test' if tag=='prior' else D/tag)
    dat=inventory(tag)
    result={};tot=Counter();statuses=Counter();seen=Counter();cross=Counter()
    for line in (D/'fresh'/(tag+'.jsonl')).open():
        t=json.loads(line);r=t['out'];key=t['key']
        assert key in dat and key not in result
        result[key]=r['status'];statuses[r['status']]+=1
        tot['disagreement']+=int(r['first']['status']!=r['second']['status'])
        tot['seconds']+=r['first']['seconds']+r['second']['seconds']
        if r['status']=='solved':
            assert r['first']['verification']['audit']==r['second']['verification']['audit']
    print(tag,'done',len(result),len(dat),tot,statuses,flush=True)
    if not partial:assert result.keys()==dat.keys()
    bad=[set(),set()];missing=[set(),set()];new=defaultdict(dict);old=defaultdict(dict)
    for key in result:
        now=fail(result[key]);obs=dat[key]['uses']
        for stage,i,t,a,status in obs:
            was=fail(status)
            cross[status,result[key]]+=1
            old[i][t,a]=was;new[i][t,a]=now
            if was!=now or was is None:
                for j in range(2):
                    if j==0 and stage not in ('screen','ref','first'):continue
                    bad[j].add(i)
                    if was is None:missing[j].add(i)
    print('discrepant or unresolved draws',list(map(len,bad)),'original unknown',list(map(len,missing)))
    print('changes',[(e,n) for e,n in cross.items() if fail(e[0])!=fail(e[1])])
    if partial:return
    active={}
    for f in sorted(root.glob('raw-*.json')):
        b=read(f)
        if b['stage'] not in ('screen','lateBST'):continue
        for c in b['cases']:
            i=c['index'];t=c.get('t',-1)
            if t==-1:active[i]=len(c['streams']['A'])>1
            for a in ('STU' if t==-1 else 'ST'):
                if (t,a) not in old[i]:
                    assert not (c['fourth']['streams']['S'] if a=='U' else c['streams'][a])
                    new[i][t,a]=new[i][-1,'A']
                    old[i][t,a]=old[i][-1,'A']
    tickets=read(root/'tickets.json')
    n=len(tickets);assert n==1680
    if tag=='prior':tickets=[[u*100] for u in tickets]
    official=read(O/'decision.json' if tag=='prior' else D/(tag+'-result.json'))
    results={}
    for j,name in enumerate(['mid'] if tag=='prior' else ['mid','wide']):
        scale=2-j
        vals=[];nr=unobs=raw=0
        for i,tickets_i in enumerate(tickets):
            x=recalc(old[i],active[i],j)
            y=recalc(new[i],active[i],j)
            ticket=tickets_i[j]
            a=price(x,ticket);b=price(y,ticket)
            if i not in bad[j]:assert a==b
            u=20 if i in bad[j] else a
            assert u>=max(a,b)
            nr+=int(x is None);unobs+=int(y is None);raw+=a
            vals.append(dict(i=i,original=a,envelope=u,isolated=b,affected=i in bad[j]))
        assert raw==(official if tag=='prior' else official[name])['points']
        print(name,'unobserved or unknown on isolated route',unobs,flush=True)
        with (D/'fresh'/(tag+'-'+name+'.csv')).open('w') as fp:
            writer=csv.DictWriter(fp,vals[0].keys());writer.writeheader();writer.writerows(vals)
        results[name]=dict(unknown_original=nr,affected=len(bad[j]),unknown_new=unobs)
        for rule in ['envelope','isolated']:
            pts=sum(r[rule] for r in vals)
            adj=20 if tag=='prior' else 80
            p=bound(n,pts,scale,50)[0]
            b=upper(n,pts,scale,adj)
            z=dict(points=pts,p_value=float(p),upper_pp=b,alpha=1/adj)
            print(name,rule,z,flush=True)
            results[name][rule]=z
    (D/'fresh'/(tag+'.json')).write_text(json.dumps(results,indent=2))
if __name__=='__main__':
    for tag in sys.argv[1:]:
        if tag!='--partial':activate(tag,'--partial' in sys.argv)
