# Reproducing Priority 4

[Results and recommendation](REPORT.md) · [Mathematical derivations](THEORY.md) · [Chart](power.png)

Run in this directory with Python, NumPy, SciPy, a C++17 compiler and Matplotlib for the figure. The supplied tables and results already contain the outputs. Rebuilding will overwrite generated files. Keep the current tables when comparing platforms since LP tie-breaking, numerical optimizers and random libraries may vary. Use Python with assertions enabled. No model or verifier service is needed.

    cd runs/readiness/design2/multilevel
    export OPENBLAS_NUM_THREADS=1
    g++ -O3 -std=c++17 -Wall -Wextra -fPIC -shared trial.cpp -o trial.so
    python3 -B inventory.py
    python3 -B scan.py > scan.log
    for i in 0 1 2
    do
        python3 -B train.py "$i" > "train$i.log"
        python3 -B finalstudy.py "$i" > "final$i.log"
        python3 -B control.py "$i"
        python3 -B signed.py "$i" > "signed$i.log"
    done
    for b in 1650 3000
    do
        python3 -B robust.py "$b"
    done
    python3 -B verify.py > verified.log
    python3 -B iid_errors.py
    python3 -B exact.py > exact.log
    python3 -B independent.py > independent.log
    python3 -B ablate.py > ablation.log
    python3 -B stress.py > stress.log
    python3 -B shared.py > shared.log
    python3 -B diagnostic.py > diagnostic.log
    MPLCONFIGDIR=/tmp/ml_mpl ~/miniconda3/envs/ct/bin/python -B figure.py
    python3 -B ceiling.py

The figure command uses the local Python environment containing Matplotlib. A different Python with Matplotlib and NumPy also works. The full run uses simulations for design, conditional evaluation and ablations. To check only the main size bounds use verify.py with the supplied JSON files. To inspect an action in the report use the following demonstration.

    python3 -B decision.py plan4.json 25 20000000
    python3 -B decision.py plan4.json 25 20000000 --unknown 1

For an actual study freeze a verified plan, generate and log one independent uniform integer ticket from 0 through 99,999,999 before looking at results, and complete all planned screens within budget. Supply the number retained including unresolved screens, that ticket and the number of unresolved screens. The tool returns the selected prefix length and required known clearances under arbitrary missingness. It cannot validate a sampler, budget ledger or study protocol.

## File map

* worlds.py reads [fixed Goedel witnesses](../audit/pair.json) and [earlier fits](../../oracle/fits.json). inventory.py scans only the counted draws in the two [confirmation ledgers](../../confirmation). diagnostic.py computes idealized conditional failure-count laws and the cost of **new** screens plus complete paired follow-up. The historic-prefix proposal avoids the new screen cost.
* trial.cpp simulates the screen, nested walks, independent-level and antithetic samples. Its queue visits leads in increasing order and breaks ties in draw order. It tracks charges in half units. Calls crossing the cap cannot contribute to a pass. Different candidate survivor prefixes in a training study share potential outcomes. engine.py builds the LP, invokes HiGHS, and integrates over the final ticket. The optional smooth mode is unused.
* scan.py screens counting options. train.py defines the ten plan indices and screens sample sizes and four coarse limits on 3,000 training and 3,000 evaluation draws of a whole study per candidate. finalstudy.py uses 24,000 new studies to refit each selected table. result*.csv contains the earlier deterministic counting comparisons and transfers. control.py separately tunes a randomized cutoff comparator on 5,000 studies per option, then evaluates each method on its own 30,000 fresh studies. control*.csv supplies the main comparison. The baseline draws differ from the deterministic n0 and j0 in the plan files.
* robust.py fits two shared tables on equal-weight P, Q and R. joint-*.csv uses a deterministic comparison. shared.py supplies the headline shared-plan comparison against separately mixture-tuned randomized counting. stress.py tests selected randomized controls, boundary cases and transfers. Its joint rows use workload-specific counts when available. iid_errors.py supplies a wider missing-data check against the deterministic controls. ablate.py refits the same designs without partial sample actions, verifies their rational bounds and evaluates on paired simulations.
* verify.py checks each plan*.json file with rational arithmetic. verified.log lists the coefficient upper bound, a numerical grid estimate of the relaxed maximum, and the exact deterministic count size rounded for display. independent.py reimplements the forward simulation with multinomial gate histograms, joint flag categories, explicit tickets and individual steps. independent.log lists plan, independent power, earlier result-file power and approximate standardized difference. stress.log begins with a larger follow-up for plan 8.
* signed.py fits and checks independent multilevel corrections (kind 0) and the antithetic control (kind 1). signed*.json gives planned counts, tilt, validation power, overrun rate, uncapped power and mean price. exact.py independently brackets the log calibration using integer derivative signs. price_check.csv gives the maximum upper-check discrepancy for all cutoffs in use.
* figure.py joins the main tables and writes comparison.csv, power.png and power.pdf. Probability columns use fractions. The last two method columns in comparison.csv use 12,000 studies each. ceiling.py computes the randomized full-information power benchmark from the selected sample sizes.
