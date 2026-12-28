# Priority 5 replay artifacts

[Report](REPORT.md) · [Methods and proofs](METHODS.md) · [Initial plan](PLAN.md) · [Analysis choices](ANALYSIS.md) · [Follow-up plan](REPLICATION.md)

The two subdirectories contain saved schedules, generation batches with exact token IDs, first-token laws, per-segment score digests and timings, and endpoint evidence. The original ledgers in [confirmation](../confirmation) were read only. The files named old and repeat are reproducibility controls and do not contribute observations. The two replication subdirectories contain separate follow-up samples. The model-level verified manifests cover the initial study files. SHA256SUMS covers the final package.

## Reproduce from saved records without GPU or Lean calls

Run from the repository root with Python, NumPy and SciPy. The chart needs Matplotlib. These commands regenerate derived outputs only.

    cd runs/readiness/deep_replay
    export OPENBLAS_NUM_THREADS=1
    sha256sum --check --quiet SHA256SUMS
    python3 -B checks.py
    python3 -B analyze.py goedel
    python3 -B analyze.py deepseek
    python3 -B bracket.py goedel deepseek
    python3 -B recount.py goedel deepseek
    python3 -B sensitivity.py goedel deepseek
    python3 -B compare.py goedel deepseek
    python3 -B pairing.py
    python3 -B collision.py
    python3 -B followup.py goedel deepseek
    python3 -B tail_analysis.py goedel deepseek
    MPLCONFIGDIR=/tmp/deep_mpl ~/miniconda3/envs/ct/bin/python -B figure.py
    MPLCONFIGDIR=/tmp/deep_mpl ~/miniconda3/envs/ct/bin/python -B full_paths.py

The chart interpreter can be any Python with Matplotlib and NumPy. For model integrity review, run python3 -B pins.py one directory above. It reads local weights and checks versions. The supplied model environment, tokenizers and Lean assets are external to this small package.

## Data collection provenance

* collect.py checked the original review, saved an independent entropy-based schedule, reproduced A and S with the old keys, and generated every new B, S and T with separate segment keys. B starts from the prompt. S and T start from the exact old A prefix. Segments follow the decoder in [fixed.py](../fixed.py). A singleton repeat used only one active slot per batch. All runs used the same local RTX 4000 Ada. The source digest in each plan binds the collection script.
* verify.py processed saved batches as they arrived, using [the original verifier](../judge.py). It also guarded the full combined history and new streams. After Goedel generation and verification finished, collection began on DeepSeek. limit.py performed a separate lower-priority sensitivity recheck with twice the heartbeat cap. Counts of unique token streams and label changes including repeated strings are distinct. Labels remain separate.
* replicate.py generated Goedel then DeepSeek with new keys. The Goedel anomaly concerns token equality alone. For DeepSeek two instances of replicate_judge.py, on block parities 0 and 1, used separate worker pools. Each success was checked independently. followup.py checks seed separation across both studies and the prior ledgers and performs the prespecified conditional tests.
* The generation programs are operational scripts with resume logic. Do not run them against the archived directories to perform offline analysis. A new study should use a separate destination and schedule. The verifier polls the corresponding generation files and requires the original local runtime.
* checks.py enumerates every triple sequence through depth 5. bracket.py tests 441 parameter pairs per depth and computes the signed and permutation proxies. recount.py uses the standard library, original ledgers and rational arithmetic to independently check paths, seed derivation, success consistency, first passage and both scores. pairing.py and collision.py condition on each prefix's data. The latter computes the exact string-collision law via factorial moments. For a multiset of endings, count ways to choose k disjoint identical pairs, divide by the successive odd factors for including them in a uniform perfect matching, and substitute z−1 in the resulting factorial-moment polynomial.
* In the CSV trajectory column, + means only endings solved, − means only the fresh attempt solved, and a dot means agreement. Keep this field as text if importing into a spreadsheet. Indices are zero-based historical draw numbers. Curves through 16 use all selected flags. Later rows only cover the prespecified subsets. All solve counts in the flag CSVs use the first 16 comparisons. The full trajectory can run longer.

* [The step-32 extension](TAIL.md) uses tail32.py for generation and two verifier processes partitioned by block parity. Each model has its own tail folder. tail_analysis.py merges by draw and comparison only for first-passage analysis, checks stream uniqueness across phases and reconstructs leads. Use the through32 tables to include all saved flags when estimating clearance by 32. The original curve tables intentionally preserve the initial subsets above step 16.
