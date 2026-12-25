"""Single-request GPU generation. Never execute generated Lean in this process."""
import argparse
import hashlib
import math
import random
import time

import torch
import transformers
from transformers import AutoModelForCausalLM, DynamicCache

from collect_attempts import pin, save, signature
from dataset import ROOT, digest
from generate import DEFAULT
from hierarchy import read
from pilot_cpu import Decoder, EOS

BASE = ROOT/"runs/phase3c"
SOURCE = ROOT/"runs/phase3a/workbook/statements.json"
SALT = "phase3c-v1/"
N, MAX = 400, 1536
CUTS = (512,768,1024)


def file_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def seed(pid,arm):
    return int(digest(SALT+pid+"/"+str(arm))[:16],16)


def cohort():
    if digest(SOURCE.read_text())!=read(ROOT/"runs/phase3a/artifacts.json")["hashes"]["workbook/statements.json"]:
        raise ValueError("Statement pool changed")
    rows = sorted([r for r in read(SOURCE) if r["fold"]==1],
                  key=lambda r:digest(SALT+r["problem_id"]))[:N]
    prev = read(ROOT/"runs/phase3b/protocol.json")["rows"]
    for k in ("problem_id","template_sha","statement"):
        if len({r[k] for r in rows+prev})!=N+len(prev):
            raise ValueError("Cohort overlap")
    if any(r["split"]!="workbook" or set(r)!={"problem_id","split","template_sha","statement","fold"}
           for r in rows) or len({seed(r["problem_id"],i) for r in rows for i in range(2)})!=2*N:
        raise ValueError("Unexpected cohort or duplicate seed")
    return rows


def manifest(rows):
    files = sorted(DEFAULT.glob("model-*.safetensors"))
    hashes = {p.name:file_hash(p) for p in files}
    if len(files)!=4 or any(hashes[p.name]!=p.readlink().name for p in files):
        raise ValueError("Unexpected weights")
    pin(BASE/"protocol.json",dict(rows=rows,source=file_hash(SOURCE),salt=SALT,model=str(DEFAULT),
        weights=hashes,tokenizer=file_hash(DEFAULT/"tokenizer.json"),config=file_hash(DEFAULT/"config.json"),
        torch=str(torch.__version__),transformers=transformers.__version__,gpu=torch.cuda.get_device_name(),
        dtype="BF16",batch_size=1,temperature=.7,top_k=20,top_p=.95,
        code=signature("phase3c_gpu.py","phase3c_policy.py","generate.py","pilot_cpu.py",
                       "parsing.py","verifier.py","dataset.py","collect_attempts.py","hierarchy.py"),
        runtime={s:file_hash(ROOT/"runtime"/s) for s in ("repl","lean-toolchain")},
        cuts=list(CUTS),max_tokens=MAX,primary_cut=768,streams=2,design=[
          "Two independent full streams per theorem sharing only prompt KV and first logits. Rotate A/B roles for paired replays. Budget is 1536 new tokens. No reallocation of unused early EOS budget.",
          "Compare one full attempt, two attempts (t,1536-t), resume if unfinished else restart, and adaptive policy. Check at t except for uninterrupted. Stop at first verified success. Always restart on failed EOS for two-stage policies.",
          "Primary adaptive decision on unsolved live prefixes is five-fold theorem-disjoint ridge predicting continue minus restart success. Positive predicts continue. Train separately per cut. Extra diagnostics include early Lean error heuristic and hindsight.",
          "Primary solve-rate differences against both fixed strategies at 768. Also require benefit over always resuming live prefixes to claim adaptive value. Secondary cuts 512,1024. Paired theorem bootstrap 10000 seed 31004. No tuning using target fold.",
          "Time is sum of measured synchronized batch-one segments and actual Lean checks, shared prompt once. Also report generation-only seconds and tokens. Exclude setup, offline fitting, IO. Worker timeouts 45 then 180 seconds count as unsolved.",
          "Practical target 20% lower time per solve at matched or better solve rate. All 400 retained. Exploratory development study."
        ]))


def sample(logits,rng):
    # Evaluate the categorical distribution on the top 20, including the token
    # crossing the nucleus threshold. Transfer only these scores and indices.
    scores,ids = torch.topk(logits.float(),20)
    vals = scores.tolist()
    weights = [math.exp((x-vals[0])/.7) for x in vals]
    if not all(map(math.isfinite,weights)):
        raise ValueError("Nonfinite output")
    threshold = .95*sum(weights)
    mass = 0.
    for i,w in enumerate(weights):
        mass += w
        if mass>=threshold:
            break
    u = rng.random()*mass
    for j in range(i+1):
        u -= weights[j]
        if u<0 or j==i:
            return int(ids[j].item()),round(math.log(mass/weights[j]),7)


class Engine:
    def __init__(self):
        torch.set_num_threads(2)
        self.model = AutoModelForCausalLM.from_pretrained(DEFAULT,local_files_only=True,
            dtype=torch.bfloat16,attn_implementation="sdpa").eval().to("cuda")

    def forward(self,x,cache):
        out = self.model(input_ids=x,use_cache=True,past_key_values=cache,logits_to_keep=1)
        if out.past_key_values is not cache:
            raise ValueError("Cache was replaced")
        return out.logits[0,-1]

    @torch.inference_mode()
    def pair(self,prompt,seeds,cap=MAX):
        torch.cuda.synchronize()
        start = time.perf_counter()
        cache = DynamicCache(config=self.model.config)
        first = self.forward(torch.tensor([prompt],device="cuda"),cache)
        torch.cuda.synchronize()
        prefill = time.perf_counter()-start
        draws = []
        for s in seeds:
            start = time.perf_counter()
            cache.crop(len(prompt))
            if any(cache.get_seq_length(i)!=len(prompt) for i in range(self.model.config.num_hidden_layers)):
                raise ValueError("Cache boundary")
            rng = random.Random(s)
            tokens,loss,times = [],[],{}
            logits = first
            for step in range(1,cap+1):
                tok,nll = sample(logits,rng)
                tokens.append(tok)
                loss.append(nll)
                done = tok in EOS or step==cap
                if step in CUTS or done:
                    torch.cuda.synchronize()
                    times[str(step)] = time.perf_counter()-start
                if done:
                    break
                logits = self.forward(torch.tensor([[tok]],device="cuda"),cache)
            draws.append(dict(seed=s,tokens=tokens,nll=loss,times=times))
        return dict(prompt_sha=digest(str(prompt)),prompt_tokens=len(prompt),prefill=prefill,draws=draws)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--smoke",action="store_true")
    args = p.parse_args()
    decoder = Decoder()
    rows = cohort()
    if not args.smoke:
        manifest(rows)
    eng = Engine()
    prompt = decoder.ids(decoder.prompt("theorem smoke3c (a : ℕ) : a = a := by"))
    demo = eng.pair(prompt,[98765,98765],64)
    x,y = demo["draws"]
    if x["tokens"]!=y["tokens"] or x["nll"]!=y["nll"]:
        raise RuntimeError("Cache did not reset cleanly")
    print("cache reset matched",x["times"],y["times"],torch.cuda.mem_get_info(),flush=True)
    if args.smoke:
        print(decoder.tokenizer.decode(x["tokens"]))
        return
    for i,r in enumerate(rows,1):
        pid = r["problem_id"]
        path = BASE/"raw"/(pid+".json")
        if path.exists():
            continue
        prompt = decoder.ids(decoder.prompt(r["statement"]))
        pair = eng.pair(prompt,[seed(pid,j) for j in range(2)])
        for d in pair["draws"]:
            d["raw"] = decoder.tokenizer.decode(d["tokens"],skip_special_tokens=False)
        save(path,dict(problem_id=pid,**pair))
        print(i,pid,[(len(d["tokens"]),round(max(d["times"].values()),2)) for d in pair["draws"]],
              "peak MB",torch.cuda.max_memory_allocated()//1000000,flush=True)


if __name__=="__main__":
    main()
