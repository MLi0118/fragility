# CPU reproduction

See [the results](REPORT.md) and [the proofs](THEORY.md). These programs use previously fitted synthetic laws from the sibling oracle directory. There is no code here for running models or contacting a verifier. Use Python with NumPy and SciPy, a C++17 compiler, and Matplotlib for the optional chart. The following commands run from the project root.

    cd runs/readiness/design2
    export OPENBLAS_NUM_THREADS=1
    python3 -B check.py
    g++ -O3 -std=c++17 -Wall -Wextra -fPIC -shared queue.cpp -o replay.so

To regenerate the calculations, run the following from that directory. Floating point optimizer results and simulation streams may differ across platforms. The finite alternatives need only be feasible. The check reconstructs the exact rational gains and recomputes the information bounds from the saved parameters.

    python3 -B optimize.py goedel-0 > goedel.log
    python3 -B optimize.py deepseek-0 > deepseek.log
    python3 -B shallow.py > shallow.log
    python3 -B check.py > check.log
    python3 -B experiment.py goedel-0 > queue-g.log
    python3 -B experiment.py deepseek-0 > queue-d.log
    python3 -B validate.py goedel
    python3 -B validate.py deepseek
    python3 -B operational.py > ops.log
    python3 -B holdout.py
    MPLCONFIGDIR=/tmp/design2_mpl ~/miniconda3/envs/ct/bin/python -B figure.py

* walk.py propagates the joint cost and label distribution. optimize.py evaluates all serial choices. In the serial tables K=1 means no replay. B80=inf means no crossing within 4,000 full equivalents.
* queue.cpp samples binary calls directly. experiment.py runs an initial 2,000-replicate search. Its queue80 entries of 4,050 are overflow sentinels. The exploratory upper columns simulate a clairvoyant cost relaxation. These are independent estimates with Monte Carlo error. The relaxation counts at least the first N−j ordered gates and the cheapest required first-return paths among all N potential flags. Conditional on return, a positive-drift walk swaps its up and down probabilities. The extra cost of a second ending on a successful pair is sampled conditionally. These columns are unused in the main results.
* validate.py compares the C++ serial simulation with polynomial evaluations and generates alternative-workload checks. The stress rows use 544 Goedel and 663 DeepSeek draws. A depth of 100000 exceeds what the global cap permits. operational.py screens practical caps. holdout.py uses separate random seeds for the displayed results and Clopper–Pearson simulation intervals. Its name refers only to simulation randomness. It draws no held-out theorems.
* shallow.py searches for low-divergence pooled nulls. Its log shows the continuous pre-rounding diagnostics. Use bounds.csv from check.py for the reported integer workloads. The original studies are left intact.
