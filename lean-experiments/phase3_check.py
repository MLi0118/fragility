"""Verify the exact continuation against its original statement, never a rewritten theorem."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import time

from collect_attempts import pin, save, signature
from dataset import digest
from hierarchy import RUN, read
from parsing import evaluate
from phase3a import ActionDecoder, jobs, plan
from pilot_cpu import EOS
from verifier import Pool


def checked_file(path):
    return RUN/"verified"/path.relative_to(RUN/"raw")


def materialize(decoder,job):
    key,statement,prefix,limit,path=job
    draw=read(path)
    prompt=decoder.ids(decoder.prompt(statement,prefix))
    tokens=draw["token_ids"]
    if (draw["key"]!=key or draw["limit"]!=limit or draw["prompt_sha"]!=digest(str(prompt))
            or draw["prompt_tokens"]!=len(prompt) or draw["generated_tokens"]!=len(tokens)
            or draw["seed"]!=int(digest("phase2b/"+key)[:8],16)
            or draw["stopped"]!=(tokens[-1] in EOS) or any(t in EOS for t in tokens[:-1])
            or len(tokens)>limit or (len(tokens)<limit and not draw["stopped"])
            or draw["raw"]!=decoder.tokenizer.decode(tokens,skip_special_tokens=False)):
        raise ValueError(f"Invalid draw {key}")
    if isinstance(prefix,list):
        # Preserve incomplete UTF-8 right across the old token cap.
        raw=decoder.tokenizer.decode(prefix+tokens,skip_special_tokens=False)
        return dict(draw,raw=raw),""
    return draw,prefix


def verify(pool,decoder,job):
    key,statement,_,_,path=job
    target=checked_file(path)
    draw,prefix=materialize(decoder,job)
    fingerprint=digest(path.read_text())
    if target.exists():
        verdict=read(target)
        if verdict["source"]!=fingerprint:
            raise ValueError(f"Edited output {key}")
        return verdict["status"]
    for timeout in (45,180):
        # A deterministic Lean resource diagnostic is a recorded outcome.
        # A lost REPL worker never becomes a negative training label.
        try:
            class Timed:
                def check(self,statement,body):
                    return pool.check(statement,body,timeout)
            verdict=evaluate(Timed(),statement,draw,prefix)
            break
        except RuntimeError as exc:
            if "timed out" not in str(exc):
                raise
            if timeout==180:
                print("Worker limit after two tries",key,flush=True)
                verdict=dict(status="worker_limit",detail=str(exc),body=None)
    if verdict.get("body") and not verdict["body"].startswith(prefix):
        raise ValueError("Altered prefix")
    save(target,dict(verdict,source=fingerprint,timeout=timeout))
    return verdict["status"]


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--watch",action="store_true")
    args=p.parse_args()
    decoder=ActionDecoder()
    rows,actions=plan(decoder)
    pin(RUN/"verification_v2.json",signature("phase3_check.py","verifier.py","parsing.py"))
    all_jobs=list(jobs(rows,actions))
    counts=Counter()
    pending=list(all_jobs)
    while pending:
        ready=[j for j in pending if j[-1].exists()]
        if args.watch and len(ready)<min(12,len(pending)):
            time.sleep(30)
            continue
        if not ready:
            raise RuntimeError(f"Still missing {len(pending)} draws")
        with Pool(2) as pool,ThreadPoolExecutor(2) as ex:
            counts.update(ex.map(lambda j:verify(pool,decoder,j),ready))
        done={j[0] for j in ready}
        pending=[j for j in pending if j[0] not in done]
        print(len(all_jobs)-len(pending),dict(counts),flush=True)


if __name__=="__main__":
    main()
