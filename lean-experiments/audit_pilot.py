"""Replay each validation draw with Lean, then batch exhaustive and fresh probes."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import time

from collect_attempts import pin, save, signature
from dataset import digest
from folds import groups
from labeling import boundary, cap, split_at
from parsing import evaluate
from phase2 import summary
from pilot_cpu import cohort, Decoder, initial, RUN, EOS
from verifier import Pool


def load(path):
    return json.loads(path.read_text())


def checked_path(path):
    return RUN/"checks"/path.relative_to(RUN)


def check(job, pool, decoder):
    key, statement, prefix, limit, path = job
    draw = load(path)
    prompt = decoder.ids(decoder.prompt(statement,prefix))
    tokens = draw["token_ids"]
    if (draw["key"] != key or draw["seed"] != int(digest("phase2b/"+key)[:8],16)
            or draw["limit"] != limit or draw["prompt_sha"] != digest(str(prompt))
            or draw["prompt_tokens"] != len(prompt) or draw["generated_tokens"] != len(tokens)
            or draw["stopped"] != (tokens[-1] in EOS) or any(t in EOS for t in tokens[:-1])
            or len(tokens)>limit or (len(tokens)<limit and not draw["stopped"])
            or draw["raw"] != decoder.tokenizer.decode(tokens,skip_special_tokens=False)):
        raise ValueError(f"Invalid draw {key}")
    target = checked_path(path)
    fingerprint = digest(path.read_text())
    if not target.exists():
        verdict = evaluate(pool,statement,draw,prefix)
        if verdict.get("body") is not None and not verdict["body"].startswith(prefix):
            raise ValueError(key)
        save(target,dict(verdict,source=fingerprint))
    verdict = load(target)
    if verdict["source"] != fingerprint:
        raise ValueError(f"Stale verdict {key}")
    return {**draw, **verdict}


def check_all(jobs, decoder):
    with Pool(2) as pool, ThreadPoolExecutor(2) as executor:
        return list(executor.map(lambda j: check(j,pool,decoder),jobs))


def probes(record, i, phase, decoder):
    prefix, suffix = split_at(record["steps"], i)
    if prefix + suffix != record["body"]:
        raise ValueError("Span mismatch")
    limit = cap(len(decoder.ids(suffix)))
    for k in range(8):
        key = f'{phase}/{record["key"]}/{i}/{k}'
        yield key,record["statement"],prefix,limit,RUN/(key+".json")


def outcome(counts):
    if sum(counts.values()) != 8:
        raise ValueError("Need eight outcomes")
    if counts["resource_failure"] or not (counts["solved"] or counts["failed"]):
        return None
    return counts["solved"]


def read_boundary(r, decoder, plan=False):
    fresh = []
    def probe(i,phase):
        if plan and phase=="fresh":
            fresh.extend(probes(r,i,phase,decoder))
            return 0
        outcomes = Counter(load(checked_path(j[-1]))["status"] for j in probes(r,i,phase,decoder))
        return outcome(outcomes)
    label = boundary(len(r["steps"]),probe,audit=True)
    return fresh if plan else dict(label, problem_id=r["problem_id"],attempt=r["attempt"],key=r["key"])


def audit(stage, jobs, decoder):
    jobs.sort(key=lambda j:-j[3])
    pin(RUN/f"{stage}-plan.json", [dict(key=k,limit=limit,retained=digest(prefix))
                                    for k,_,prefix,limit,_ in jobs])
    print(stage,len(jobs),"continuations",flush=True)
    decoder.run(jobs,RUN/f"{stage}.log")
    counts = Counter(r["status"] for r in check_all(jobs,decoder))
    print(stage,counts,flush=True)
    return counts


def main():
    rows = cohort()
    decoder = Decoder()
    jobs = list(initial(rows))
    pin(RUN/"audit-manifest.json",signature("audit_pilot.py","labeling.py","parsing.py",
        "verifier.py","phase2.py","folds.py"))
    if "--available" in sys.argv:
        jobs = [j for j in jobs if j[-1].exists()]
    index = {r["problem_id"]:r for r in rows}
    folds = groups()
    records = []
    for draw in check_all(jobs,decoder):
        pid, attempt = draw["key"].split("/")
        records.append(dict(index[pid],attempt=int(attempt),fold=folds[pid],**draw))
    print(summary(records,[]),flush=True)
    if "--available" in sys.argv:
        return
    pin(RUN/"attempts.json",records)
    failed = [r for r in records if r["status"]=="failed"]
    primary = [j for r in failed for i in range(len(r["steps"])) for j in probes(r,i,"primary",decoder)]
    counts = audit("primary",primary,decoder)
    fresh = [j for r in failed for j in read_boundary(r,decoder,plan=True)]
    counts.update(audit("fresh",fresh,decoder))
    labels = [read_boundary(r,decoder) for r in failed]
    save(RUN/"labels.json",labels)
    report = summary(records,labels)
    report.update(probe_results=counts,primary=len(primary),fresh=len(fresh),
                  solved_problems=len({r["problem_id"] for r in records if r["status"]=="solved"}))
    save(RUN/"summary.json",report)
    print(json.dumps(report),flush=True)


if __name__=="__main__":
    main()
