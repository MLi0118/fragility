# Can the full branching records certify restart?

**No two-point certificate follows from the methods tested here.** Richer outcome records do help on Goedel. The records also admit latent workloads with an oracle advantage exceeding two percentage points. This analysis leaves both [original stopping decisions](../findings/REPORT.md) unchanged. It used only CPU arithmetic and previously saved trials. No models or Lean workers ran.

### What improved

All entries below are upper bounds on **unconditional percentage points of additional solve probability**. Each uses the fixed cut at 128 and a 256-token output cap. The selector can choose one fresh attempt or two endings on the saved prefix. It knows the probabilities but cannot see future outcomes.

| Method | Goedel | DeepSeek |
|---|---:|---:|
| Previous exploratory 17th-hit inversion and cubic inequality | 4.510 | 2.877 |
| Same hit-only inversion with sharp gain projection | 4.484 | 2.869 |
| Use the labels on clean trials, score A | 3.622 | 4.050 |
| Use the labels on clean trials, score B | 4.372 | 2.836 |
| Allow the better of A and B with a two-score Bonferroni allocation | 3.917 | 3.003 |

These are separate per-model analyses. The last three rows are **retrospective design results**, at nominal one-sided 95% calibration for the indicated fixed procedure. I explored score weights on these data. Splitting the error budget covers a prespecified pair, not the broader search or comparisons across models. The hit-only row requires no learned weights. No new confirmatory claim is made. A bound of 3.622 points does not estimate the true advantage at 3.622 points. [Projection brackets](projection.csv) · [Derivation](THEORY.md)

One score rewards a third ending that succeeds when the fresh attempt also succeeds. That pattern occurred five times on Goedel, zero times on DeepSeek. It signals an opportunity for a chance win that restart can also deliver. The score also uses successful fresh references after the first two endings disagree. It trades a smaller upper bound for one outcome mix against a larger one for another. Score B penalizes a different path where the extra ending passes after a split and failed reference.

### How much is left in the data?

I reconstructed the full paths, their random coin branches, original prefix termination and all observed binary labels up to the frozen stops. I allowed all completions of the missing verdicts consistent with the saved paths and coins. That gives three tables for Goedel and 24 for DeepSeek. Skipped calls are integrated out. I excluded all 13 draws issued after the decisions.

| Ordered evidence | Goedel | DeepSeek |
|---|---:|---:|
| Counted draws | 353 | 558 |
| Resolved | 352 | 556 |
| Unresolved | 1 | 2 |
| Confirmed exclusive recoveries | 9 | 7 |
| Feasible likelihood-fit gains across imputations, pp | 0.94–1.05 | 0.84–1.80 |
| Worst support for a feasible gain ≥2 pp, relative to best pooled fit | ≥90% | ≥56% |

The fit values are gains of particular near-maximum-likelihood mixtures. They are sensitive to small changes in the distribution, and are neither identified endpoints nor confidence intervals. For each possible completed table I constructed **both** a zero-gain workload and a gain of at least two points on 1,888 equally weighted sites. The high-gain likelihood ratios compare to an upper bound on the best pooled likelihood. They are not posterior probabilities. The table likelihood discards identity, order within exchangeable path classes and token text. It is the ideal completed-path likelihood, with no model of how verifier failures occur. [Finite workloads](finite.csv) · [Profile diagnostics](profile.csv)

I also gave a candidate test an advantage it would never have in a real study. It gets to see the completed labels before choosing arbitrary fixed categorical weights on hits **and** clean draws. For every one of the 27 tables, an exact rational construction with 1,888 theorem sites still survives the final-table test at .05 with gain over two points. The smallest such witness is 3.011 points for Goedel and 2.005 points for DeepSeek. This is an obstruction for the conditional weighting family in the derivation. It is not a theorem about every possible statistical procedure. [Exact examples](allmarks.csv)

### The specific missing information

A full four-call design identifies six independent polynomial moments besides normalization. The adaptive audit identifies five, plus observed terminal rates. The missing moment is the probability that two independent fresh attempts both fail on the same theorem, E[Q²]. When the first three endings fail, the controller skips the fresh draw. The audit can therefore hide the precise advantage of restarting on a failed prefix.

A new analytic example gives two workloads with **identical pooled adaptive transcripts** and respective gains of **0 and 2.572 points**. Even infinite pooled data from this design cannot generally resolve the margin. The example is a structural illustration, separate from the fitted workloads. It can be scaled to 1,888 sites with the gap still 2.513 points. The construction also shows that no uniform constant factor below one can multiply the exclusive-success bound using only these pooled records in the rare-event limit.

The logs do have theorem IDs. I paired first and second occurrences of each repeated ID once, in draw order. Goedel gives 36 pairs with 19 double failures. DeepSeek gives 77 pairs with 29. On first occurrences where all three endings failed and B was skipped, the next independent original succeeded on **3 of 22** Goedel and **5 of 33** DeepSeek repeats. These small, stopped subsets are useful diagnostics. They do not give precise policy rates. Conservative stopping-safe per-model intervals for E[Q²] from the pairs alone are [0.139, 0.917] and [0.093, 0.660]. The intervals are not combined with the other procedures. [Repeated IDs](repeats.csv)

### Research decision

The most useful next design would draw a fresh reference on a randomized subset of triple-failure paths, with known, positive sampling probability. This supplies exactly the missing moment. The logs had 249 and 232 resolved triple failures, so a 20% design would have cost about 50 and 46 extra fresh calls in expectation on those paths. This is a cost illustration, not a power calculation. Such a design still cannot identify the oracle exactly for all workloads. A second diagnostic arm should add a fourth same-prefix ending or deeper replication to measure residual ambiguity.

For a paper I would lead with the information lost by adaptive measurement, the sharp projection, and the cost of restoring information. A defensible next CPU step is to optimize the allocation between missing references and deeper sibling blocks under a fixed budget, then freeze the method before fresh evaluation. Simply increasing the count of identical audits cannot cure population ambiguity. No additional sampling was launched.

See [the mathematical note](THEORY.md) and [reproduction instructions](README.md).
