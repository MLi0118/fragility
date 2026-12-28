# Reproduction index

[Run record](RESULTS.md) · [Derivation checks](GUARANTEES.md) · [First study](PLAN.md) · [Auxiliary lower tests](AUXILIARY.md) · [Independent follow-up](STRATA.md)

Use the base Python environment from this directory. Data, pinned decoder, verifier and previous analysis dependencies remain in the shared workspace. The acquisition files are included locally. The post-run manifest is distinct from the design hashes in freeze.log and strata-freeze.log. It supplies a local consistency check and cannot prove registration time or authenticate the hardware. The initial experiment has four tags dm, gw, dw, gm. The follow-up is sd. DeepSeek means DeepSeek-Prover-V2-7B and Goedel means Goedel-Prover-V2-8B. Workbook is the original 1,888-item Lean-Workbook fold 4. miniF2F uses the 242 compatible prompts in the [local eligibility record](../extension/workload.log).

## Read-only checks

    export OPENBLAS_NUM_THREADS=1
    sha256sum -c SHA256SUMS --quiet
    python3 -B final_checks.py
    python3 -B ceiling.py
    python3 -B intervals.py
    python3 -B matched.py
    python3 -B deterministic.py
    python3 -B overview.py

final_checks.py verifies all local design hashes, the unknown screen logic, both expanded tables, the midpoint table and the exact dual gap. Inspect [final checks](final-checks.log). Confidence tails can also be reproduced without the fixed-point algorithm, using the commands below. The follow-up exact integer calculations can take several minutes.

    python3 -B rational.py cut
    python3 -B rational.py dm gw dw gm
    python3 -B sd_rational.py cut
    python3 -B sd_rational.py

## CPU replay from committed observations

These commands regenerate the named analysis files in place, including normalized ledgers, control summaries and diagnostics. Use a copy if retaining the exact post-run hashes is important. The commands require no execution of generated proof text.

    for tag in dm gw dw gm
    do
        python3 -B report.py "$tag"
        python3 -B lower.py "$tag"
        python3 -B controls.py "$tag"
    done
    python3 -B inspect_runs.py dm gw dw gm
    python3 -B strata_report.py
    python3 -B sd_audit.py
    python3 -B cost_curve.py
    python3 -B stress.py
    MPLCONFIGDIR=/tmp/restart-matplotlib /home/bruinml/miniconda3/envs/ct/bin/python graph.py

Per-tag files ending in -results.json give the frozen outcomes. -results.csv gives one row per draw. -accounting.json, -diagnostics.csv and -controls.json contain resources, diagnostics and ablations. The four original tags also have -lower.json and -paired.csv. The power files are descriptive simulations. In sd-power.csv the per-depth level is held fixed at .025 for fair budget comparisons. The frozen conditional ticket probabilities in sd-controls.json use .0125 at eight and .025 at sixteen.

## Provenance

Acquisition used gpu_queue.py and strata_queue.py in the GPU environment, with workers.sh and sd-worker.sh running separately in the sandbox. No additional GPU work is needed to reproduce the inference. Do not refreeze or overwrite the original ledgers for a replay. Each raw batch is bound to the schedule, and each verification batch to its exact raw bytes. Scores are fitted by slices.py and extended_fit.py. The depth-eight historical objective and a rounded feasible dual are preserved in dual.json. The joint LP and alternate degrees are exploratory. Downstream data files contain model-generated material and are intended as data only.
