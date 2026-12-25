"""Optimistic output savings from stopping as soon as a parsed handoff would work.
Charge through the token containing the end of the final retained line, excluding
trailing whitespace. Do not charge lookahead, predicting the handoff or failed probes."""
from stripped import *
def main():
    tok=token()
    out=[]
    for r in pairs():
        v=record(r);s=r['s'];d=read(D/'raw'/f"{r['idx']}.json")
        assert v['root']==cache(s,'  '+CLOSE)['ok'] or v['root']
        options=[]
        if not v['root']:
            for j,b in proposals(r):
                if j=='bare' or not cache(s,b)['ok']:continue
                target=plain(b)
                assert target.startswith('  -- Plan:')
                text=target[len('  -- Plan:'):]
                assert d['raw'].startswith(text)
                k=next(i for i in range(1,len(d['ids'])+1) if tok.decode(d['ids'][:i],skip_special_tokens=False).startswith(text))
                options.append((k,j,1-read_one(s,target)))
        full=(1-v['root'])*v['n']
        need=[o for o in options if o[2]]
        out.append(dict(model=r['model'],pid=r['pid'],root=v['root'],root_plus_raw=v['root_control'],tokens=full,
            solver_tokens=need[0][0] if need else full,any_tokens=options[0][0] if options else full,
            solver_win=int(v['root_control'] or bool(need)),any_win=int(v['root_control'] or bool(options))))
    export('savings',out)
    summary=[]
    for m in ['aware','concise']:
        g=[r for r in out if r['model']==m]
        u={k:sum(r[k] for r in g) for k in g[0] if k not in ('pid','model')}
        summary.append(dict(model=m,**u,solver_saving=1-u['solver_tokens']/u['tokens'],any_saving=1-u['any_tokens']/u['tokens']))
    export('savings_summary',summary)
if __name__=='__main__':main()
