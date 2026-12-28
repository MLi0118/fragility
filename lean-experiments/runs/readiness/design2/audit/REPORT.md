# Priority 3 decision

**Keep the conditional certificate. Revise the novelty claim and the launch plan.** The replay proof and single-measurement rates survived a separate derivation. The earlier power figures replicate under the stipulated mixtures, but they are not robust to plausible changes in prefix quality. All new work used CPU calculations. No new model generations or Lean calls were made.

- [Independent proof and counterexamples](AUDIT.md)
- [Study-level cost separation](COMPLEXITY.md)
- [Literature and ICML assessment](PRIOR_ART.md)
- [Reproducibility](README.md)

## A verified separation in forecasting power

Three explicit synthetic populations each contain 1,888 equally weighted sites. P is a rounded version of the central Goedel planning fit. Q and R come from searching nearby distributions with the same gain and exclusive-success rate to numerical precision. In all three the oracle gains **1.05238 percentage points** and the doubling gate flags **6.03849%** of draws, up to rounding. The actual differences in G and π across these examples are below 10⁻⁹ in probability. All three have conditionally independent calls and consistent q. No sampling-error explanation is needed for the gap.

| Quantity | P | Q | R |
|---|---:|---:|---:|
| Old pooled likelihood relative to P on resolved Goedel records | 1 | 0.951 | 0.795 |
| Upper bound on total variation of old ideal stopped experiment vs P | 0 | 0.032 | 0.132 |
| Fraction of all draws still flagged after 32 comparisons | 2.1071% | 2.7397% | 3.4966% |
| Power with N=544, j=14, 32-step cap, B=1,650 | **≥80.67%** | **≤47.43%** | **≤14.42%** |

The lower bound is for the stated smallest-lead queue. The upper bounds apply even with unlimited total budget to every schedule using these same clearance, depth and count requirements. These are synthetic power bounds, not estimates that a particular world is true. The original Goedel and DeepSeek decisions remain inconclusive. [Finite witnesses](pair.json) · [Integer proof checker](prove.py) · [Results](proof.log)

### Why the old study cannot tell P and Q apart reliably

The population data law here is the ideal pooled sibling-first experiment from [Priority 1](../../oracle/THEORY.md). Include the original termination tag. Exclude theorem IDs, token content, other metadata and missingness. For a fair independent placement of the coin and exchangeable ending orientations, finer routes within each pooled cell have parameter-free probabilities. Let p and q be the nine cell probabilities in worlds P and Q. Each continuation of the old study adds KL(p||q)≤0.000005131. Under P the expected waiting time until the seventeenth ideal hit is 17/(1.5π). Chain rule, or summation of conditional divergences before each issue, gives total KL at most that expectation times the one-draw divergence. Stopping earlier as a function of the same histories cannot increase it. Pinsker gives a total variation bound below .032. Thus **any** classifier given an equal-prior choice between P and Q has accuracy below 51.6% from the ideal pooled history. This does not constrain a diagnostic that uses the omitted information or runs deeper replays.

An immediate consequence concerns an honest forecast. If a procedure based on those records gives a 95% lower confidence bound on the future power of the same queue uniformly over P and Q, the chance it reports a value above 47.5% under P is at most .05+.032=.082. The actual power under P is over 80%. This is a decision-level consequence of weak identification. The observed likelihood ratios use only the original resolved outcomes and are descriptive. The total variation argument is for ideal complete histories, independent of those ratios.

### Why prospective power separates

For each (x,q) enumerate all trinomial comparison words by counts. An ordered word of length 33 with i positive and j negative steps contributes a strict-survival fraction (i−j)₊/33 by the ballot identity. Weight by 2x. This accounts for the initial positive step supplied by the gate and the next 32 comparisons. With unlimited compute each job surviving the depth limit is a mandatory flag. Its iid count supplies the upper power bounds by the binomial CDF. The proof checker rounds the rate down before taking a rational CDF.

For P imagine a simpler job processor that pauses each walk when it reaches lead 4, times out at 32 steps or clears. Compute the joint law of charges and surviving flags. If processing every job this way costs at most B and leaves ≤14 flags, the smallest-lead queue also passes within B. Until it has cleared enough jobs or all remaining active jobs have reached lead 4, it never needs to process a job already at 4. Thus all the work needed on this sufficient event fits. This argument uses the same random tapes and immediate stopping on achieving the target.

The calculation enumerates the initial screen and propagates nonnegative probability mass down the capped walks, flooring at scale 10²². It then convolves 544 independent joint laws dropping terms above 14 flags or 3,300 half-units. Fixed-point scale 2³¹ gives a lower bound after each row. The total convolution inputs have mass at most one in scaled units, so no intermediate sum exceeds 2⁶². The final lower bound is 108276137 / 134217728. On the same rounded P the earlier full 3+1 null implies at least 4,771 complete blocks, or 14,313 full units, for any size-.05, 80%-power pooled complete-block test. The earlier 14,316 figure concerns the unrounded fit. Skipped calls change the conversion to compute.

## Other checks and implications

An independent simulation reproduced all 15 shortlisted scenarios. It used 12,000 new studies per scenario and a separate multinomial and geometric implementation. The largest discrepancy was 1.82 combined standard errors. At 1,650 Goedel units and 3,000 DeepSeek units the central error-free estimates were 82.19% and 80.70%. With the earlier pooled unresolved-verdict fraction modeled as iid, the corresponding rates were 51.93% and 52.32%. [Replication table](replication.csv)

The broader search [for Goedel](goedel-adverse.csv) and [for DeepSeek](deepseek-adverse.csv) is exploratory. It uses the continuous planning mixtures before integer rounding. The latent weights were selected to stress the depth limit subject to fixed G, fixed π and tolerances on each old cell probability. A tolerance of .025 means .025 times the nominal reference binomial standard error for that cell. It is a search scale, not a confidence set. The Q-like Goedel example gave 35.26% simulated power and the R-like example 5.25%. At exactly zero numerical tolerance the search recovered the original predictions. No claim is made that the positive-tolerance examples match the old distribution exactly. Other DeepSeek fits already imply low power when the true gain is near the margin.

**The independence requirement is material.** An explicit example with the right joint distribution within each individual replay, but dependence between successive replays on a job, makes false certification at least 65.9% at B=1,650. The [audit](AUDIT.md) describes the example and the stream tests it motivates. It does not diagnose the earlier sampler.

**The near-term decision is to defer another large run.** The next diagnostic should measure both the screen incidence and the distribution of times to first clearance on independently sampled flags. Record at least the survival fractions through 4, 8, 16, 32, 64 and 128 comparisons where feasible. Use censoring labels and do not silently drop expensive jobs. Include verifier errors, actual wall time, a fresh block arm and tests for conditional serial dependence. For the Goedel 544/14 rule, solve BinCDF(14,544,h)=.80. This gives h≈.021521. At the fitted gate rate .060385, **at least 64.36% of flags must clear by 32** for 80% power to be possible, even with unlimited total cost and no errors. The required rate changes when gate incidence changes. A pilot cannot certify readiness just because a noisy point estimate crosses this boundary.

Existing flags from an earlier gate can inform development only if their saved prefixes and stream lineage can be reconstructed. The conditional proportionality of the two gates gives the same ideal flagged-prefix distribution, but stopping, unresolved labels and the small number of flags require care. Preserve disjoint fresh confirmation and precommit the reporting family. Also compare signed multilevel corrections with the positive count rule before deciding how many new model calls to buy.

## Paper recommendation

Lead with the verified failure of shallow power forecasting and the gap between individual clearance and estimating clearance rates. The sign-reversed walk has a direct precedent in [Nacu and Peres, Proposition 24](https://arxiv.org/pdf/math/0309222#page=20). The general multilevel rate also has [a standard antecedent](https://people.maths.ox.ac.uk/~gilesm/talks/UNSW_23.pdf#page=32). The contribution that merits further work is the connection between those techniques, hard budgets and a decision about the best action at a saved model state. Outside mathematical review and real replay data remain outstanding.
