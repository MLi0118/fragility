from protocol import *
from calibrate import critical
import shape
def freeze():
    import pins
    pins.check()
    assert not (D/'freeze.json').exists()
    assert (shape.exact(T['wide'])>=0).all()
    from optimize import verify as check
    assert not check(T['mid'])
    info={'bindings':bindings()}
    for tag,(model,name,n,cap) in SET.items():
        meta={}
        for a,scale in [('wide',1),('mid',2)]:
            meta[a]=dict(cut=critical(n,scale,denom(tag,a)),den=denom(tag,a))
        print(tag,meta,flush=True);info[tag]=meta
    for tag in SET:
        root=D/tag;root.mkdir()
        plan=schedule(tag,secrets.token_hex(32))
        save(root/'schedule.json',plan)
        save(root/'tickets.json',[{a:secrets.randbelow(T[a]['scale']) for a in T} for _ in range(plan['n'])])
        info[tag]['files']=[sha(root/f) for f in ['schedule.json','tickets.json']]
    save(D/'freeze.json',info)
    print('freeze sha256',sha(D/'freeze.json'),flush=True)
if __name__=='__main__':
    assert __debug__
    freeze()
