"""Recheck complete validation batches, then optionally audit failed proofs."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
from statistics import mean

from collect_attempts import pin, save, signature
from dataset import digest, problems
from labeling import Sampler, boundary
from parsing import evaluate
from verifier import Pool


def load(run):
    m = json.loads((run/"manifest.json").read_text())
    targets = problems()[:m["count"]]
    if (m["split"] != "valid" or targets != m["problems"] or
            m["code"] != signature("dataset.py", "generate.py", "collect_attempts.py")):
        raise ValueError("Source, sampling code or validation IDs changed")
    records = []
    for start in range(0, m["count"], m["group"]):
        path = run / f"batch-{start:03}.json"
        batch = json.loads(path.read_text())
        expected = [(r,i) for r in targets[start:start+m["group"]] for i in range(m["attempts"])]
        if batch["seed"] != m["seed"]+start:
            raise ValueError("Wrong batch seed")
        for (r,i), d in zip(expected,batch["draws"],strict=True):
            if (r["problem_id"],i) != (d["problem_id"],d["attempt"]):
                raise ValueError("Unexpected, missing or repeated attempt")
            records.append(dict(r, **{k:v for k,v in d.items() if k!="problem_id"}))
    return m, records


def summary(records, labels):
    accepted = [x for x in labels if x["status"] == "accepted"]
    freq = Counter(x["fragile"] for x in accepted)
    audited = [x for x in labels if x["audited"] and x["binary"] and x["exhaustive"]]
    labels_by_id = {(x["problem_id"],x["attempt"]) for x in labels}
    eligible = {(x["problem_id"],x["attempt"]) for x in records if x["status"]=="failed"}
    return dict(eligible=len(eligible), pending=len(eligible-labels_by_id),
                generated_tokens=sum(x["generated_tokens"] for x in records),
                prefill_tokens=sum(x["prompt_tokens"] for x in records),
                token_limit_hits=sum(not x["stopped"] for x in records),
                step_counts=Counter(len(x["steps"]) for x in records if "steps" in x),
                problems=len({x["problem_id"] for x in records}), attempts=len(records),
                results=Counter(x["status"] for x in records),
                label_status=Counter(x["status"] for x in labels),
                comparable=len(audited), agreements=sum(x["binary"]==x["exhaustive"] for x in audited),
                labeled_problems=len({x["problem_id"] for x in accepted}),
                fragile_step_counts=freq,
                modal_share=max(freq.values())/len(accepted) if accepted else None,
                mean_position=mean(x["fragile"]/x["n"] for x in accepted) if accepted else None)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("--label", action="store_true")
    p.add_argument("--max-labels", type=int, help="cap attempted labels, never successful labels")
    p.add_argument("--microbatch", type=int, default=2)
    p.add_argument("--binary-only", action="store_true")
    args = p.parse_args()
    if args.microbatch < 1 or (args.max_labels is not None and args.max_labels<1):
        p.error("Counts must be positive")
    m, raw = load(args.run)
    dest = args.run/"checked"
    pin(dest/"inputs.json", dict(raw=digest(json.dumps(raw,sort_keys=True)),
                                code=signature("parsing.py","verifier.py")))
    labels = []
    with Pool() as pool:
        checked = dest/"attempts.json"
        if not checked.exists():
            save(checked, [dict(d, **evaluate(pool,d["statement"],d)) for d in raw])
        records = json.loads(checked.read_text())
        print(json.dumps(summary(records, [])), flush=True)
        if not args.label:
            return
        out = dest / ("binary" if args.binary_only else "audit")
        pin(out/"protocol.json", dict(inputs=digest(checked.read_text()), k=8,
            microbatch=args.microbatch, temperature=.7, code=signature("labeling.py","phase2.py")))
        prover = None
        for r in records:
            if r["status"] != "failed":
                continue
            if args.max_labels and len(labels) >= args.max_labels:
                break
            folder = out/f'{r["problem_id"]}-{r["attempt"]}'
            file = folder/"label.json"
            if not file.exists():
                if prover is None:
                    from generate import DEFAULT, Prover, torch, transformers
                    if (m["model"] != str(Path(os.environ.get("PROVER_DIR",DEFAULT)).resolve())
                            or m["torch"] != torch.__version__ or m["transformers"] != transformers.__version__):
                        raise ValueError("Model or runtime changed")
                    prover = Prover(m["device"])
                sampler = Sampler(prover, pool, folder, r, args.microbatch)
                result = boundary(len(r["steps"]), sampler, audit=not args.binary_only)
                save(file, dict(problem_id=r["problem_id"], attempt=r["attempt"], **result))
            labels.append(json.loads(file.read_text()))
        report = summary(records, labels)
        save(out/"summary.json", report)
        print(json.dumps(report))


if __name__ == "__main__":
    main()
