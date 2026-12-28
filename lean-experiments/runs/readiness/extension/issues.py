from independent import *
from collections import defaultdict
def examples(tag='external'):
    path=D/tag
    groups=defaultdict(list)
    for f in sorted(path.glob('raw-*.json')):
        b=read(f);v=read(f.with_name(f.name.replace('raw','lean')))
        for c,y in zip(b['cases'],v['labels']):
            for a,out in y.items():
                if out.get('absorbed'):continue
                u=c['fourth']['ends']['S'] if a=='U' else c['ends'][a]
                groups[c['row']['problem_id'],tuple(u)].append((c['row'],c['index'],c.get('t',-1),a,out))
    return groups
if __name__=='__main__':
    g=examples()
    unk=Counter()
    for (pid,tok),ls in g.items():
        ss=set(l[-1]['status'] for l in ls)-{'unknown'}
        if len(ss)>1:
            print('mismatch',pid,Counter(l[-1]['status'] for l in ls))
            for code in ss:
                v=next(l for l in ls if l[-1]['status']==code)
                print(v[1:4],str(v[-1]['first'].get('verification',{}).get('messages',[]))[-300:])
        for row,i,t,a,out in ls:
            if out['status']!='unknown':continue
            one,two=out['first'],out['second']
            unk[pid]+=1
            print('unknown',i,t,a,pid,one['status'],str(one.get('detail',''))[:70],round(one['seconds'],3),two['status'] if two else None,ss)
    print('unresolved',unk)
