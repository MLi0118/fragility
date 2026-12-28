"""Bounded paired diagnostic. Only local, fixed checkpoints and trusted prompts. No Lean execution."""
import os
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
os.environ['PYTORCH_ALLOC_CONF']='expandable_segments:True'
from pathlib import Path
import sys,time,json,hashlib
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parents[1]))
import torch,numpy as np,transformers
from transformers import AutoModelForCausalLM,DynamicCache
from phase4 import CPU,DEFAULT,DS
torch.set_num_threads(2)
torch.backends.cuda.enable_cudnn_sdp(False)
plan=json.loads((out/'protocol.json').read_text())
clock=time.perf_counter
def sha(data):return hashlib.sha256(data).hexdigest()
def save(path,data):
    t=path.with_suffix('.tmp')
    t.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False))
    t.replace(path)
def read(p):return json.loads(p.read_text())
def stamp():
    torch.cuda.synchronize()
    return clock()
class KV(DynamicCache):
    # Plain full attention. Avoid copying all previous keys and values on every step.
    def __init__(self,config,capacity):
        super().__init__(config=config)
        self.bufs={}
        self.capacity=capacity
    def update(self,key_states,value_states,layer_idx,*args,**kwargs):
        if layer_idx not in self.bufs:
            b,h,n,d=key_states.shape
            self.bufs[layer_idx]=[key_states.new_empty((b,h,self.capacity,d)),value_states.new_empty((b,h,self.capacity,d)),0]
        k,v,i=self.bufs[layer_idx]
        j=i+key_states.shape[2]
        k[:,:,i:j,:].copy_(key_states)
        v[:,:,i:j,:].copy_(value_states)
        self.bufs[layer_idx][2]=j
        return k[:,:,:j,:],v[:,:,:j,:]
    def get_seq_length(self,layer_idx=0,*args,**kwargs):
        return self.bufs[layer_idx][2] if layer_idx in self.bufs else 0
def sample_batch(model,cpu,jobs,cap,standard=False):
    # Left padding with explicit positions. Never sample padded prompt tokens.
    b=len(jobs); w=((max(len(j['input']) for j in jobs)+7)//8)*8
    noise=np.asarray([np.random.Generator(np.random.PCG64(j['seed'])).random(cap) for j in jobs])
    seq=[[] for _ in jobs]; stops=set()
    mask=torch.ones((b,w+cap),dtype=torch.long,device='cuda')
    x=torch.zeros((b,w),dtype=torch.long,device='cuda')
    for i,j in enumerate(jobs):
        x[i,-len(j['input']):]=torch.tensor(j['input'],device='cuda')
        mask[i,:w-len(j['input'])]=0
    pos=(mask.cumsum(-1)-1).clamp_min(0)
    cache=DynamicCache(config=model.config) if standard else KV(model.config,w+cap)
    # Explicit aligned additive mask avoids a noncontiguous SDPA bias on this GPU.
    keys=torch.zeros((b,1,1,w+cap),dtype=torch.bfloat16,device='cuda')
    keys.masked_fill_(mask[:,None,None,:]==0,float('-inf'))
    tri=torch.full((w,w),float('-inf'),device='cuda',dtype=torch.bfloat16).triu_(1)
    prefill=keys[:,:,:,:w]+tri
    t0=stamp()
    for n in range(cap):
        z=model(input_ids=x,attention_mask=(prefill if n==0 else keys[:,:,:,:w+n]),position_ids=pos[:,(0 if not n else w+n-1):w+n],
            past_key_values=cache,use_cache=True,logits_to_keep=1).logits[:,-1,:]
        if n==0:t1=stamp()
        # Retain at least the token crossing the 95% top-20 mass cutoff.
        l,idx=torch.topk(z.float(),20,dim=-1)
        scores=l.cpu().numpy().astype(float); ids=idx.cpu().numpy()
        a=np.exp((scores-scores[:,:1])/.7).cumsum(1)
        assert np.isfinite(a).all()
        stop=(a<.95*a[:,-1:]).sum(1)
        mass=a[np.arange(b),stop]
        chosen=(a<=noise[:,n,None]*mass[:,None]).sum(1)
        toks=ids[np.arange(b),chosen]
        if n==0:
            for i,j in enumerate(jobs):
                j['top20']=[ids[i].tolist(),scores[i].tolist()]
                j['u0']=noise[i,0]
        for i,t in enumerate(toks.tolist()):
            if i not in stops:
                seq[i].append(t)
                if t in cpu.eos:stops.add(i)
        if len(stops)==b:break
        x=torch.as_tensor(toks,device='cuda').view(b,1)
    t2=stamp()
    assert all(cache.get_seq_length(i)==w+n for i in range(model.config.num_hidden_layers))
    return seq,dict(b=b,width=w,steps=n+1,cap=cap,prefill=t1-t0,decode=t2-t1,generated=sum(map(len,seq)),
                    input_tokens=sum(len(j['input']) for j in jobs),peak_mb=torch.cuda.max_memory_allocated()//10**6)
@torch.inference_mode()
def run(m):
    base=out/m
    raw=base/'raw'
    raw.mkdir(exist_ok=True,parents=True)
    cpu=CPU(m)
    prompts={r['problem_id']:cpu.ids(cpu.prompt(r['statement'])) for r in plan['cohort']}
    assert len(prompts)==50
    src=DEFAULT if m=='goedel' else DS
    print('loading',m,src,torch.cuda.mem_get_info(),flush=True)
    model=AutoModelForCausalLM.from_pretrained(src,local_files_only=True,dtype=torch.bfloat16,attn_implementation='sdpa').eval().to('cuda')
    print('loaded',m,torch.cuda.mem_get_info(),flush=True)
    save(base/'env.json',dict(name=m,torch=torch.__version__,transformers=transformers.__version__,numpy=np.__version__,
        gpu=torch.cuda.get_device_name(),code=sha(Path(__file__).read_bytes()),protocol=sha((out/'protocol.json').read_bytes()),src=str(src),
        prompts=prompts,eos=cpu.eos,tokenizer=sha((src/'tokenizer.json').read_bytes())))
    def path(pid,key):return raw/(pid+'-'+key+'.json')
    for start,end in [(0,128),(128,256),(256,512),(512,768),(768,1536)]:
        jobs=[]
        for pid,prompt in prompts.items():
            for arm in ('ABST' if start in (128,256,768) else 'AB'):
                key=arm+str(start); file=path(pid,key)
                if file.exists():continue
                prefix=[]
                if start:
                    old=read(path(pid,('B' if arm=='B' else 'A')+str({128:0,256:128,512:256,768:512}[start])))
                    prefix=old['tokens']
                    if prefix[-1] in cpu.eos:
                        save(file,dict(pid=pid,key=key,tokens=prefix,absorbed=True))
                        continue
                    assert len(prefix)==start
                jobs.append(dict(pid=pid,key=key,seed=plan['seeds'][m][pid][key],input=prompt+prefix,absorbed=False))
        jobs.sort(key=lambda j:len(j['input']))
        cap=end-start
        maxpos=(11900 if m=='goedel' else 9100)
        print(m,start,len(jobs),'live requests',flush=True)
        while jobs:
            b=1
            while b<len(jobs) and b<32 and (b+1)*(len(jobs[b]['input'])+cap)<=maxpos:b+=1
            try:
                seq,timing=sample_batch(model,cpu,jobs[:b],cap)
            except torch.cuda.OutOfMemoryError:
                if b==1:raise
                maxpos=int(.78*maxpos)
                print('reduce batch',maxpos,flush=True)
                torch.cuda.empty_cache()
                continue
            group=[(j['pid'],j['key']) for j in jobs[:b]]
            label=str(start)+'-'+sha(str(group).encode())[:14]
            save(base/('batch-'+label+'.json'),dict(group=group,**timing))
            for i,(j,toks) in enumerate(zip(jobs[:b],seq)):
                inputs=j.pop('input')
                assert len(toks)==cap or toks[-1] in cpu.eos
                prefix=inputs[len(prompts[j['pid']]):]
                save(path(j['pid'],j['key']),dict(**j,batch=label,index=i,input_sha=sha(str(inputs).encode()),tokens=prefix+toks))
            jobs=jobs[b:]
            print(m,label,len(jobs),timing,flush=True)
        # Paired cache and random stream controls for the first two nonterminal prefix trials.
        if start in (128,256,768) and not (base/f'controls-{start}.json').exists():
            controls=[]
            for pid,prompt in prompts.items():
                rec=read(path(pid,'A'+str(start)))
                if rec['absorbed']:continue
                inputs=prompt+rec['tokens'][:start]
                probes=[dict(input=inputs,seed=s) for s in [rec['seed'],plan['seeds'][m][pid]['S'+str(start)],rec['seed']]]
                ys,t=sample_batch(model,cpu,probes,12)
                ref=[dict(input=inputs,seed=rec['seed'])]
                y0,t0=sample_batch(model,cpu,ref,12,standard=True)
                controls.append(dict(pid=pid,draws=ys,stock=y0,first=[j['top20'] for j in probes],ref=ref[0]['top20'],
                    batch=t,single=t0,production=rec['tokens'][start:start+12]))
                if len(controls)==2:break
            save(base/f'controls-{start}.json',controls)
    print(m,'complete',flush=True)
if __name__=='__main__':
    for name in plan['models']:
        run(name)
        torch.cuda.empty_cache()
