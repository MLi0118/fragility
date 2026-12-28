"""One frozen geometry per segment. No resizing, no cross-row sampling state."""
from judge import *
from setup_dev import digest,read
sys.path.insert(0,str(HERE.parent/'validation_pilot'))
from sample_gpu import torch, np, transformers, AutoModelForCausalLM, KV, stamp, DEFAULT, DS
import hashlib
SLOTS=12
ENDS={0:64,64:128,128:256}
def seed(key,*parts):
    return int(digest(json.dumps([key,*parts]).encode())[:32],16)
def uniforms(s,n):
    return np.random.Generator(np.random.PCG64(s)).random(n)

class Decoder:
    def __init__(self,m):
        self.m=m
        self.cpu=CPU(m)
        env=read(HERE.parent/'validation_pilot'/m/'env.json')
        assert (torch.__version__,transformers.__version__,np.__version__,torch.cuda.get_device_name())==tuple(env[k] for k in ('torch','transformers','numpy','gpu'))
        self.model=AutoModelForCausalLM.from_pretrained(DEFAULT if m=='goedel' else DS,
            local_files_only=True,dtype=torch.bfloat16,attn_implementation='sdpa').eval().to('cuda')
        self.timings=[]
    @torch.inference_mode()
    def segment(self,jobs,start,label):
        # jobs = (complete input IDs, random stream). Inactive rows have no stream.
        b=SLOTS
        cap=ENDS[start]-start
        w=512+start
        assert 0<len(jobs)<=b and all(start<len(p)<=w for p,s in jobs)
        lengths=[len(p) for p,s in jobs]+[1]*(b-len(jobs))
        ids=[([0]*(w-len(p))+p) for p,s in jobs]+[[0]*w]*(b-len(jobs))
        x=torch.tensor(ids,device='cuda')
        pos=(torch.arange(w+cap,device='cuda')[None,:]-w+torch.tensor(lengths,device='cuda')[:,None])
        keys=torch.zeros((b,1,1,w+cap),device='cuda',dtype=torch.bfloat16)
        keys.masked_fill_(pos[:,None,None,:]<0,float('-inf'))
        pos=pos.clamp_min(0)
        pre=keys[:,:,:,:w]+torch.full((w,w),float('-inf'),dtype=torch.bfloat16,device='cuda').triu_(1)
        cache=KV(self.model.config,w+cap)
        noise=np.zeros((b,cap))
        for i,(_,s) in enumerate(jobs):noise[i]=uniforms(s,cap)
        seq=[[] for _ in jobs]
        laws=[hashlib.sha256() for _ in jobs]
        first=[]
        active=set(range(len(jobs)))
        t0=stamp()
        for n in range(cap):
            z=self.model(input_ids=x,attention_mask=pre if n==0 else keys[:,:,:,:w+n],
                 position_ids=pos[:,0 if not n else w+n-1:w+n],
                 past_key_values=cache,use_cache=True,logits_to_keep=1).logits[:,-1]
            if not n:mid=stamp()
            logits,idx=torch.topk(z.float(),20,dim=-1)
            scores=logits.cpu().numpy().astype(float)
            idx=idx.cpu().numpy()
            cum=np.exp((scores-scores[:,0:1])/.7).cumsum(axis=1)
            assert np.isfinite(cum).all()
            last=(cum<.95*cum[:, -1:]).sum(axis=1)
            mass=cum[np.arange(b),last]
            choices=np.minimum((cum<=mass[:,None]*noise[:,n,None]).sum(axis=1),last)
            nxt=np.zeros(b,dtype=np.int64)
            for i in tuple(active):
                if not n:first.append((i,[idx[i].tolist(),scores[i].tolist()]))
                laws[i].update(idx[i].tobytes()+scores[i].tobytes())
                tok=int(idx[i,choices[i]])
                seq[i].append(tok)
                if tok in self.cpu.eos:active.remove(i)
                else:nxt[i]=tok
            if not active:break
            x=torch.tensor(nxt,device='cuda').view(b,1)
        end=stamp()
        assert all(cache.get_seq_length(j)==w+n for j in range(self.model.config.num_hidden_layers))
        self.timings.append(dict(label=label,start=start,width=w,batch=b,active=len(jobs),prefill=sum(lengths[:len(jobs)]),
            generated=sum(map(len,seq)),steps=n+1,prefill_seconds=mid-t0,decode_seconds=end-mid,peak=torch.cuda.max_memory_allocated()))
        return [dict(tokens=y,trace=laws[i].hexdigest(),top20=dict(first)[i],seed=s,
                     input_hash=digest(str(p).encode()),start=start,slot=i) for i,((p,s),y) in enumerate(zip(jobs,seq))]
