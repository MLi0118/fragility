"""Pin and verify local checkpoints and runtime against existing expected digests."""
import hashlib,json
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[1]
def checksum(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
d={}
g=Path.home()/'.cache/huggingface/hub/models--Goedel-LM--Goedel-Prover-V2-8B/snapshots/dfd02e6271a58375dfbf3ece0175277cf6b6a89a'
s=root/'runtime/deepseek-prover'
exp=['f7eebe5f578ccfa90eea70b00c164adff6df2bdec511b9939c101234c3e3ae65','7dd518c7ca44e82a7bda20f1959bd131b89f721c70fb3bc2e9ac0b53ad2c4ce9']
for name,src in [('goedel',g),('deepseek',s)]:
    shards=sorted(src.glob('model-*.safetensors'))
    assert len(shards)==(4 if name=='goedel' else 2)
    for i,p in enumerate(shards):
        v=checksum(p)
        assert v==(p.readlink().name if name=='goedel' else exp[i])
        print(name,p.name,v,flush=True)
        d[name+'/'+p.name]=v
    for p in ['tokenizer.json','config.json','model.safetensors.index.json']:d[name+'/'+p]=checksum(src/p)
for s in ['runtime/repl','runtime/lean-toolchain','verifier.py','phase4.py','phase4_check.py','generate.py','pilot_cpu.py','parsing.py']:
    d[s]=checksum(root/s)
for s in ['freeze.py','protocol.json','sample_gpu.py','check_lean.py']:
    d[s]=checksum(out/s)
(out/'digests.json').write_text(json.dumps(d,indent=2))
