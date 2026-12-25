from check import *
def until(f):
    while not f():time.sleep(12)
def audit_ready(n):
    # Read only files atomically moved into place after a completed verification.
    files=[f for f in sorted((D/'checked').glob('*.json')) if not (D/'audit'/f.name).exists() and read(f)['ok']]
    print('independent audit',len(files),flush=True)
    audit(n,files)
if __name__=='__main__':
    for cap in [90,176]:
        until(lambda:len(list((D/'raw').glob('*.json')))>=cap)
        process(fresh(cap),2 if cap==90 else 5)
        print('verified all samples through',cap,flush=True)
        audit_ready(2 if cap==90 else 4)
    until(lambda:len(list((D/'checked').glob('*.json')))>=1866+len({sha(r['s']+'\n'+b) for r in fresh() for b in (r['b'],proposal(r['b']),ROOTBODY) if b}))
    audit_ready(3)
