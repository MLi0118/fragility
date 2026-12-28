from fixed import *
from policy import next_step,charge,PRICE

def make_trial(cpu,master,m,i,row):
    key=seed(master,m,i)
    swapped=bool(seed(key,'swap')%2)
    prompt=cpu.ids(cpu.prompt(row['statement']))
    assert 0<len(prompt)<=512
    return dict(index=i,key=key,row=row,prompt=prompt,swap=swapped,coin=bool(seed(key,'coin')%4),
                streams={},ends={},outcomes={},route='',cost=0)

def stream(case,arm,t):
    if arm in 'AB':
        arm='R'+str(int((arm=='B')^case['swap']))
    return seed(case['key'],arm,t)

def generate(dec,items,label):
    # A fresh reference starts at zero. S and T only see the first 128 saved IDs.
    units=[]
    for case,arm in items:
        start={'A':0,'B':0,'S':128,'T':128,'E':64}[arm]
        assert arm not in case['streams']
        case['streams'][arm]=[]
        prefix=case['ends']['A'][:start] if start else []
        units.append((case,arm,start,prefix))
    for t in ENDS:
        pending=[]
        for case,arm,start,prefix in units:
            if t<start or (prefix and prefix[-1] in dec.cpu.eos):continue
            assert len(prefix)==t
            pending.append((case,arm,prefix))
        for offset in range(0,len(pending),SLOTS):
            group=pending[offset:offset+SLOTS]
            jobs=[(case['prompt']+prefix,stream(case,arm,t)) for case,arm,prefix in group]
            result=dec.segment(jobs,t,label)
            for (case,arm,prefix),z in zip(group,result,strict=True):
                case['streams'][arm].append(z)
                prefix.extend(z['tokens'])
    for case,arm,start,prefix in units:
        assert len(prefix)==256 or prefix[-1] in dec.cpu.eos
        case['ends'][arm]=prefix

def judge_items(judge,items,duplicate):
    for case,arm in items:
        if arm in 'STE' and case['ends'][arm]==case['ends']['A'] and len(case['streams'][arm])==0:
            v=dict(status=case['outcomes']['A']['status'],absorbed=True)
        else:v=judge.check(case['row'],case['ends'][arm],duplicate)
        case['outcomes'][arm]=v

def audit(dec,judge,cases,duplicate=False,available=3300):
    # Reserve A and S together. For groups of >1 the scheduler reserves
    # all six half-units per trial before launch. For a singleton check each call.
    assert available>=3*len(cases) and (len(cases)==1 or available>=6*len(cases))
    items=[(c,'A') for c in cases]
    for level in range(4):
        if not items:break
        if sum(PRICE[a] for c,a in items)>available:
            assert len(cases)==1
            cases[0]['partial']=True
            return
        available-=sum(PRICE[a] for c,a in items)
        generate(dec,items,'audit'+str(level))
        judge_items(judge,items,duplicate)
        after=[]
        for case,arm in items:
            case['route']+=arm
            case['cost']=charge(case['route'])
            y={k:None if v['status']=='unknown' else int(v['status']=='solved') for k,v in case['outcomes'].items()}
            step=next_step(y,case['coin'])
            if type(step)==int:case['hit']=step
            else:after.append((case,step))
        items=after
    assert not items and all('hit' in c for c in cases)

def save_atomic(f,data):
    tmp=f.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False))
    tmp.replace(f)
