from shape import *
import glob
from collections import defaultdict
from calibrate import critical
def observed(tag):
    verdicts={z['key']:z['out']['status'] for z in map(json.loads,(E/'fresh'/(tag+'.jsonl')).read_text().splitlines())}
    import hashlib
    d=defaultdict(dict)
    for f in sorted((E/tag).glob('raw-*.json')):
        b=read(f)
        for c in b['cases']:
            for a in c['route']+('U' if 'fourth' in c else ''):
                y=c['fourth']['ends']['S'] if a=='U' else c['ends'][a]
                code=verdicts[hashlib.sha256(json.dumps([c['row']['statement'],y]).encode()).hexdigest()]
                if code!='unknown':d[c['index']][c.get('t',-1),a]=int(code!='solved')
    for i in range(1680):
        row=d[i]
        try:
            j=sum(row[-1,a] for a in 'ASTU')
            if j==0 or (j==4 and row[0,'E']) or row[999,'B']==0:yield 0;continue
            yield (1+sum(row[t,'B'] for t in range(8)),j+sum(row[t,a] for t in range(8) for a in 'ST'),sum(row[t,'E'] for t in range(9)))
        except KeyError:yield -1
def run():
    rows=[]
    for tag in ('external','goedel'):
        sample=list(observed(tag))
        print(tag,'missing',sample.count(-1),'complete',sum(type(c)==tuple for c in sample))
        for f in [None,*sorted(D.glob('sliced-*.json')),*sorted(D.glob('joint-*.json'))]:
            table=BASE if not f else np.array(read(f)['scores']).reshape(shape)/S
            for miss in [0,.25,1]:
                y=np.array([table[c] if type(c)==tuple else -c*miss for c in sample])
                a=np.maximum(0,2*y-1).mean();b=2*np.minimum(y,1-y).mean()
                row=dict(tag=tag,rule=f.name if f else 'base',missing=miss,proxy=50*(2*a+b),one=a,half=b)
                for n in [1440,2400,3360,3840]:row[str(n)]=power(n,20,9,critical(n,1),a,b)
                print(tag,row['rule'],miss,*[round(row[k],3) for k in ('proxy','1440','2400','3360','3840')])
                rows.append(row)
    save(D/'forecasts.csv',rows)
if __name__=='__main__':run()
