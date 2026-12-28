# Reproducing the DeepSeek audit

Start with [the report](REPORT.md), [theory](THEORY.md), [development design](DESIGN.md) and [confirmation design](test.md). All paths in this guide are relative to this directory. The local model weights, original pinned environment, Lean and upstream research files remain in the shared workspace. The primary data fit in the two ledger directories. Preserve the original ledgers.

## Read-only verification and recomputation

Use the base Python environment for analysis. From this directory the commands below verify the original manifest, check the original study binding, and print the result. The primary output and subsequent scale estimates are deterministic under the recorded plan.

    sha256sum -c SHA256SUMS --quiet
    export OPENBLAS_NUM_THREADS=1
    python3 -B confirm.py check
    python3 -B test_theory.py
    python3 -B exact_power.py

The following commands rebuild the summaries from already generated tokens and verdicts. They overwrite derived results in place, so use a copy if preserving byte identity. Summaries use the original development CSV files in the confirmation binding. The original environment reproduces those files.

    bash summarize.sh dev
    bash summarize.sh test
    python3 -B sensitivity.py inspect
    python3 -B slots.py tail
    python3 -B paired.py
    python3 -B gatecheck.py
    python3 -B requirements.py
    python3 -B worldcheck.py
    MPLCONFIGDIR=/tmp/restart-fig ~/miniconda3/envs/ct/bin/python -B figure.py

For verification without regenerating development CSVs, use the following commands.

    python3 -B confirm.py primary
    python3 -B recount.py dev test
    python3 -B interval.py

[recount.py](recount.py) uses direct binary-word counts and a polynomial multiplication identity, entirely separate from the optimizer and decision code. It rebuilds indices, reference requests, all tape depths, tickets, scores, verification and segment checks. [interval.py](interval.py) independently recomputes the nuisance bound by polynomial division. [test_theory.py](test_theory.py) checks small binary sequence spaces and count identities. Recomputing summaries makes no model or Lean calls.

## Collection provenance

* [study.py](study.py) generated the 480 development draws and the confirmation data. [check_timeout.py](check_timeout.py) implements the isolated 120-second watchdog and separately rechecks the five original timeout calls. [sensitivity.py](sensitivity.py) used a separate process to rescore only development resource failures and unknowns with a higher heartbeat limit. No primary verdict changed.
* [optimize.py](optimize.py) created the candidate tables from the earlier development diagnostic in the sibling deep_replay directory plus an auxiliary grid. Rerun optimization only in a separate directory, since saved tables are bound by hash and solver optima can depend on versions. [forecast.py](forecast.py) and [compare.py](compare.py) produced the planning files before confirmation.
* The original launch command was `python3 -B confirm.py freeze 1680 8 6800 12000`. It checks the upstream lock, validates the table, verifies the cutoff, creates a new schedule and precommits independent tickets. It refuses to replace the existing test directory. [freeze.json](freeze.json) is the original design binding. The locally logged digest is `c790a95458bbaacca36a885f0bf87b243de32029c05c9ef4ee821d00be2b8280`. This is local evidence of the workflow, without external preregistration.
* Generator process commands were `python3 -B -u study.py dev gpu` and later `python3 -B -u confirm.py gpu`. Three separate sandboxed verifier processes ran in parallel with worker indices 0 through 2, using `python3 -B -u study.py dev worker0 3` or `python3 -B -u confirm.py worker0` with corresponding indices. The generation process never verifies generated Lean code. Each raw file binds the schedule, each Lean file binds its raw file, and a done file records the final number of batches.
* [slots.py](slots.py) with argument `repack` is the additional GPU control. It intentionally reuses seeds and records every moved path, including the score traces. The control has its own cost and does not contribute outcomes to the decision. [SLOTS.md](SLOTS.md) describes the exploratory trigger for this check.
* The 3,000 and 6,000-unit comparisons use the saved plan4 table for selective follow-up only at its designated 722-draw setting. Scores and adaptive counting are compared over the entire grid. The prior unbounded fine queue is truncated at 32 here because later trajectories are unavailable. [paired.py](paired.py) and [gatecheck.py](gatecheck.py) are additional exploratory sensitivity calculations after confirmation. All resampling uses the workload draw as the sampling unit. Resampling assumes independent draws from the fixed empirical population with repeat IDs allowed.

The fresh test is the only confirmatory inference here. Do not combine it with the original stopped campaigns or use a comparator as a substitute decision.
