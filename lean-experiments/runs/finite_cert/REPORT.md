# How far do 200–1,000 theorems go?

**A two-percentage-point guarantee is practical in some synthetic regimes.** In a workload with 1.012% exclusive alternative successes and zero oracle gain, 1,000 theorems gave the original four-call procedure 78.1% power. A randomized use of exchangeable completions reached 91.1% and the moment betting test reached 91.2% in simulation. When exclusive successes rose to 2.666% with the same zero gain, none of these tests reliably certified two points. A failure to certify does not establish that a controller helps.

This is a CPU-only synthetic study. We used no theorem files, generation models, Lean checks or archived outcomes. The illustrative margin is absolute **workload** coverage, including first successes. The target is a selector choosing one restart or two independent same-prefix suffixes after an original failed full draw. The suffix has half the cost. All draws use the same conditional sampler, with one fixed cut. No conclusion about the real models follows from these examples.

![Exact probability of certifying the two-point margin](power.svg)

## Design and results

[Design](design.md) · [Population definitions and exact target values](populations.csv) · [Main results](results.csv) · [Exploratory results](thinning.csv)

Use the notation in the [population note](../../SPARSE_MOMENT_CERTIFICATES.md). Q is the fresh failure probability for the sampled theorem and X is the failure probability of the sampled prefix. The oracle gain is G = E[X(Q−X²)₊]. The exclusive-success rate π = E[QX(1−X²)] counts cases where the original and restart fail but at least one suffix passes. G ≤ π. The gap captures chance wins that even an ideal selector cannot foresee. A 95% certificate passes if its upper limit is at most 0.02. Power is the probability of passing on a new sample of N theorem units.

For each of 10 workloads and N in {200, 400, 1,000}, we sampled 500 independent replicate count vectors directly from the exact categorical transcript probabilities, equivalent to iid theorem trials. Each trial uses at most four outcomes. Methods share trials for the original design. The additional randomized statistic uses its exact binomial law with a separate seed. Monte Carlo standard error is at most 2.24 percentage points for a proportion, about ±4.4 points for a rough 95% interval near 50%. We use exact binomial power whenever available. The largest simulated versus exact difference across the main binary test cells was 4.72 points. Columns are standalone procedures, not a license to select the most favorable on the same data.

### Chance of certifying a two-point margin

| Workload | N | Staged 3 | Staged 4 | Symmetric 3 | Randomized 4 | Moment bet 4 |
|---|---:|---:|---:|---:|---:|---:|
| Rare | 200 | 0% | 50.7% | 50.6% | 72.9% | 57.6% |
| | 400 | 50.6% | 95.1% | 95.1% | 99.5% | 98.4% |
| | 1,000 | 97.1% | >99.9% | >99.9% | >99.9% | 100% |
| Moderate | 200 | 0% | 13.1% | 12.9% | 19.1% | 19.0% |
| | 400 | 12.9% | 42.3% | 41.7% | 59.4% | 56.4% |
| | 1,000 | 42.3% | 78.1% | 77.3% | 91.1% | 91.2% |
| Small real gain | 200 | 0% | 17.1% | 5.9% | 25.8% | 8.2% |
| | 400 | 5.9% | 53.3% | 18.6% | 72.2% | 39.4% |
| | 1,000 | 16.9% | 89.2% | 35.1% | 97.3% | 83.0% |

Only the moment bet column is Monte Carlo here. The three-call staged certificate cannot reach two points at N=200 even if its count is zero. The symmetry-based three-call alternative can. The cubic correction did not change any original four-call two-point critical counts.

### Median upper limits at N=1,000

| Case | True G (pp) | π (%) | Staged 3 | Staged 4 | Randomized 4 | Moment bet 4 |
|---|---:|---:|---:|---:|---:|---:|
| Zero | 0 | 0 | 0.60 | 0.30 | 0.20 | 0.49 |
| Rare | 0 | 0.339 | 1.25 | 0.77 | 0.70 | 0.83 |
| Moderate | 0 | 1.012 | 2.09 | 1.69 | 1.53 | 1.57 |
| Frequent | 0 | 2.666 | 4.31 | 3.70 | 3.43 | 3.41 |
| Flat | 0 | 10.938 | 14.83 | 12.76 | 11.56 | 11.98 |
| A | 0 | 11.074 | 14.83 | 12.87 | 11.61 | 12.38 |
| B | 2.391 | 11.074 | 14.83 | 12.87 | 11.64 | 12.28 |
| Small real gain | 0.859 | 0.879 | 2.60 | 1.57 | 1.37 | 1.70 |
| Boundary | 2 | 2.045 | 4.78 | 3.01 | 2.77 | 3.46 |
| Unsafe | 3.724 | 3.809 | 7.93 | 4.95 | 4.66 | 6.06 |

For frequent disagreements at N=1,000 the randomized four-call procedure certified three points in 19.8% of trials and five points in 100%. In the moderate workload it certified one point in just 3.6%. A wider margin changes the question and must be justified before data collection.

Zero, rare, moderate and frequent mix equally many theorem types with Q=0.2 and Q=0.8. Given failure, X is respectively 1, 0.995, 0.985 or 0.96. Unconditionally X equals that value a with probability Q/a and otherwise zero. Flat and A/B are Examples 1 and 2 of the population note. Small gain, boundary and unsafe mix an unrepairable type (Q=0.5, X either 0 or 1) with a repairable type (X=0.25 with probability 1/3, otherwise 1). The latter's weight is respectively 0.15, 0.02×192/11 and 0.65. All laws satisfy E[X|T]=Q.

### Confidence and interpretation

The smallest observed empirical coverage in the original binary designs was 95.2%, in the randomized design 96.0%, and for the frozen bet 100% among these synthetic cases. Simulation is a check, not a proof of universal coverage. At G=2 pp the randomized test's exact chance of passing was 1.44%, 3.72%, 2.54% at the three sizes. At G=3.724 pp all were below 0.02%. All comparisons use fixed N. Do not treat successive table rows as interim looks. No family-wise claims are made about different methods, sizes or scenarios.

## How the tests work

Staged 3 and 4 follow the [earlier note](../../WORKLOAD_RESTART_CERTIFICATES.md). With one suffix use 2U−U² where U is the exact one-sided upper limit on the joint recovery event. With two use U directly. The optional structural correction is h(u)=u−4u³ after clipping u at 1/4. It requires the independent exact sampler.

**Exchangeability.** Draw a fresh reference and, if it fails, a separately generated block of siblings sharing a new prefix. The block includes the full draw conventionally called the original. Its position is exchangeable with the other endings, conditionally iid at the cut. The reference can come first because it is independent given T. These variants sometimes probe siblings even on an original success, unlike staged evaluation.

- Symmetric 3 uses two siblings. Their disagreement with a failed reference has twice the original one-suffix event rate. Apply U−U²/4 to its upper limit.
- Symmetric 4 uses three siblings. If K of the three fail, the original role is a failure with probability K/3. Only K=1 or 2 can contribute. Counting either gives a valid upper bound after multiplying by 2/3, but loses information if K=1 is common.
- **Randomized 4** was developed after reviewing the preceding results. Conditional on a reference failure, count K=2 always, K=1 with an independent fair coin and otherwise zero. The resulting event probability is exactly 1.5π. Scale its upper limit by 2/3 and apply h. This is a variance reduction for estimating π and does not eliminate the slack between π and G. The coin permits an exact binomial calculation. It must be independent and reproducibly seeded. With two siblings already observed, if both failed draw the third. If they disagree, heads already gives a hit. If both passed, tails already gives a miss. In the other cases draw the third. This is exploratory, although its standalone coverage follows analytically.

**Frozen moment bet.** For each of eight transcript cells (fresh reference failure bit, K), optimize a positive factor b and multiplier λ>0 for the target δ=0.02. Enforce E[b]+λ(G−δ)≤1 on all theorem types using degree-24 Bernstein coefficients, with rounded slopes and exact rational normalization. Optimize average log factor on a fixed synthetic template with a=0.99 and 2% uniform smoothing. The parameters were fixed before drawing evaluation counts, not fitted separately by scenario. This template favors the rare-disagreement family. By independence, product b divided by [1+λ(δ−G)]^N has expectation at most one. Markov inversion gives U=δ+(1−exp((sum log b−log 20)/N))/λ, clipped to [0,1]. The bet uses all four calls. [Coefficients](bet.csv)

## Why the original simultaneous boxes struggle

The proposed box of independent-coordinate confidence intervals discards covariance information. We built simultaneous Bonferroni binomial intervals for all required joint failure moments. The randomized shape menus use balanced allocations over the three or five shapes. Each moment pools one designated, valid leaf subset per eligible theorem. The audit uses oracle knowledge of the synthetic law solely to diagnose why a box fails. When the true vector lies inside the box, move toward a high-gain feasible constant-X population until reaching the box boundary. Such a mixture is itself feasible. If its gain exceeds 2 pp, **even an exact optimizer over that box could not certify**. Otherwise we make no inference about passage. This avoids thousands of unnecessary solver invocations.

At N=1,000 in the moderate case this argument alone ruled out a certificate in 94.0% of natural four-call boxes. In rare it ruled out 92.8%. Across the ten equally weighted scenarios it blocked 95.1% of the balanced all-shapes four-call boxes. Of 48 spot checks using the actual degree-8 solver, the median upper limit for six natural four-call moderate samples was 8.11 pp. These diagnostics concern the box construction, not all methods using the same moments. [Box diagnostics](boxes.csv) · [LP spot checks](box_lp.csv)

## Fundamental information limits

Under flat, the exact full population bound was zero. For a second population keep Q=0.5 but make X conditional on failure equal 0.64 with probability 0.45 and 0.84 otherwise. The latter has G=2.034 pp. Applying binary data processing to a putative certification decision with at most 5% false passes gives kl(power || 0.05) ≤ N KL(flat || challenger) when power exceeds 5%. At N=1,000 the resulting power ceilings are 30.5% staged, 44.3% after original failure with both suffix outcomes saved, and 71.3% even if the whole 3+1 block is always recorded. Using all four endings from one prefix has more information for these two populations, but this calculation does not certify adequacy of that design.

For A versus B, the ordinary 3+1 binary laws are identical. No valid method with that design can pass on A more than 5% of the time. Even allocating every problem to a fully observed four-sibling block gives a ceiling of 41.8% at N=1,000. A balanced mix of all five shapes has a ceiling of 18.7%. These are upper bounds, not achieved power. They apply to the specified binary observations. [Information limits](information.csv)

## Practical planning

For 80% power to establish two points, the largest tolerable π depends on design. These values follow exactly from the binomial lower tail.

| N | Staged 4 | Randomized 4 | Largest passing randomized count |
|---:|---:|---:|---:|
| 200 | 0.112% | 0.275% | 1 |
| 400 | 0.575% | 0.790% | 6 |
| 1,000 | 0.992% | 1.140% | 20 |

These thresholds use π, not G. The randomized procedure at N=1,000 requires π≤0.429% for a one-point margin, ≤2.001% for three and ≤3.697% for five. [Thresholds](thresholds.csv)

At a common expected audit budget of 1,650 full-draw equivalents with a suffix charged 0.5, exact two-point power in moderate was 43.3% staged 3, 69.7% staged 4, 74.1% symmetric 3 and 85.2% randomized 4. In small gain the corresponding numbers were 18.4%, 82.5%, 36.8% and 95.2%. N is set in advance from the known synthetic costs. These are expected costs, not hard stopping rules or measured hardware times. The four-call bet costs three full draws per theorem. [Cost comparison](equal_cost.csv) · [Randomized costs and power](thinning.csv)

**Recommendation.** Use the three-call symmetric method as a lower-cost baseline and randomized four calls as the next candidate for a small independent feasibility pilot. Measure π and actual prefill, decoding and verification costs. If π is substantially above 1.14%, 1,000 theorems will not provide 80% power at two points for that test. Do not assume the untuned moment box can rescue that setting. Prespecify the margin and benchmark sampling unit, and retain the full transcript on a separate diagnostic subset if investigating richer scores.

## Reproduction

From the project root with Python, NumPy and SciPy, run these scripts in order. They write only the corresponding synthetic reports and tables in this folder.

    python3 -B runs/finite_cert/study.py
    python3 -B runs/finite_cert/diagnostics.py
    python3 -B runs/finite_cert/thinning.py
    python3 -B runs/finite_cert/chart.py

The primary seed is 79193. Randomized thinning uses 79194. The simulation uses SciPy 1.18.1 and NumPy 2.5.4. The fixed transcript simulator works on 16 cells, not on generated proofs.
