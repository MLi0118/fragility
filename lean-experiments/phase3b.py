"""Verify, freeze action prompts, then collect the prespecified counterfactuals."""
from collections import Counter
import argparse
import time

from collect_attempts import save, pin, signature
from dataset import digest
from hierarchy import read, trace
from parsing import evaluate
from phase3_check import materialize
from phase3_data import overlap
from phase3a import ActionDecoder, candidates
from phase3b_protocol import BASE, LIMIT, K, job, freeze, run
from verifier import Pool


def file_for(j, subdir):
    return BASE/subdir/j[-1].relative_to(BASE/"raw")


def check(pool, decoder, j, ceiling=None, force=False):
    """With ceiling, verify exactly the shorter stream affordable at that budget."""
    key, statement, prefix, _, path = j
    draw, start = materialize(decoder, j)
    target = file_for(j, "verified" if ceiling is None else "capped")
    source = digest(path.read_text())
    if target.exists() and not force:
        old = read(target)
        if old["source"] != source or old["ceiling"] != ceiling:
            raise ValueError("Stale verdict "+key)
        return old
    began = time.monotonic()
    if ceiling is not None:
        if not 0 <= ceiling < draw["generated_tokens"]:
            raise ValueError("Invalid alternate cap")
        tokens = draw["token_ids"][:ceiling]
        ids = (prefix if isinstance(prefix,list) else []) + tokens
        draw = dict(draw, stopped=False, token_ids=tokens, generated_tokens=ceiling,
                    raw=decoder.tokenizer.decode(ids, skip_special_tokens=False))
    timeout = 0
    if ceiling == 0:
        verdict = dict(status="no_budget", body=None)
    else:
        for timeout in (45,180):
            try:
                class Timed:
                    def check(self, statement, body):
                        return pool.check(statement,body,timeout)
                verdict = evaluate(Timed(),statement,draw,start)
                break
            except RuntimeError as exc:
                if "timed out" not in str(exc):
                    raise
                if timeout == 180:
                    verdict = dict(status="worker_limit", detail=str(exc), body=None)
    if verdict.get("body") and not verdict["body"].startswith(start):
        raise ValueError("Changed prefix "+key)
    result = dict(verdict,source=source,ceiling=ceiling,timeout=timeout,
                  seconds=time.monotonic()-began)
    if not force:
        save(target,result)
    return result


def options(r, tree=None):
    if r["status"]=="solved":
        return {}
    choices = {"restart":""}
    if not r["stopped"]:
        choices["continue"] = r["token_ids"]
    elif r["status"]=="failed":
        first = r["macro_error_step"]
        if first and first > 1:
            choices["top"] = "".join(s["text"] for s in r["steps"][:first-1])
        if tree and tree["errors"] and tree["errors"][0] > 0:
            for m, line, depth, prefix in candidates(r,tree):
                if m=="nested" and line <= tree["errors"][0]:
                    choices[m] = prefix
    return choices


def preferred(choices):
    return next((m for m in ("continue","nested","top","restart") if m in choices),None)


def make_plan(decoder, rows):
    plan = []
    with Pool() as pool:
        for row in rows:
            j = job(row,"initial",0)
            verdict = check(pool,decoder,j)
            r = dict(row,**read(j[-1]),**verdict)
            tree = None
            if r["status"]=="failed" and r["stopped"]:
                path = BASE/"trees"/(r["problem_id"]+".json")
                if not path.exists():
                    worker = pool.workers[0]
                    if worker.process is None:
                        worker.run("theorem init_probe : True := by trivial",60,"init_probe")
                    started = time.monotonic()
                    save(path,dict(trace(r,worker),seconds=time.monotonic()-started))
                    worker.close()  # do not accumulate allTactics environments
                tree = read(path)
            choices = options(r,tree)
            seen = set()
            for method,prefix in choices.items():
                if prefix and isinstance(prefix,str) and not r["body"].startswith(prefix):
                    raise ValueError("Edited prefix")
                ids = decoder.ids(decoder.prompt(row["statement"],prefix))
                if len(ids)+LIMIT > 3328 or digest(str(ids)) in seen:
                    raise ValueError("Invalid action prompt")
                seen.add(digest(str(ids)))
            plan.append(dict(problem_id=row["problem_id"],initial=r["status"],source=r["source"],
                             choices=choices,preferred=preferred(choices)))
            print(len(plan),r["problem_id"],r["status"],list(choices),flush=True)
    pin(BASE/"actions.json",plan)
    return plan


def requests(rows, plan):
    jobs = []
    for r, action in zip(rows,plan,strict=True):
        if action["problem_id"] != r["problem_id"] or preferred(action["choices"]) != action["preferred"]:
            raise ValueError("Plan mismatch")
        if not action["choices"]:
            continue
        jobs.append(job(r,"delay",0))
        for m, prefix in action["choices"].items():
            jobs.extend(job(r,m,i,prefix) for i in range(K))
    return jobs


def compact(pool,decoder,j,base):
    raw = read(j[-1])
    v = check(pool,decoder,j)
    prompt = decoder.ids(decoder.prompt(j[1],j[2]))
    is_initial = base is None
    shared = 0 if is_initial else overlap(base,prompt)
    allowance = LIMIT
    if not is_initial:
        allowance = len(decoder.ids(decoder.prompt(j[1],""))) + LIMIT - len(prompt)
    clipped = max(0,min(allowance,raw["generated_tokens"]))
    capped = v if clipped == raw["generated_tokens"] else check(pool,decoder,j,clipped)
    return dict(key=j[0],seed=raw["seed"],status=v["status"],prompt=len(prompt),
                generated=raw["generated_tokens"],shared=shared,stopped=raw["stopped"],
                capped_tokens=clipped,capped_status=capped["status"],seconds=v["seconds"])


def assemble(rows, plan, decoder):
    results = []
    with Pool() as pool:
        for row,a in zip(rows,plan,strict=True):
            j = job(row,"initial",0)
            initial = compact(pool,decoder,j,None)
            if a["source"] != digest(j[-1].read_text()) or initial["status"] != a["initial"]:
                raise ValueError("Changed first attempt")
            ids = decoder.ids(decoder.prompt(row["statement"]))+read(j[-1])["token_ids"]
            def trial(method,i,prefix=""):
                return compact(pool,decoder,job(row,method,i,prefix),ids)
            actions = {m:[trial(m,i,p) for i in range(K)] for m,p in a["choices"].items()}
            delay = trial("delay",0) if actions else None
            results.append(dict(problem_id=row["problem_id"],initial=initial,delay=delay,
                                preferred=a["preferred"],actions=actions))
            print("Checked",len(results),flush=True)
    pin(BASE/"trials.json",results)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--watch",action="store_true")
    parser.add_argument("--plan",action="store_true")
    args = parser.parse_args()
    rows = freeze()
    pin(BASE/"collection.json",signature("phase3b.py","phase3_data.py"))
    decoder = ActionDecoder()
    if args.watch:
        while any(not job(r,"initial",0)[-1].exists() for r in rows):
            time.sleep(30)
    plan = make_plan(decoder,rows)
    jobs = requests(rows,plan)
    print(Counter(p["initial"] for p in plan),Counter(p["preferred"] for p in plan),flush=True)
    if not args.plan:
        run(decoder,jobs)
        assemble(rows,plan,decoder)


if __name__ == "__main__":
    main()
