"""Read-only teacher-forced controls on saved tokens, no new theorem attempts."""
from sample_gpu import *
from shape_test import run_shape
from analyze import prob,tv,write
def one(model,inputs,future,batch=3,stock=False,change=False,pad=0,last=False,unmasked=False):
    length=len(inputs)
    w=((length+7)//8)*8+pad if not unmasked else length
    nout=len(future)
    x=torch.tensor([[0]*(w-length)+inputs]*batch,device='cuda')
    if change:x[1:,-min(length,55):]=1
    pos=torch.arange(w+nout,device='cuda').sub(w-length).clamp_min(0).expand(batch,-1)
    keys=torch.zeros((batch,1,1,w+nout),device='cuda',dtype=torch.bfloat16)
    keys[:,:,:,:w-length]=float('-inf')
    pre=keys[:,:,:,:w]+torch.full((w,w),float('-inf'),device='cuda',dtype=torch.bfloat16).triu_(1)
    cache=DynamicCache(config=model.config) if stock else KV(model.config,w+nout)
    def logits(x,i,j,mask):
        y=model(input_ids=x,position_ids=pos[:,i:j],attention_mask=mask,past_key_values=cache,
           use_cache=True,logits_to_keep=1).logits[:,-1]
        l,t=torch.topk(y.float(),20,dim=-1)
        return [t[0].tolist(),l[0].tolist()]
    start=stamp()
    if last:
        logits(x[:,:-1],0,w-1,pre[:,:,:-1,:-1])
        first=logits(x[:,-1:],w-1,w,keys[:,:,:,:w])
    else:first=logits(x,0,w,None if unmasked else pre)
    mid=stamp()
    seq=[first]
    for i,tok in enumerate(future[:-1],w):
        other=torch.full((batch,1),tok,device='cuda',dtype=torch.long)
        if change:other[1:,0]=1
        seq.append(logits(other,i,i+1,None if unmasked else keys[:,:,:,:i+1]))
    assert cache.get_seq_length()==w+nout-1
    return seq,mid-start,stamp()-mid
@torch.inference_mode()
def run_controls(m):
    base=out/m;env=read(base/'env.json')
    src=DEFAULT if m=='goedel' else DS
    model=AutoModelForCausalLM.from_pretrained(src,local_files_only=True,dtype=torch.bfloat16,attn_implementation='sdpa').eval().to('cuda')
    details=[];results=[]
    for t in (128,256,768):
        for trial in read(base/f'controls-{t}.json'):
            pid=trial['pid']
            a=read(base/'raw'/f'{pid}-A{t}.json')
            tokens=env['prompts'][pid]+a['tokens'][:t]
            future=trial['draws'][0]
            params={'base':{},'stock_matched':dict(stock=True),'other_neighbors':dict(change=True),
                     'solo':dict(batch=1),'pad32':dict(pad=32),'incremental_last':dict(last=True),
                     'solo_stock':dict(batch=1,stock=True),'solo_no_pad':dict(batch=1,stock=True,unmasked=True)}
            paths={k:one(model,tokens,future,**args) for k,args in params.items()}
            draws=np.random.Generator(np.random.PCG64(a['seed'])).random(len(future))
            def replay(seq):
                return [list(p)[min(len(p)-1,int((np.cumsum(list(p.values()))<=u).sum()))] for p,u in zip(map(prob,seq),draws)]
            details.append(dict(pid=pid,cut=t,paths=paths,future=future))
            for k,(seq,pre,dec) in paths.items():
                root='solo' if k=='solo_stock' else ('solo_stock' if k=='solo_no_pad' else 'base')
                ref=paths[root][0]
                dist=[tv(prob(x),prob(y)) for x,y in zip(ref,seq)]
                expected=replay(ref)
                pred=replay(seq)
                results.append(dict(model=m,cut=t,pid=pid,variant=k,reference=root,n=len(seq),
                   unequal=sum(z>1.e-10 for z in dist),max_tv=max(dist),mean_tv=np.mean(dist),
                   changed_tokens=sum(z!=v for z,v in zip(expected,pred)),reproduced_initial_draw=pred==future,
                   first_tv_vs_pilot=tv(prob(seq[0]),prob(trial['first'][0])),prefill_s=pre,decode_s=dec))
            print(m,t,pid,[(r['variant'],r['unequal'],r['changed_tokens']) for r in results[-len(paths):]],flush=True)
    save(base/'teacher.json',details)
    run_shape(m,model)
    return results
if __name__=='__main__':
    rows=[]
    for m in ('goedel','deepseek'):
        rows+=run_controls(m)
        torch.cuda.empty_cache()
    write('teacher.csv',rows)
