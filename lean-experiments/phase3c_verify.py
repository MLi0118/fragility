"""Validate exact token streams and verify every distinct required stopping point."""
import argparse
from collections import Counter
import math
import time

from collect_attempts import pin, save, signature
from dataset import digest,ROOT
from hierarchy import read
from parsing import evaluate
from phase3c_gpu import BASE,CUTS,MAX,DEFAULT,Decoder,EOS,cohort,file_hash,seed
from verifier import Pool


def protocol():
    frozen = read(BASE/"protocol.json")
    rows = cohort()
    if (rows!=frozen["rows"] or signature(*frozen["code"])!=frozen["code"]
        or file_hash(DEFAULT/"tokenizer.json")!=frozen["tokenizer"]
        or any(file_hash(ROOT/"runtime"/p)!=v for p,v in frozen["runtime"].items())):
        raise ValueError("Protocol mismatch")
    pin(BASE/"verification.json",signature("phase3c_verify.py"))
    return rows


def load_streams(decoder,r):
    pid = r["problem_id"]
    path = BASE/"raw"/(pid+".json")
    data = read(path)
    prompt = decoder.ids(decoder.prompt(r["statement"]))
    if (data["problem_id"]!=pid or data["prompt_sha"]!=digest(str(prompt))
        or data["prompt_tokens"]!=len(prompt) or len(data["draws"])!=2
        or not 0<data["prefill"]<math.inf):
        raise ValueError("Invalid prompt or stream count")
    for i,d in enumerate(data["draws"]):
        tokens = d["tokens"]
        times = d["times"]
        bounds = sorted({min(c,len(tokens)) for c in (*CUTS,MAX)})
        elapsed = [times[str(b)] for b in bounds]
        if (d["seed"]!=seed(pid,i) or not 1<=len(tokens)<=MAX or
            (len(tokens)<MAX and tokens[-1] not in EOS) or any(t in EOS for t in tokens[:-1]) or
            len(tokens)!=len(d["nll"]) or any(not 0<=x<math.inf for x in d["nll"]) or
            not all(0<=a<b<math.inf for a,b in zip([0]+elapsed,elapsed)) or
            decoder.tokenizer.decode(tokens,skip_special_tokens=False)!=d["raw"]):
            raise ValueError("Invalid draw "+pid)
    return data,file_hash(path)


def stops(pair):
    for i,d in enumerate(pair["draws"]):
        for end in sorted({min(c,len(d["tokens"])) for c in (*CUTS,MAX)}):
            yield i,end


def path_for(pid,i,end):
    return BASE/"verified"/pid/f"{i}_{end}.json"


def run_check(pool,decoder,r,d,end):
    tokens = d["tokens"][:end]
    raw = decoder.tokenizer.decode(tokens,skip_special_tokens=False)
    # Use only the observed stream including any interrupted UTF-8 at this cap.
    draw = dict(raw=raw,stopped=tokens[-1] in EOS)
    elapsed = 0.
    for timeout in (45,180):
        worker = pool.workers[0]
        if worker.process is None:
            worker.run("theorem warm3c : True := by trivial",60,"warm3c")
        began = time.perf_counter()
        try:
            class Timed:
                def check(self,statement,body):
                    return pool.check(statement,body,timeout)
            verdict = evaluate(Timed(),r["statement"],draw)
            break
        except RuntimeError as exc:
            if "timed out" not in str(exc):
                raise
            if timeout==180:
                verdict = dict(status="worker_limit",detail=str(exc),body=None)
        finally:
            elapsed += time.perf_counter()-began
    return dict(verdict,offset=r["statement"].count("\n")+1,seconds=elapsed,
                stopped=draw["stopped"],timeout=timeout,raw_sha=digest(raw))


def verified(pid,i,end,source):
    v = read(path_for(pid,i,end))
    if v["source"]!=source or (v["pid"],v["arm"],v["end"])!=(pid,i,end):
        raise ValueError("Changed verdict source")
    return v


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--watch",action="store_true")
    args = p.parse_args()
    rows = protocol()
    decoder = Decoder()
    counts = Counter()
    with Pool() as pool:
        for idx,r in enumerate(rows,1):
            pid = r["problem_id"]
            if args.watch:
                while not (BASE/"raw"/(pid+".json")).exists():
                    time.sleep(5)
            pair,source = load_streams(decoder,r)
            for i,end in stops(pair):
                path = path_for(pid,i,end)
                if not path.exists():
                    v = run_check(pool,decoder,r,pair["draws"][i],end)
                    save(path,dict(v,pid=pid,arm=i,end=end,source=source))
                counts[verified(pid,i,end,source)["status"]]+=1
            print(idx,pid,dict(counts),flush=True)
    pin(BASE/"checks.json",dict(counts))


if __name__=="__main__":
    main()
