from fresh import *
from after import done
def audit():
    dest=D/'audited';dest.mkdir(exist_ok=True)
    with Pool() as pool:
        while True:
            complete=all((D/(n+'_plan.json')).exists() and done(n) for n in ('search','exit','reclaim','claims')) and len(list((D/'fresh').glob('*.json')))==40
            pending=[]
            for folder in ['search','fresh']:
                for p in (D/folder).glob('*.json'):
                    new=dest/(folder+'_'+p.name)
                    if new.exists():continue
                    try:x=read(p)
                    except json.JSONDecodeError:continue
                    if x['ok']:pending.append((x,new))
            for x,new in pending:
                v=verify(pool,x['statement'],x['body'])
                if not v['ok'] or v['audit']!=x['audit']:raise RuntimeError(str(new))
                write(new,v)
            if pending:print('audited',len(list(dest.glob('*.json'))),flush=True)
            if complete:break
            time.sleep(6)
if __name__=='__main__':audit()
