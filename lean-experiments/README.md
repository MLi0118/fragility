# Lean proof fragility infrastructure

From this directory on the workstation, run

    python3 -m unittest -v
    python3 smoke.py

The tests use real Lean processes. The smoke test loads Goedel-Prover-V2-8B once,
generates a deterministic tactic body on CPU, and checks it against a fixed theorem.
It prints the prompt and generation token counts, raw continuation, extracted body,
Lean messages and verdict. A failed proof exits with status 1. Counts include the
generated closing fence and end token. These counts alone do not measure FLOPs.
Use DEVICE=cuda python3 smoke.py only on an available GPU with space for BF16 weights
and inference. The CPU path is for small checks.

## Local dependencies

Tested with Python 3.14.8 and the packages in requirements.txt. The model snapshot
path and revision are in generate.py. Set PROVER_DIR to a local copy of that
Goedel snapshot to override it. The prompt includes the beginning of the assistant's
answer so generation continues inside the original theorem. The tokenizer checks
exact whitespace preservation at startup and on every prompt.

The ignored runtime directory is already populated. To rebuild from a compatible
built Mathlib tree with the JSON REPL fork, run

    bash setup.sh /path/to/mathlib4

This requires elan with Lean 4.9.0, lake, rsync and GNU stdbuf. The script copies
compiled libraries and the REPL. With no argument it uses the workstation checkout
listed in setup.sh. Running the tests needs no access to that checkout.

## Verification contract

Use a Pool as a context manager and call check(statement, body) from one or more
threads. Supply trusted Mathlib-only headers ending in := by and indented tactic
bodies. Imports are removed because each worker starts with Mathlib loaded.
Each check reuses that initial environment. A worker timeout raises an exception
and triggers replacement on next use. Record infrastructure errors separately
from proof failures.

The REPL reports physical line offsets. Phase 2 maps those to one-based spans in
the original body. Successful elaboration also needs a #print axioms report for
the requested theorem with dependencies limited to propext, Classical.choice
and Quot.sound. The lexical guard is conservative and is not a security sandbox.
Only run this harness with appropriate isolation.

## Phase 2

Run from this directory with the model snapshot and Lean runtime above.

    mkdir -p runs
    python3 dataset.py > runs/preflight.jsonl
    python3 folds.py
    python3 collect_attempts.py runs/pilot --device cuda --count 30 --attempts 2 --group 1 --limit 1536
    python3 phase2.py runs/pilot
    python3 phase2.py runs/pilot --label --max-labels 2 --microbatch 2
    python3 phase2.py runs/pilot --label --microbatch 2

Use CUDA only when available. The smaller CPU shakeout uses

    python3 collect_attempts.py runs/cpu --count 4 --group 4 --limit 512
    python3 phase2.py runs/cpu

See [data provenance](data/README.md). Preflight intentionally uses skip and
requires exactly one unsolved-goals diagnostic per declaration. Failures in this
stage must be fixed before sampling. The run manifest includes the ordered
declarations, sampling settings, software versions and source hashes. Repeating
a command with the same configuration resumes completed shards. Do not run
two writers in the same directory. Use a fresh run name for changed settings.
The group size times attempts determines initial batch size. Seeds apply to
entire batches, so changing batching or hardware can change draws. Keep the raw
artifacts. A temperature of 0.7, top-k 20 and top-p 0.95 are used in the pilot.

### Outputs and interpretation

- batch-*.json keeps every continuation, token IDs, stopping condition, prompt
  length, padded width and generated length. Cumulative token counts are not
  FLOP or wall-time estimates.
- checked/attempts.json retains every result, including failures to parse.
  The assistant is prefilled into a code fence after the fixed theorem and plan
  marker. Only its continuation is used. Malformed responses, extra candidates,
  blocked commands and dedented rewrites are rejected. Failed completions at
  the length limit without a terminator are censored. A verified complete body
  can succeed even if the closing fence is missing. A Lean resource error is
  distinct from a failed proof. A worker exception interrupts the run for retry.
- Only completed, admissible failures enter labeling. Macro-steps follow
  indentation, keeping nested proofs and bullet blocks together. This is a
  heuristic, not the Lean parser. Inspect representative spans before training.
  Prefixes are exact substrings including the original indentation. No
  standalone elaboration of incomplete prefixes is required.
- checked/audit stores per-attempt raw probe batches, checks, label.json and an
  aggregate summary. Each nonterminal probe draws eight stochastic completions,
  with a cap of twice the removed suffix tokens clamped to 256 through 2048.
  R(n) is zero by convention. The search and exhaustive scan share primary draws
  to isolate search error. Fresh draws retest both boundary neighbors except n.
  All-invalid or all-censored batches provide no negative evidence. A mixed batch
  uses success within eight total draws. Inspect the rejection and truncation mix.
- Unrecoverable restarts, unstable boundaries, unusable batches and observed
  nonmonotonicity receive no label. An accepted label measures recovery under this
  prover and budget only. Even two zero-success batches do not prove impossibility.
  The optional --binary-only mode skips unqueried prefixes and cannot exclude
  hidden reversals. Keep it separate from audited results.
- Use folds.partition for problem-grouped development. Keep raw checks, probe
  outcomes and labels outside predictor inputs. Never estimate end-to-end solve
  rates on just accepted labels. Keep the validation corpus separate from the
  eventual untouched benchmark and evaluate every benchmark problem.

### CPU shakeout and next experiment

The eight 512-token draws were an engineering check. To replay the two
shortened solved proofs against Lean, run python3 suffix_smoke.py after the
CPU commands above. This uses only solved examples and its own 64-token
limit, separate from the labeler. It is not a repair benchmark.

For the next validation pilot, use a fixed 1536-token generation limit for
the entire preselected 30-problem cohort. Record every attempt, including
the four problems already used in CPU debugging. Treat the whole cohort
as development data. Check truncation, parsing failures, steps per proof,
eligible and accepted counts, number of distinct theorems, reversals and
boundary stability before fitting anything. Inspect labels for both short
and long proofs. A large unlabelable fraction should trigger a review of
the prompt, segmentation and sampling budget, not removal of hard problems
from an end-to-end evaluation. A modal share below 25% and mean relative
position in [0.40, 0.60] are development diagnostics only.

## Phase 2B CPU pilot

See [the pilot report](PHASE2B.md). The Q8_0 experiment is separate from the BF16 workflow above.
For a new machine, prepare the Lean runtime, Python dependencies, matching Goedel snapshot,
CMake and a C++17 compiler. Run bash setup_pilot.sh to build the pinned CPU runner and
convert the checkpoint. On this workstation those artifacts are already present.

    sha256sum --check runtime/weights.sha256
    python3 pilot_cpu.py
    python3 audit_pilot.py
    python3 inspect_spans.py
    python3 pilot_analysis.py
    python3 sensitivity.py
    python3 -m unittest -v

The first two scripts resume under runs/phase2b. Do not run simultaneous writers.
The last three analysis scripts read the saved data. The optional check_progress.py
prechecks completed probe records during generation, before the main verification
stage. Benchmarks of absolute speed should be done on an idle machine.

## Phase 3A

Read [the experiment report](PHASE3A.md) and [the policy comparison](runs/phase3a/comparison.csv).
The existing Phase 2B raw artifacts, Q8_0 runner and persistent Lean runtime are required.
Use a single writer per stage. Run from this directory.

    python3 hierarchy.py
    python3 phase3a.py --plan
    python3 -u run_phase3a.py
    python3 phase3_check.py
    python3 phase3_analysis.py
    python3 phase3_sensitivity.py

The checker can also run with --watch after planning, while generation is active. The
runner uses eight CPU threads and 24 slots. The comparison requires NumPy and SciPy
(tested with SciPy 1.18.1). Assemble the statement-only pool independently with

    ~/miniforge3/envs/melanieli_pf/bin/python workbook.py
    python3 workbook_check.py
    python3 phase3_export.py
    python3 -m unittest -v

The first workbook command uses PyArrow 26.0.1 and RapidFuzz 3.14.6. The local
Lean-Workbook snapshot and exclusion file defaults are defined in workbook.py.
MINIF2F_EXCLUSION can point to an equivalent 244-row file containing split and
formal_statement. Do not use test proofs for generation or scoring. Keep the
historical variable-budget data separate from the new equal-cap observations.

Raw data, checked outputs, input fingerprints, templates, diagnostic trees, prefix
outcomes, estimates, model predictions, scenario-level replays and reports are
under runs/phase3a. See artifacts.json for hashes. The runs directory is ignored
by Git. The initial verification pass was updated to isolate repeat worker failures
after a timeout. The first version and both verifier manifests are retained there.

## Revised Phase 3B

See [PHASE3B.md](PHASE3B.md) for scope and interpretation. The study uses
the Phase 3A statement pool and runtime. Treat its fold 0 as development data.
From the project root run the following commands in order.

    sha256sum -c runtime/weights.sha256
    OPENBLAS_NUM_THREADS=1 python3 -m unittest -v
    OMP_WAIT_POLICY=PASSIVE GOMP_SPINCOUNT=0 B_THREADS=6 B_SLOTS=20 python3 -u phase3b_protocol.py
    OMP_WAIT_POLICY=PASSIVE GOMP_SPINCOUNT=0 B_THREADS=8 B_SLOTS=24 python3 -u phase3b.py
    OPENBLAS_NUM_THREADS=1 python3 phase3b_analysis.py
    OPENBLAS_NUM_THREADS=1 python3 phase3b_sensitivity.py
    python3 -u audit_phase3b.py

The first two generation scripts validate existing records and skip saved draws.
The collector also accepts --watch while the first stage runs. The audit repeats
all successes in reverse job order in fresh Lean workers. For a new experiment
use a separate workspace to preserve the pinned files under runs/phase3b.
The original run pinned analysis.json before first-attempt scoring. To do the
same for a fresh run, run the following before checking initial attempts.

    python3 -c 'from phase3b_analysis import BASE, pin, signature; pin(BASE/"analysis.json",signature("phase3b_analysis.py","phase3_analysis.py"))'

## Phase 3C

Read [PHASE3C.md](PHASE3C.md) for the design and results. This study uses
the Phase 3A pool, the Phase 3B cohort manifest for exclusion, and a GPU with
room for the unquantized BF16 snapshot and attention cache. The GPU stage
only generates tokens. Use the isolated Lean environment for the checks.
Keep fold 1 of the statement pool as development data.

    python3 -u phase3c_gpu.py --smoke
    python3 -u phase3c_gpu.py
    python3 -u phase3c_verify.py
    python3 -u audit_phase3c.py
    OPENBLAS_NUM_THREADS=1 python3 phase3c_analysis.py
    OPENBLAS_NUM_THREADS=1 python3 phase3c_sensitivity.py
    OPENBLAS_NUM_THREADS=1 python3 -m unittest -v

The two verification commands also take --watch to run while sampling.
The analysis reads saved endpoints and needs no GPU. Generation skips
existing files. Use a separate workspace for an independent run. Model
weights, local compiled Lean dependencies and prior statement pool are
external prerequisites for the full workflow. The evidence archive contains
the sampled statements, original outputs, timings, checks and model decisions.

## Phase 4

See [PHASE4.md](PHASE4.md) for the study and its limitations. Keep the new
Workbook fold 2 cohort and the chosen validation declarations as development
data. The full run needs the earlier workbook pool, Phase 3B and 3C manifests,
Phase 3C decisions, both original tokenizer snapshots, the existing CPU
runtime and the compiled Lean environment. The default DeepSeek snapshot
is a8d9e14432b2e8dd9df2a4d4e70f1ba9bc8d9b7b. setup_phase4.sh uses the local
JSON files and downloads the two public model shards (13.8 GB) with hash checks.
The converted model uses external tokenization exclusively. Generate in a
separate workspace to preserve existing artifacts. Run verification in an
isolated environment.

    bash setup_phase4.sh
    bash build_phase4.sh
    OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 python3 convert_phase4.py
    OMP_WAIT_POLICY=PASSIVE python3 smoke_phase4.py
    export OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE GOMP_SPINCOUNT=0
    python3 phase4.py goedel --freeze
    bash run_phase4.sh goedel
    bash run_phase4.sh deepseek
    python3 phase4_analysis.py
    python3 phase4_concise.py run
    python3 phase4_concise.py check
    python3 phase4_concise.py audit
    python3 phase4_sensitivity.py
    python3 phase4_plot.py
    python3 -m unittest -v

The analysis needs NumPy and SciPy. The optional plot uses Pillow and DejaVu
Sans. Run the concise commands sequentially on first use so that only one
process initializes the manifest. The original study verified endpoints while
sampling. Worker timeouts and batch arithmetic can vary on other systems.
The evidence archive includes endpoint files, checks, sampled statements and
source code. It omits large external prerequisites and earlier training data.
