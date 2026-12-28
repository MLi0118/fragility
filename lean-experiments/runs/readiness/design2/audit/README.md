# Reproducing the Priority 3 audit

[Decision](REPORT.md) · [Proof audit](AUDIT.md) · [Cost analysis](COMPLEXITY.md) · [Prior work](PRIOR_ART.md)

Run from the repository root in Python with NumPy and SciPy. All calculations use CPU and local files. The original design files and ledgers are left intact. The implementation is separate from the earlier simulation and proof code. The same assistant performed both investigations. No external mathematical review is implied.

    cd runs/readiness/design2/audit
    export OPENBLAS_NUM_THREADS=1
    python3 -B independent.py > independent.log
    python3 -B failures.py > failures.log
    python3 -B prove.py > proof.log
    python3 -B levels.py > levels.log
    python3 -B simulate.py > simulation.log
    python3 -B counterexamples.py > counter.log

The primary proof uses the fixed populations in pair.json. To rerun the numerical witness search, use the following order. Rounding and optimizer choices can change the generated witnesses across platforms. Save a separate copy of the supplied witnesses when comparing new solutions.

    python3 -B nearby.py > nears.log
    python3 -B pair.py > pair.log
    python3 -B prove.py > proof.log

- independent.py uses exact rational arithmetic for gate and path identities, binomial calibration and the shallow information inequalities. Its KL enclosures use a finite positive atanh series with an outward tail bound. Floating point checks of elementary lower-bound constants supplement the written proof.
- simulate.py implements a separate simulator of ordered priority scheduling. It draws the complete gate histogram, then the order of the triggered types given their number, and skips geometric runs of equal outcomes. Seeds differ from the original simulations.
- failures.py gives an exact rational lower bound on a false-pass probability when replay steps are dependent. counterexamples.py checks the effect of ties, duplicate draws and extra looks. Its stress.csv original rows reference the earlier simulations. Other rows use 6,000 studies. The ceilings use a first-passage formula.
- nearby.py is a numerical search on a finite set of types with two prefix qualities. pair.py rounds two search results to 1,888 sites and adjusts interior probabilities. prove.py treats the resulting decimals as exact rationals and needs no optimizer. Its lower bound is downward-rounded integer dynamic programming. Levels and the witness search report floating point diagnostics separately.
- levels.py checks signed multilevel moments with a direct killed-walk transition and an independent spectral formula. There are no claims of practical multilevel power based on that check.
