"""Run only the pinned Phase 2B development cohort, with the Q8_0 checkpoint."""
import json
import os
from pathlib import Path
import signal
import subprocess
import time

from tokenizers import Tokenizer
from collect_attempts import pin, save, signature
from dataset import ROOT, digest, problems
from generate import DEFAULT, Prover

RUN = ROOT / "runs/phase2b"
SLOTS = 24
THREADS = 10
WEIGHTS = "3114b306a54c1162098727eb4544ed675c9b8ec619f471008fa8128bf5eabc07"
EOS = (151643,151645)


def cohort():
    rows = problems()
    valid = [json.loads(x) for x in (ROOT/"runs/preflight.jsonl").read_text().splitlines()]
    if [c["problem_id"] for c in valid if c["ok"]] != [r["problem_id"] for r in rows]:
        raise RuntimeError("Missing validation preflight")
    rows = rows[:30]
    pin(RUN/"manifest.json", dict(problems=rows, attempts=2, limit=1536, slots=SLOTS,
        threads=THREADS, model=str(DEFAULT), weights=WEIGHTS, precision="Q8_0",
        llama_commit="5dc06f60e3f02e04ff3a571343f91a11529229d3",
        temperature=.7, top_k=20, top_p=.95, k=8, split="valid",
        code=signature("pilot_cpu.py","generate.py","dataset.py","decode.cpp")))
    return rows


class Decoder:
    ids = Prover.ids
    prompt = Prover.prompt

    def __init__(self):
        self.tokenizer = Tokenizer.from_file(str(DEFAULT/"tokenizer.json"))
        self.ids("  have h : 0 < a := by\n    exact ha\n  · simp [h]\n")
        self.process = None

    def run(self, jobs, log):
        requests = []
        for key, statement, prefix, limit, path in jobs:
            ids = self.ids(self.prompt(statement,prefix))
            seed = int(digest("phase2b/"+key)[:8],16)
            if len(ids)+limit>3328 or seed==4294967295:
                raise ValueError(key)
            meta = dict(key=key,seed=seed,limit=limit,prompt_tokens=len(ids),prompt_sha=digest(str(ids)))
            if path.exists():
                saved = json.loads(path.read_text())
                if any(saved[k]!=v for k,v in meta.items()):
                    raise ValueError(f"Stale record {key}")
            else:
                requests.append((meta,ids,path))
        if not requests:
            return
        if len({m['seed'] for m,_,_ in requests})!=len(requests):
            raise ValueError("Duplicate RNG stream")
        started = time.monotonic()
        with open(log,"a") as err:
            self.process = subprocess.Popen([str(ROOT/"runtime/decode"),str(ROOT/"runtime/goedel-q8.gguf"),
                str(SLOTS),str(THREADS)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,
                text=True,start_new_session=True)
        p = self.process
        try:
            p.stdin.write(str(len(requests))+"\n")
            for m,ids,_ in requests:
                print(m["seed"],m["limit"],len(ids),*ids,file=p.stdin)
            p.stdin.close()
            seen = set()
            total = 0
            for line in p.stdout:
                index,*tokens = map(int,line.split())
                if index in seen or not 0<=index<len(requests):
                    raise ValueError(line)
                seen.add(index)
                m,ids,path = requests[index]
                stopped = tokens[-1] in EOS
                if (not stopped and len(tokens)!=m["limit"]) or len(tokens)>m["limit"] or any(t in EOS for t in tokens[:-1]):
                    raise ValueError(m)
                raw = self.tokenizer.decode(tokens,skip_special_tokens=False)
                total += len(tokens)
                elapsed = time.monotonic()-started
                save(path,dict(m,token_ids=tokens,raw=raw,generated_tokens=len(tokens),
                               stopped=stopped,completion_seconds=elapsed))
                print(f"{len(seen)}/{len(requests)} {m['key']} {len(tokens)} eos={stopped} "
                      f"{elapsed:.1f}s {total/elapsed:.1f} tok/s",flush=True)
            if p.wait()!=0 or len(seen)!=len(requests):
                raise RuntimeError(f"Decoder incomplete, see {log}")
        finally:
            if p.poll() is None:
                os.killpg(p.pid,signal.SIGKILL)
                p.wait()
            p.stdout.close()


def initial(rows):
    for r in rows:
        for i in range(2):
            key = f"{r['problem_id']}/{i}"
            yield key,r["statement"],"",1536,RUN/"initial"/(key+".json")


if __name__=="__main__":
    rows = cohort()
    Decoder().run(list(initial(rows)),RUN/"decoder.log")
