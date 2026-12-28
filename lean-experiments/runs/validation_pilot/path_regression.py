"""Force the complete saved original suffix in four homogeneous slots. No new draws."""
from sample_gpu import *
from analyze import prob, tv, write

@torch.inference_mode()
def replay(m):
    base=out/m
    env=read(base/'env.json')
    assert env['torch']==torch.__version__ and env['transformers']==transformers.__version__
    model=AutoModelForCausalLM.from_pretrained(env['src'],local_files_only=True,dtype=torch.bfloat16,attn_implementation='sdpa').eval().to('cuda')
    rows=[]
    for t in (128,256,768):
        cases=[c['pid'] for c in read(base/f'controls-{t}.json')]
        if m=='deepseek' and t==128: cases.append('lean_workbook_plus_29081')
        for pid in cases:
            r=read(base/'raw'/f'{pid}-A{t}.json')
            p=env['prompts'][pid]+r['tokens'][:t]
            tail=r['tokens'][t:]
            assert len(tail) and len(tail)<=t and r['input_sha']==sha(str(p).encode())
            w=(len(p)+7)//8*8
            pad=w-len(p)
            values=torch.tensor([[0]*pad+p+tail]*4,device='cuda')
            pos=(torch.arange(w+t,device='cuda')-pad).clamp_min(0).repeat(4,1)
            keys=torch.zeros((4,1,1,w+t),device='cuda',dtype=torch.bfloat16)
            keys[:,:,:,:pad]=float('-inf')
            tri=torch.full((w,w),float('-inf'),device='cuda',dtype=torch.bfloat16).triu_(1)
            cache=KV(model.config,w+t)
            diffs=[]; unequal=[]; scores=[]
            for i in range(len(tail)):
                s=0 if i==0 else w+i-1
                e=w+i
                pred=model(input_ids=values[:,s:e].contiguous(),position_ids=pos[:,s:e],
                    attention_mask=keys[:,:,:,:e]+tri if not i else keys[:,:,:,:e],
                    use_cache=True,past_key_values=cache,logits_to_keep=1).logits[:,-1]
                logits,idx=pred.float().topk(20,dim=-1)
                states=list(zip(idx.tolist(),logits.tolist()))
                ps=list(map(prob,states))
                if not i: drift=tv(ps[0],prob(r['top20']))
                diffs.append(max(tv(ps[0],q) for q in ps[1:]))
                if diffs[-1]>1.e-10: unequal.append(i)
                scores.append(any(a!=states[0] for a in states[1:]))
            assert cache.get_seq_length()==w+len(tail)-1
            row=dict(model=m,pid=pid,cut=t,width=w,slots=4,positions=len(tail),unequal_top20=sum(scores),
                     unequal_law=len(unequal),max_tv=max(diffs),first_tv_vs_production=drift,offsets=unequal)
            print(row,flush=True)
            rows.append(row)
    return rows

if __name__=='__main__':
    rows=[]
    for m in ('deepseek','goedel'):
        rows.extend(replay(m))
        torch.cuda.empty_cache()
    write('path_regression.csv',rows)
