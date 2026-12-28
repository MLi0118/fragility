# Priority 4 • Can a multilevel audit beat replay counting?

**Sometimes, by a small margin.** A two-level test that follows up a subset of flagged jobs gains up to 2.12 percentage points of simulated certification power against separately tuned randomized replay counting in the ten main comparisons. The independent multilevel estimator with the stronger worst-case rate lost every comparison at these budgets. Under conservative handling of unresolved verdicts, counting can win by over 25 points. Keep counting as the operational baseline.

This is a CPU study using fitted and synthetic populations. The [original Goedel and DeepSeek studies](../../findings/REPORT.md) remain inconclusive. No new model completions or verifier verdicts were collected. Power is the probability that an entire prospective study certifies a true gain below two points. A gain in power does not improve solve accuracy.

[Derivations](THEORY.md) · [Reproduction](README.md) · [Comparison data](comparison.csv) · [Chart PDF](power.pdf)

## What we can guarantee

After failure, compare one fresh 256-token restart to the better of that restart or two independent 128-token endings at the saved midpoint, with an oracle knowing the probabilities. The target is the absolute gain across the full theorem workload. The null is that the gain is at least .02. A single prespecified test has false-certification probability at most .05 under the assumptions in [the proofs](THEORY.md). It cannot establish global optimality of restart.

* **Selective audit.** Screen every sampled draw. Based only on the survivor count and a prespecified random ticket, choose how many survivors to inspect and how many clearances to require. Take a prefix in original draw order, then prioritize low leads inside it. The proof bounds the whole composite null with finite linear constraints. As an illustration, [plan 4](plan4.json) at 722 draws, 20 survivors and ticket 20,000,000 already passes. With 25 survivors the same ticket requires 3 clearances among the first 13. Selecting the easiest 13 instead invalidates the proof.
* **Calibration.** The largest exact rational upper bound over 12 primary and shared tables is below 4.999001%. For the enlarged experiment with two nested indicators and no charge for completion, the gap between the upper bound and a numerical lower estimate is below 0.0036 percentage points for each. Physical replay under a hard budget can be more conservative. Do not apply multiple plans to one confirmation sample and choose the winner.
* **Ceiling.** In that enlarged experiment full information reduces to a randomized binomial test. This extends the earlier fixed-count ceiling to the selective class. At 544 draws in P, the ideal permanent-flag ceiling is 82.30%, close to 82.25% simulated power. At 722 draws in the DeepSeek fit the ceiling is 94.66%, leaving more room above 82.91%. This is a bound at fixed sample size for tests valid on the enlarged class. [Values](ceiling.csv)
* **Independent levels.** A separate base sample estimates screen incidence. Independent cohorts estimate how many flags disappear between successively deeper limits. A binomial tail combined with nonnegative multiplicative evidence controls finite-sample error. The earlier [asymptotic cost separation](../audit/COMPLEXITY.md) uses a different test. Its uniform sufficient cost scales as the inverse squared gap times a squared log, versus a cubic cost for the specified class requiring individual clearances. It predicts no crossover at the present budgets.

## Controlled comparison

![Power and pointwise uncertainty](power.png)

Each budget buys full-generation equivalents, with half a unit per additional ending. The primary comparison gives each method its own sample size and randomization, no binding per-flag depth limit beyond total budget, and separate tuning and evaluation simulations. The counting method uses the same doubling gate and smallest-lead schedule on all flags. Its binomial cutoff uses exactly .05 in the ideal boundary experiment via an independent random decision on the boundary count. For the selective method we trained on prospective cost-limited clearance outcomes, froze the table and verified it independently. We did not exhaust all possible policies or continuous parameters. The workloads and budgets are selected stress cases.

| Synthetic workload | Budget | Counting | Selective | Difference in pp, pointwise 95% MC interval | Independent levels |
|---|---:|---:|---:|---:|---:|
| Goedel P | 1,650 | 81.77% | 82.25% | +0.48 [−0.12, 1.08] | 77.21% |
| Goedel Q | 1,650 | 48.50% | 49.64% | +1.14 [0.35, 1.93] | 28.26% |
| Goedel R | 1,650 | 28.09% | 28.00% | −0.09 [−0.80, 0.62] | 11.94% |
| Goedel Q | 3,000 | 71.49% | 72.41% | +0.92 [0.23, 1.62] | 48.33% |
| Goedel R | 3,000 | 44.64% | 45.29% | +0.65 [−0.14, 1.43] | 20.16% |
| Goedel R | 5,000 | 63.66% | 65.16% | +1.50 [0.75, 2.26] | 32.08% |
| DeepSeek fit | 1,650 | 58.81% | 60.31% | +1.50 [0.72, 2.27] | 29.29% |
| DeepSeek fit | 3,000 | 81.24% | 82.91% | +1.67 [1.07, 2.27] | 52.03% |
| Tie stress | 3,000 | 40.45% | 40.25% | −0.19 [−0.97, 0.58] | 17.97% |
| Tie stress | 5,000 | 56.72% | 58.84% | +2.12 [1.35, 2.89] | 31.25% |

Each main entry uses 30,000 held-out simulated studies per method and setting, integrating over final decision tickets. Intervals use 1.96 times the estimated independent Monte Carlo standard error of the difference, conditional on the tuned plans and workloads. They omit fitting uncertainty and multiplicity. Six of ten exclude zero pointwise, five with a normal Bonferroni correction for ten comparisons. Independent levels and one antithetic control use 12,000 simulations each. Antithetic power ranges from 3.93% to 17.33%. That implementation randomizes the base to binary and uses a conservative product inequality. More efficient variants could change this result. Independent-level costs are volatile. In R at 1,650 the selected independent design overruns 38.1% of the time.

P is a rounded central Goedel fit. Q and R are [challenging 1,888-site alternatives](../audit/REPORT.md) with nearly the same pooled shallow observations, 1.05238 points of true gain and 6.03849% initial flags. The DeepSeek central gain is 0.98636 points. Tie stress has a gain of 1 point, with conditional failure probabilities 0, 1/4 and 1/2, middle weight .64/3 and remaining mass split equally. Ties arise at 1/2. These laws are planning examples, with no posterior probability attached.

### What accounts for the gain?

In a [paired ablation](ablation.csv) the same sample size, screen, training data and LP calibration were retained and only the option to audit a strict subset was removed. In the DeepSeek fit at 1,650 that option adds 9.24 points at 513 draws. The primary comparison shrinks this to 1.50 points when counting chooses 358 draws. At 3,000 the corresponding differences are 1.85 and 1.67 points. In P at 1,650 the paired change is under 0.01 point. A large gain against a poor choice of sample size would be misleading.

### What if we cannot tell the workloads apart?

In [a separate comparison](shared.csv) each method uses **one plan per budget** tuned on the equal mixture of P, Q and R, with 30,000 held-out studies per cell. The two-level screen stops at lead 3 or 8 comparisons. Results depend on the choice of mixture, with substantial opportunity cost in P at the smaller budget.

| Budget | Draws, selective / count | P, selective / count | Q, selective / count | R, selective / count |
|---|---:|---:|---:|---:|
| 1,650 | 390 / 390 | 69.20 / 69.34% | 48.91 / 49.02% | 25.79 / 22.98% |
| 3,000 | 722 / 604 | 90.13 / 85.97% | 72.58 / 70.97% | 42.07 / 40.75% |

At 3,000 the shared test gains 2.36 points on average across this mixture. The 48-point spread in its own power is the larger issue. At the alternative DeepSeek fit with 1.803 points of gain, transferring plan 4 gives only 13.27% power versus 13.32% counting. Neither method ensures 80% at every true gain below the boundary.

### Unresolved verdicts can dominate the decision

[Separate stress tests](stress.csv) use 30,000 simulations per cell with the same randomized counting controls as the main study. We injected independent missing verdicts per call. The 3/2,200 rate is a historical pooled stress value, with no evidence establishing that real missingness is iid. Conservative selective inference requires enough evidence to pass at every possible true screen count. The iid variant treats an unknown job as permanently flagged and requires iid observed tapes across jobs. Counting tolerates arbitrary censoring if other streams stay intact.

| Workload and budget | Unknown per verdict | Selective, conservative | Selective, iid | Counting |
|---|---:|---:|---:|---:|
| P, 1,650 | 0.025% | 72.84% | 77.47% | 77.08% |
| P, 1,650 | 3/2,200 | 39.54% | 52.19% | 52.49% |
| DeepSeek, 3,000 | 0.025% | 68.24% | 78.02% | 76.28% |
| DeepSeek, 3,000 | 3/2,200 | 26.07% | 54.52% | 52.29% |

The conservative implementation is a sufficient rule. Better handling of censored data may close part of the loss. A valid test can fail to deliver a useful result when verification is unreliable.

### Checks

The [independent simulator](independent.py) samples joint gate cost and prefix categories, permutes actual flags, draws an explicit ticket and processes the minimum lead one step at a time. In 5,000 studies per plan versus a separate 20,000-study run, the largest difference was 2.80 estimated combined standard errors in Q at 3,000. A further 50,000 independent studies gave 72.84%, between the main 72.41% and the earlier 73.63%. During development I fixed array indexing and cost accumulation in checks and preserved the association between screening cost and prefix type. Final numerical checks use the corrected versions. In a boundary workload with 16% of draws at x=q=.5 and the rest x=q=1, the selective test passed 4.90% and counting 5.07% of 60,000 studies. The latter is consistent with binomial simulation noise. Size control follows from the proofs. A tie-rich boundary gave 0.46% and 0.18%, showing conservatism under cost truncation.

## Where to spend real compute

The [inventory](inventory.csv) found 16 resolved hits among 353 Goedel draws and 15 among 558 DeepSeek draws. Four and three respectively had another draw with the same prompt. None had another counted draw with that prompt and a matching 128-token prefix among saved completions. Existing siblings helped select the flags. Reusing them as fresh replay measurements creates bias.

**First run a diagnostic, separate from any new confirmation.** If the 16 Goedel prefixes can be faithfully reconstructed, collect 16 independent fresh attempts and 32 independent endings per prefix, even after an early clearance. That costs 512 additional full allowances before overhead. Use disjoint stream keys and record serial order, reproducibility across batch schedules, every unknown, charged tokens, wall time, and first clearances through 4, 8 and 16. Extend a randomly preselected subset to 32, 64 and 128 to learn the tail. Audit verification failures and conditional sampler independence before choosing the handling of unknowns. Collect new screens as needed to measure screen incidence and address selection. No GPU device was exposed here.

Why this size? In a simple [planning diagnostic](diagnostic.csv), conditional on an iid ideal flagged prefix, the numbers of fresh and ending failures at depth t have a mixture of independent binomial laws of sizes t and 2t, with mixing weights proportional to the gate probability. Compute likelihood ratios of P against Q and P against R from these counts. Favor P only if both ratios reach 20. Under either named alternative the probability of favoring P is at most .05 by Markov. Under P the failure chance is at most the sum of the two single-flag Hellinger affinities raised separately to the number of flags and multiplied by √20, by Markov on square root likelihood ratios. With 16 flags, simulation gives 63.6% probability of favoring P at depth 8, 90.6% at 16 and 96.9% at 24, using 25,000 hypothetical studies each. The affinity bound suffices for at least 80% at depth 24. These are three simple distributions selected using past information. Historical stopped flags with missing verdicts may violate the ideal model. This exercise motivates data collection only. It cannot validate the true mixture, guarantee prospective power, or supply a confirmatory certificate.

## ICML assessment

**Promising as a theory-led paper, still high risk as a submission today.** The interesting question is how much computation it takes to certify the value of a state-dependent action when shallow observations can conceal the cost of that certification. Combine the earlier indistinguishability result, the restricted cubic lower bound and the selective audit with an independently verified finite-sample guarantee. The new power ceiling explains why savings must come from how observations are purchased. A performance story based solely on one or two power points would be weak.

Position the novelty narrowly. [Boese, Young and Stamey](https://www.sciencedirect.com/science/article/abs/pii/S0167947305001866) already study double sampling with false positives. [Giles and Goda](https://arxiv.org/abs/1708.05531) develop multilevel corrections for the value of information. [Sarkar and Baichoo](https://arxiv.org/abs/2609.40190) study certification costs for test-time scaling curves in a recent preprint. See the [previous literature audit](../audit/PRIOR_ART.md) for the walk antecedents. The candidate contribution is the combination of a particular oracle target, intervention at saved prefixes, cost and censoring, a verified separation and a computable composite-null test. No first-in-literature claim is established.

The next evidence most likely to affect an [ICML review](https://icml.cc/Conferences/2026/ReviewerInstructions) is a held-out comparison on actual replay traces from both models, with realistic charging, a fixed-block baseline, retuned counting, selective follow-up, and a stronger nonbinary multilevel control. Predeclare endpoints and the testing family for any subsequent confirmatory run. Obtain independent mathematical review. There is no calibrated way to convert the simulation power into an acceptance probability.
