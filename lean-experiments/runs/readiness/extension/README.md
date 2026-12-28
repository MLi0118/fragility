# Reproduction index

[Results](RESULTS.md) · [Math checks](CHECKS.md) · [Study plan](PLAN.md) · [Follow-up protocol](FRESH.md)

Use the base Python environment from this directory. The upstream pinned model, tokenizer, data and verifier dependencies remain in the shared workspace. The SHA256SUMS file is a post-run integrity record, distinct from the pre-generation design digest. Key checks with no new Lean or GPU work follow.

    export OPENBLAS_NUM_THREADS=1
    sha256sum -c SHA256SUMS --quiet
    sha256sum -c recovery/before.sha256 --quiet
    sha256sum freeze.json
    python3 -B independent.py
    python3 -B verify_extension.py
    python3 -B scores.py
    python3 -B crosscheck.py
    python3 -B sensitivity.py

The digest of freeze.json was 005a29bf0c95ee153af6e61aee64c2c3b1fefe59b9e7e2d5e2814cf47a33f62c. This was a local freeze. An independent public registration was not created. The two workload directories contain raw output, prompts, generator streams, Lean labels, schedules, rounding tickets and completion records. The external completion time stamp in done.json measures only the technical restart. Use the generator and recovery logs for the preceding run and the accounting files for GPU segment time.

Rebuilding these derived files overwrites summary files in place. Work in a copy if byte-level reproducibility of the original logs matters.

    python3 -B measure.py goedel
    python3 -B measure.py external
    python3 -B diagnostics.py goedel external
    python3 -B issues.py
    python3 -B reprice.py external goedel prior

The historical acquisition used workload.py for local statement eligibility, collect.py freeze for both studies, queue_gpu.py for sequential generation, and workers.sh for three separate sandboxed verification workers. The local queue waited without using GPU memory while an unrelated workload was running. Its initial 19,900 MiB threshold exceeded actual idle free memory of 19,841 MiB. This added about 87 minutes of idle waiting before I set the threshold to 19,500 MiB. Neither setting changed the model or analysis. Only resume.py handled the last external verification and generation batches. See recovery/NOTE.md. Original errors and logs were retained for provenance. Smoke tests used synthetic ledgers in temporary directories.

After the repeated-label discrepancy, freshbench.py checked the seven problematic cases. The diagnostic script now counts and reports conflicts with the first resolved status and handles deterministic absorbed arms. The full follow-up ran with LEAN_NUM_THREADS=1 and the fresh.py program, which uses ten low-priority worker processes and a new REPL per required Lean call. All 23,320 distinct endpoint records are already present in fresh/. Each entry is keyed by SHA-256 of the JSON pair of statement and token IDs. Each call has two check records. The cross-check maps these directly back to their occurrences, recomputes scores from binary string counts and verifies confidence bounds via an independent generating polynomial recurrence. There is no need to regenerate tokens or reissue verifier calls to run this arithmetic.

The summary sensitivity analysis for early-only actions in ticket.log uses the positive part of b(a−c) divided by the joint trigger probability, with maximal charge for any affected expanded draw. It is an upper proxy in expectation for the gain of having only the early retry as an alternative to restart. It is not a confidence bound or an estimate of the extra gain over a midpoint oracle.
