"""Check whether the early result persists when Goedel is already asked to be concise.
Same theorem seeds, both streams, same 256 cap. Compare stronger intros vs drop-last.
"""
from replicate import *
def stream():
    root=R/'phase4'/'concise'
    for i in range(2):
        for r in read(R/'phase4/protocol.json')['rows']:
            pid=r['problem_id']
            path=root/'verified'/pid/('ab'[i]+'_256.json')
            if not path.exists():continue
            v=read(path)
            if v['stopped'] or v['status']=='solved':continue
            x=dict(pid=pid,statement=r['statement'],split=r['split'],body=v.get('body') or '')
            yield 'concise',256,x,'ab'[i]+'_drop',drop(x)
            yield 'concise',256,x,'ab'[i]+'_intro','  intros\n  try simp_all\n  all_goals ('+close()+')'
if __name__=='__main__':batch('concise',stream(),3)
