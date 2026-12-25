"""Independent CPU replication, fixed cohort and randomized continuation trials."""
import argparse
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import time

from tokenizers import Tokenizer
from collect_attempts import pin, save, signature
from dataset import digest, problems, ROOT
from generate import DEFAULT
from hierarchy import read
from pilot_cpu import Decoder, WEIGHTS
from workbook import fields, template
from phase3c_policy import fit

BASE = ROOT/"runs/phase4"
RUNTIME = ROOT/"runtime"
TRAIN = ROOT/"runs/phase3c/decisions.json"
SOURCE = ROOT/"runs/phase3a/workbook/statements.json"
DS = RUNTIME/"deepseek-prover"
N = 120
MAX = 1536
T = 768
CUTS = (256,512,768,1024,1280,1536)
MODELS = ("goedel","deepseek")
SEEDS = ("a","b","keep1","keep2","new1","new2")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def seed(model,pid,arm):
    return int(digest(f"phase4-v1/{model}/{pid}/{arm}")[:8],16)


def cohort():
    if sha(SOURCE)!=read(ROOT/"runs/phase3a/artifacts.json")["hashes"]["workbook/statements.json"]:
        raise ValueError("Pool changed")
    valid = problems()
    seen = {template(fields(r["statement"])[1]) for r in valid[:30]}
    rows = []
    for r in sorted(valid[30:],key=lambda r:digest("phase4-v1/"+r["problem_id"])):
        key = template(fields(r["statement"])[1])
        if key not in seen:
            rows.append(r)
            seen.add(key)
        if len(rows)==N:
            break
    book = [r for r in read(SOURCE) if r["fold"]==2]
    rows.extend(sorted(book,key=lambda r:digest("phase4-v1/"+r["problem_id"]))[:N])
    prev = [r for folder in ("phase3b","phase3c") for r in read(ROOT/"runs"/folder/"protocol.json")["rows"]]
    if len({template(fields(r["statement"])[1]) for r in rows+prev})!=len(prev)+2*N:
        raise ValueError("Template overlap")
    if len({r["problem_id"] for r in rows+prev+valid[:30]})!=len(prev)+2*N+30:
        raise ValueError("Identifier overlap")
    seeds = {seed(m,r["problem_id"],a) for m in MODELS for r in rows for a in SEEDS}
    if len(seeds)!=2*N*len(SEEDS)*len(MODELS) or 4294967295 in seeds:
        raise ValueError("Duplicate seed")
    return sorted(rows,key=lambda r:digest("phase4-order/"+r["problem_id"]))


def freeze():
    rows = cohort()
    # Train entirely on the earlier cohort. Omit log probability features that
    # are unavailable from the CPU sampler.
    train = [dict(a,features=a["features"][:12]) for a in read(TRAIN)["768"] if a["live"]]
    pin(BASE/"protocol.json",dict(rows=rows,models=list(MODELS),cuts=list(CUTS),
        n_per_dataset=N,train=sha(TRAIN),controller=fit(train),pool=sha(SOURCE),
        sampler=dict(temperature=.7,top_k=20,top_p=.95,precision="Q8_0"),
        code=signature("phase4.py","decode.cpp","build_phase4.sh","generate.py","parsing.py",
                       "verifier.py","phase3c_policy.py","dataset.py","pilot_cpu.py","workbook.py"),
        tokenizers={m:sha((DEFAULT if m=="goedel" else DS)/"tokenizer.json") for m in MODELS},
        binaries={s:sha(RUNTIME/s) for s in ("decode","decode_ds","repl","lean-toolchain")},
        design=[
          "Two independent streams to 1536, both replay orders, no budget recycling, all theorems. No final test generation.",
          "Primary at 768+768. Compare frozen transported controller vs restart, always resume live vs restart, and maximum sampled solve gain of choosing the successful live action over restart. Include all problems.",
          "When solved at checkpoint stop. On failed EOS retry. On live unsolved choose. Additional controls are long alone, retry only on early EOS without checking live, and early compiler errors.",
          "Operational small effect margin is 3 percentage points of absolute solve rate. Require upper confidence limit below margin for small opportunity claim. Report per model and dataset. Cluster all outcomes by theorem.",
          "Mechanisms: count live, exclusive success, retry rescues, test budget dependence for symmetric 256/512/768 and fixed 1536 total. Contrast with fresh arm allowed full total on identical live subset, explicitly extra compute.",
          "Repeat on every live unsolved arm a at 768: two new continuations and two new restarts. Check if single-pair winners repeat, compare against restart luck.",
          "Paired theorem bootstrap 10000 seed 41004. Intervals pointwise and secondary analyses exploratory. No policy tuning. Worker limit retries 45/180. No drops.",
          "Charge generated tokens including EOS. CPU batched timing is not serial policy cost."
        ]))
    return rows


class CPU(Decoder):
    def __init__(self,model):
        self.model = model
        self.tokenizer = Tokenizer.from_file(str((DEFAULT if model=="goedel" else DS)/"tokenizer.json"))
        self.eos = (151643,151645) if model=="goedel" else (100001,)
        self.exe = RUNTIME/("decode" if model=="goedel" else "decode_ds")
        self.weights = RUNTIME/(model+"-q8.gguf")

    def prompt(self,statement,prefix=""):
        text = super().prompt(statement,prefix)
        if self.model=="deepseek":
            text = text.replace("<|im_start|>user\n","<｜begin▁of▁sentence｜><｜User｜>").replace(
                "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n","<｜Assistant｜>")
        return text

    def request(self,r,arm,prior=None):
        pid = r["problem_id"]
        prompt = self.ids(self.prompt(r["statement"]))
        if arm.startswith("keep"):
            if prior is None or len(prior)!=T or set(prior)&set(self.eos):
                raise ValueError("Incomplete prefix")
            prompt = prompt+prior
        limit = MAX if arm in ("a","b") else T
        if len(prompt)+limit>3328:
            raise ValueError("Context")
        meta = dict(model=self.model,pid=pid,arm=arm,seed=seed(self.model,pid,arm),cap=limit,
                    prompt_sha=digest(str(prompt)),prompt_tokens=len(prompt))
        return meta,prompt,BASE/self.model/"raw"/pid/(arm+".json")

    def validate(self,job):
        meta,prompt,path = job
        d = read(path)
        ids = d["tokens"]
        if (not ids or len(ids)>meta["cap"] or (len(ids)<meta["cap"] and ids[-1] not in self.eos)
            or any(t in self.eos for t in ids[:-1]) or any(d[k]!=v for k,v in meta.items())
            or d["raw"]!=self.tokenizer.decode(ids,skip_special_tokens=False)):
            raise ValueError(path)
        return ids

    def generate(self,jobs,tag):
        folder = BASE/self.model
        fingerprint = sha(self.weights)
        if self.model=="goedel" and fingerprint!=WEIGHTS:
            raise ValueError("Wrong checkpoint")
        threads = int(os.getenv("P4_THREADS",12))
        slots = int(os.getenv("P4_SLOTS",32 if self.model=="goedel" else 12))
        pin(folder/(tag+".json"),dict(sha=fingerprint,threads=threads,slots=slots,
                                      manifest=[j[0] for j in jobs]))
        pending = []
        for j in jobs:
            if j[2].exists():
                self.validate(j)
            else:
                pending.append(j)
        if not pending:
            return
        started = time.monotonic()
        with (folder/"decoder.log").open("a") as log:
            proc = subprocess.Popen([str(self.exe),str(self.weights),str(slots),str(threads)],
                text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,start_new_session=True)
        seen = set()
        try:
            print(len(pending),file=proc.stdin)
            for meta,prompt,_ in pending:
                print(meta["seed"],meta["cap"],len(prompt),*prompt,file=proc.stdin)
            proc.stdin.close()
            total = 0
            for line in proc.stdout:
                i,*ids = map(int,line.split())
                if not 0<=i<len(pending) or i in seen:
                    raise ValueError("Duplicate output")
                seen.add(i)
                meta,_,path = pending[i]
                save(path,dict(meta,tokens=ids,raw=self.tokenizer.decode(ids,skip_special_tokens=False)))
                self.validate(pending[i])
                total+=len(ids)
                elapsed = time.monotonic()-started
                print(f"{len(seen)}/{len(pending)} {meta['pid']} {meta['arm']} {len(ids)} {elapsed:.1f}s {total/elapsed:.1f} tok/s",flush=True)
            if proc.wait() or len(seen)!=len(pending):
                raise RuntimeError("Incomplete generation")
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGKILL)
                proc.wait()


def extra_jobs(cpu,rows):
    jobs = []
    for r in rows:
        ids = cpu.validate(cpu.request(r,"a"))
        if len(ids)>=T and ids[T-1] not in cpu.eos:
            path = BASE/cpu.model/"verified"/r["problem_id"]/f"a_{T}.json"
            if read(path)["status"]!="solved":
                jobs.extend(cpu.request(r,arm,ids[:T]) for arm in SEEDS[2:])
    return jobs


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("model",choices=MODELS)
    p.add_argument("--extra",action="store_true")
    p.add_argument("--freeze",action="store_true")
    args = p.parse_args()
    rows = freeze()
    cpu = CPU(args.model)
    jobs = extra_jobs(cpu,rows) if args.extra else [cpu.request(r,a) for r in rows for a in ("a","b")]
    if not args.freeze:
        cpu.generate(jobs,"extra" if args.extra else "initial")
