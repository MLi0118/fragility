"""Freeze the development experiment before observing first attempts."""
import os
import hashlib
from collect_attempts import pin, signature
from dataset import ROOT, digest
from generate import DEFAULT
from hierarchy import read
from phase3a import ActionDecoder
import pilot_cpu

BASE = ROOT/"runs/phase3b"
SOURCE = ROOT/"runs/phase3a/workbook/statements.json"
N, LIMIT, K = 100, 768, 4
SALT = "phase3b-v1/"
METHODS = ("restart", "continue", "nested", "top")


def job(row, method, i, prefix=""):
    key = f'3b/{row["problem_id"]}/{method}/{i}'
    return key, row["statement"], prefix, LIMIT, BASE/"raw"/(key+".json")


def freeze():
    pool = [r for r in read(SOURCE) if r["fold"] == 0]
    rows = sorted(pool, key=lambda r: digest(SALT+r["problem_id"]))[:N]
    if len({r["problem_id"] for r in rows}) != N or len({r["template_sha"] for r in rows}) != N:
        raise ValueError("Bad cohort")
    if any(set(r) != {"statement","problem_id","fold","template_sha","split"} or
           r["split"] != "workbook" for r in rows):
        raise ValueError("Unexpected source")
    keys = [job(r, m, i)[0] for r in rows for m in (*METHODS,"initial","delay")
            for i in range(K if m in METHODS else 1)]
    seeds = {int(digest("phase2b/"+k)[:8],16) for k in keys}
    if len(seeds) != len(keys) or 4294967295 in seeds:
        raise ValueError("Seed collision")
    for prior in ("phase2b/initial","phase2b/primary","phase2b/fresh","phase3a/raw"):
        if any(read(p)["seed"] in seeds for p in (ROOT/"runs"/prior).rglob("*.json")):
            raise ValueError("Reused seed")
    pin(BASE/"protocol.json", dict(rows=rows, salt=SALT, pool_sha=digest(SOURCE.read_text()),
        model=str(DEFAULT), weights=pilot_cpu.WEIGHTS, precision="Q8_0",
        tokenizer=hashlib.sha256((DEFAULT/"tokenizer.json").read_bytes()).hexdigest(),
        runtime={f:hashlib.sha256((ROOT/"runtime"/f).read_bytes()).hexdigest()
                 for f in ("decode","repl","lean-toolchain")},
        code=signature("phase3b_protocol.py","phase3a.py","pilot_cpu.py","phase3_check.py",
                       "collect_attempts.py","hierarchy.py","generate.py","decode.cpp",
                       "parsing.py","verifier.py","dataset.py"),
        limit=LIMIT, temperature=.7, top_k=20, top_p=.95, draws=K, development=[0,1], score=[2,3],
        design=[
          "One initial generation per theorem. Stop on verified success. Never drop a theorem.",
          "Every unsolved theorem gets a separate delay restart plus four scored restart trials.",
          "Primary policy continues exact tokens at cap. On completed Lean failure choose latest nested cut at or before first error, then top-level cut before error. Otherwise restart.",
          "Also evaluate top-only, nested-only and continue-only with restart fallback.",
          "Four independent draws per available action. Distinct seeds across all draws.",
          "Primary endpoint is paired all-problem difference in success after initial plus one action under equal new token caps, using all four trials for fixed policies.",
          "Secondary endpoints include full prompt plus generation units per solve, ideal cache, equal full-token ceiling, and order to first success for preserve and restart.",
          "Delay filters on independent restart only. Compare reuse of first failure versus fresh restart among survivors and per original theorem.",
          "Measure breadth, hindsight and split-half repeatability. Select only with draws 0,1 and score on 2,3 for selection diagnostics. Keep diagnostic separate from deployment.",
          "Paired 95% percentile intervals by resampling whole theorems 10000 times, seed 31003. Secondary analyses exploratory.",
          "Require evidence of repeatable multi-problem improvement before predictor training. Target 20% lower cost per solve at matched coverage for practical impact."
        ]))
    return rows


def run(decoder, jobs):
    pilot_cpu.SLOTS = int(os.environ.get("B_SLOTS","20"))
    pilot_cpu.THREADS = int(os.environ.get("B_THREADS","6"))
    print("slots",pilot_cpu.SLOTS,"threads",pilot_cpu.THREADS,"jobs",len(jobs),flush=True)
    decoder.run(jobs, BASE/"decoder.log")


if __name__ == "__main__":
    run(ActionDecoder(), [job(r,"initial",0) for r in freeze()])
