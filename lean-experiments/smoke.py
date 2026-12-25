import json
import os
from generate import Prover

statement = "theorem smoke (a b : ℕ) (h : a = b) : a + 1 = b + 1 := by"
sample = Prover(os.getenv("DEVICE", "cpu")).generate(statement)
print(json.dumps(sample, ensure_ascii=False), flush=True)
from verifier import Pool
with Pool() as pool:
    result = pool.check(statement, sample["body"])
    print(result)
    if not result["ok"]:
        raise SystemExit(1)
