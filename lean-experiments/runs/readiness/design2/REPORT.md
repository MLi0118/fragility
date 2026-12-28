# Can we afford a two-point restart certificate?

**A selective replay audit looks feasible for Goedel under the central fit. DeepSeek is more sensitive to the unknown workload.** The [original studies](../findings/REPORT.md) remain inconclusive. Everything below concerns CPU calculations for future tests. No GPU generations, Lean calls, additional theorem measurements or changes to the original protocol were made.

## Decision

I would develop the replay audit and run a small diagnostic study before committing to another large run. The practical candidates below provide some margin for verification problems. Each “unit” buys one 256-token fresh allowance or two 128-token continuations. They are allowances, without prefill, queueing, padding, verifier time or batch overrun. Draws are iid with replacement and include repeats.

| Planning model | Budget | Draws | Allowable flags | Replay cap per flag | Ideal power | At 0.025% unresolved | At 3/2,200 unresolved |
|---|---:|---:|---:|---:|---:|---:|---:|
| Goedel | 1,650 | 544 | 14 | 32 | 82.4% | 77.2% | 52.1% |
| Goedel | 1,850 | 634 | 17 | 32 | 86.2% | 81.5% | 57.4% |
| DeepSeek | 1,650 | 390 | 9 | 128 | 57.7% | 54.0% | 34.1% |
| DeepSeek | 3,000 | 663 | 18 | 128 | 80.6% | 76.4% | 52.0% |
| DeepSeek | 3,500 | 839 | 24 | 128 | 85.9% | 81.7% | 57.5% |

![Planning sensitivity](planning.png)

Each point uses 20,000 simulated studies with new random numbers after selection. For the two larger recommended plans at 0.025% unresolved, pointwise 95% Monte Carlo intervals are 81.0–82.1% and 81.1–82.2%. See [fresh simulations](holdout.csv). These intervals describe simulation noise only. The probability of unresolved status is modeled independently per requested verdict, charging a permanent flag on error. The earlier 3/2,200 fraction is pooled across both models and excludes absorbed calls. It is a stress scenario. Actual errors can be clustered, and the 0.025% scenario is an assumed improvement without empirical validation. The false-pass guarantee does not require iid missingness if the ideal verdicts exist and other draws are unaffected. The passage probabilities are per model. Two passes would be harder to obtain.

In the ideal central simulations the 80th percentiles of completion charge were 1,566 for the 544-draw plan and 2,942.5 for the 663-draw plan. These are achievable planning estimates for those choices, with sampling uncertainty. At a fixed N,j any schedule has a power ceiling. For 544 Goedel draws it is 82.14%. The simulation estimate 82.365% is within Monte Carlo noise of that limit.

## Why it works

The estimand is the unconditional increase in solve probability available to a perfect selector after an original failure. At a 128-token prefix it can select one fresh generation or two endings, with a total output cap of 256 for the retry. Let q and x be the fresh and conditional ending failure probabilities. Let p be the conditional chance only the endings solve and d the chance only restart solves. Their difference is q−x², so G=E[X(p−d)₊].

1. A short screen produces a flag with probability 2xp at that prefix. It uses at most four endings and one fresh comparison. Expected gate costs are 2.44 and 2.27. Under the central fits, only 6.04% and 3.51% of gates flag for Goedel and DeepSeek respectively.
2. A flag starts one point ahead. Compare a fresh attempt to two endings at the same saved prefix. A win by the endings increases the lead. A win by restart decreases it. Ties leave the lead alone. A lead of zero clears the flag. Skip the second ending when the first solves.
3. Measure all gates first. Work on the smallest positive lead, breaking ties by original draw order. Stop when at most j flags remain. Exhausting a per-flag cap retains the flag. An unresolved verdict permanently retains it. Stop inconclusively if the study can no longer pass or the next required call would exceed the budget.

The hypothetical probability of a flag that **never** clears is exactly 2G. A finite run can only overcount those permanent flags. Thus the chance of a false certificate under G≥.02 is bounded by BinCDF(j,N,.04), regardless of replay scheduling. Each displayed plan is below .05. The [mathematical note](THEORY.md) gives the gate, proof, matching order lower bounds, calibration and budget optimization. Reusing a prefix for repeated measurement changes no action available to the deployment oracle.

## What is optimal?

* **Uniform approximation.** To construct one binary measurement with normalized mean between G and G+ε on every workload, a fixed positive amplification factor requires order 1/ε worst-case expected compute and order 1/ε² maximum compute. Replay attains both orders. The proof covers prefix reuse and adaptive sampling. It is a per-measurement result. It does not establish minimax complexity of all possible confidence procedures.
* **Fixed serial plan.** Across 165 choices of screen, lead and time caps, we optimized sample size and integer threshold under the exact joint cost and label law. The least budgets attaining 80% under the central laws were 1,618 Goedel units (K=4,L=32,N=544,j=14) and 3,298.5 DeepSeek units (K=2,L=96,N=839,j=24). These are numerical optima within this menu through 4,000 units. [Goedel grid](goedel-0.csv) · [DeepSeek grid](deepseek-0.csv)
* **Cross-draw allocation.** A Bellman equation characterizes the best schedule for a specified planning law. We simulated a simpler priority rule. No claim of a globally optimal finite policy is warranted. At 1,650 Goedel units, the best serial power was 80.9%, compared to 1.0% in the no-replay subset. At 3,000 DeepSeek units the corresponding figures were 76.3% and 22.8%. The deferred queue in the table improves the practical tradeoff. Using the original 805-draw schedule the ideal uncapped pass chances are only 0.009% and 15.0% under these central fits.

## Why adding fresh references alone is insufficient for Goedel

I constructed explicit null populations of 1,888 equally weighted sites with G≥.02 whose pooled block laws are close to the central planning laws. A binary information inequality then gives these **necessary** budgets at 80% power and 5% size for tests observing every complete block. They apply even to optimal statistics of these blocks.

| Same-prefix endings plus one fresh verdict | Goedel minimum complete-block charge | DeepSeek minimum complete-block charge |
|---|---:|---:|
| 3 + 1 | 14,316 | 2,115 |
| 4 + 1 | 6,146 | 1,515.5 |
| 6 + 1 | 4,279.5 | 1,183.5 |
| 8 + 1 | 4,092 | 1,039.5 |

The Goedel 3+1 divergence is at most 0.00039958 per started block, so at least 4,772 starts are necessary. Randomly adding the missing fresh reference after triple failures still observes a subset of those four outcomes. It cannot meet the goal for that fit at 1,650 units even if each started block cost only one. The same argument is weaker on DeepSeek. In particular it leaves open the possibility that another test is cheaper there. These limits concern iid pooled binary blocks, including the original terminal tag. Theorem identity, token features, a terminal tag on the fresh reference, or more replications can change the comparison. [Finite alternatives](bounds.csv) · [Parameters](shallow.json)

## How much to trust the fits

The central inputs are the earlier resolved-only mixtures from [the oracle profiling analysis](../oracle/REPORT.md). Goedel has G=1.053 points and π=3.019 points. DeepSeek has G=0.986 and π=1.755. These are plausible examples. Weakly identified latent mixtures imply that simulation uncertainty substantially understates real uncertainty.

I varied the fits across every admissible completion of the original missing verdicts and tested the queue without an individual depth cap, still subject to the hard study budget. Across the central and imputed likelihood fits, ideal passage ranged from 81.8 to 89.6% for Goedel (544 draws, B=1,650) and 13.6 to 87.3% for DeepSeek (663 draws, B=3,000). One DeepSeek fit has G=1.803 points. At 663 draws its small distance from the margin limits power even with unlimited replays. These ranges are sensitivity checks across selected fits, not confidence sets. Separate finite null scenarios were also simulated. The mathematical guarantee controls size. [Goedel stress tests](stress-goedel.csv) · [DeepSeek stress tests](stress-deepseek.csv)

## Paper direction and next experiment

The strongest result is a selective measurement of oracle gain with matching cost orders and an example of a large information gap for shallow experiments. The random walk itself uses classical hitting probabilities. Relevant predecessors include [Holtz, Nazarov and Peres on simulating Bernoulli functions](https://arxiv.org/abs/0808.1936) and [Giles and Goda on estimating the value of information by multilevel Monte Carlo](https://arxiv.org/abs/1708.05531). A general originality claim needs a dedicated comparison to approximate Bernoulli factories and nested simulation. I would compare with a signed multilevel estimator and its finite-sample calibration before pitching broad statistical optimality.

The next pilot should exercise the actual controller on independent development draws, log costs by call type and batch, measure gate frequency and the clearance survival curve, and replay unresolved verdicts on identical saved endpoints to separate persistent failures from transient ones. A small pilot alone cannot validate an error probability of 0.025%. Even zero errors require 11,982 independent verdicts to reach that one-sided 95% binomial upper limit. Use substantial offline verifier reliability checks before assuming that rate. Preserve the target checker and account conservatively for disagreements. Plan a separate diagnostic arm with some full references and repeated prefixes to test the fitted law. Freeze one plan, its precision target, error handling, independent randomness and testing order before new confirmation. Make the matched-budget comparison on real data and test at least one more horizon or domain. None of these future runs has been launched.

[Reproduction commands](README.md)
