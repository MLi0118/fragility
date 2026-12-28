"""Additional forward passes on already-saved IDs. No sampled tokens or new proofs."""
from sample_gpu import *
from analyze import prob,tv
from itertools import combinations

def first(model,prompts,w):
    # Full masked prefill with the same positions as the pilot.
    b=len(prompts)
    x=torch.tensor([[0]*(w-len(p))+p for p in prompts],device='cuda')
    length=torch.tensor([w-len(p) for p in prompts],device='cuda')
    indices=torch.arange(w,device='cuda')[None,:]-length[:,None]
    keys=torch.zeros((b,1,1,w),dtype=torch.bfloat16,device='cuda')
    keys.masked_fill_(indices[:,None,None,:]<0,float('-inf'))
    tri=torch.full((w,w),float('-inf'),device='cuda',dtype=torch.bfloat16).triu_(1)
    cache=KV(model.config,w+128)
    scores=model(input_ids=x,position_ids=indices.clamp_min(0),attention_mask=keys+tri,
        use_cache=True,past_key_values=cache,logits_to_keep=1).logits[:,-1]
    l,t=torch.topk(scores.float(),20,dim=-1)
    return list(zip(t.tolist(),l.tolist()))

def run_shape(m,model):
    base=out/m
    env=read(base/'env.json')
    checks=[]
    for t in [128,256,768]:
        for pid,prompt in env['prompts'].items():
            r=read(base/'raw'/f'{pid}-A{t}.json')
            if r['absorbed']:continue
            p=prompt+r['tokens'][:t]
            w=(len(p)+7)//8*8
            ref=first(model,[p,p,p],w)
            checks.append(dict(cut=t,pid=pid,width=w,within=max(tv(prob(a),prob(b)) for a,b in combinations(ref,2)),
                    vs_actual=tv(prob(r['top20']),prob(ref[0])),first=ref[0]))
    print(m,'matched',len(checks),'within',sum(x['within']>0 for x in checks),
          'vs actual',sum(x['vs_actual']>0 for x in checks),flush=True)
    save(base/'shape.json',checks)
    if m!='deepseek':return
    pid='lean_workbook_plus_29081'
    r=read(base/'raw'/f'{pid}-A128.json')
    p=env['prompts'][pid]+r['tokens'][:128]
    data=[]
    for bs,w in [(15,448),(13,448),(15,504),(13,504)]:
        for diff in [False,True]:
            batch=[p]*bs
            if diff:
                batch=[p]+[p[:-16]+[1]*16]*(bs-2)+[p]
            records=first(model,batch,w)
            data.append(dict(bs=bs,width=w,different_neighbors=diff,first=records[0],last=records[-1]))
            print(bs,w,diff,prob(records[0]),prob(records[-1]),flush=True)
    save(base/'drift.json',data)
