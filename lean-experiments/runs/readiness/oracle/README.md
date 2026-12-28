# Reproducing the oracle analysis

Read [the results](REPORT.md) and [the derivation](THEORY.md). Run commands from the project root. The scripts consume the saved confirmation JSON ledger and derived draw tables. They never run inference. Use Python with SciPy and NumPy.

    cd runs/readiness/oracle
    export OPENBLAS_NUM_THREADS=1
    python3 -B verify.py
    python3 -B repeats.py
    python3 -B primal.py

The first command after setting the environment checks the analytic example, saved dual bounds, likelihood supports and 27 rational counterexamples. The last two rewrite only derived outputs. To refit everything, use the following order in the same directory.

    python3 -B model.py
    python3 -B profile.py
    python3 -B zero.py
    python3 -B certificate.py
    python3 -B primal.py
    python3 -B hindsight.py
    python3 -B allmarks.py
    python3 -B repeats.py
    python3 -B verify.py

The unrestricted and null likelihood proposals use solver.py. The exact support checker is rigorous.py. Continuous optimization proposes parameters, so equally good witnesses may differ across numerical libraries. Scratch files are preliminary diagnostics and are not dependencies. The original experimental decisions and frozen protocol are untouched.
