from exits import *
def recover(r):
    # Replay each complete top-level proof fragment transactionally. A failed
    # block rolls back and later fragments can still exploit surviving facts.
    out=[]
    try:steps=inspect(r['body'])
    except ValueError:steps=[]
    for s in steps:
        lines=[l for l in s['text'].splitlines() if l.strip() and not l.lstrip().startswith('--')]
        if not lines:continue
        code=lines[0].strip()
        if code.startswith(('·','|','<;>','_ ','.')):continue
        n=len(lines[0])-len(lines[0].lstrip())
        if any(len(l)-len(l.lstrip())<n for l in lines):continue
        out.append('  try\n'+'\n'.join('    '+l[n:] for l in lines))
    if not out:return '  '+close()
    return '\n'.join(out)+'\n  all_goals ('+close()+')'
def stream():
    for m,r in groups():
        yield m,0,r,'replay',recover(r)
    for m,t,r in collect():
        try:st=inspect(r['body'])
        except ValueError:st=[]
        p=''.join(s['text'] for s in st[:-1])
        if p.strip():
            pad=next(len(l)-len(l.lstrip()) for l in p.splitlines() if l.strip() and not l.strip().startswith('--'))
            b=p+' '*pad+'all_goals ('+close()+')'
        else:b='  '+close()
        yield m,t,r,'drop_last',b
if __name__=='__main__':batch('reclaim',stream(),2)
