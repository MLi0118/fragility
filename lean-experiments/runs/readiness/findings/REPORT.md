# Confirmation results for cost-aware restart

**Both studies reached the prespecified inconclusive stopping rule.** The primary Goedel audit did not establish that an oracle gains less than two percentage points over restart. Under the [frozen testing order](../DESIGN.md), the subsequent DeepSeek run is descriptive. Its count also crossed the limit. Neither outcome establishes that branching is better, or that the mathematical guarantee is incorrect.

![Cumulative hits by ordered draw](stopping.png)

## What was tested

The workload is uniform sampling with replacement from 1,888 screened Lean-Workbook fold 4 statements. Each draw used independent pseudorandom streams, a segmented BF16 sampler with fixed padding and batch size, an output horizon of 256, and guarded Lean verification at 50,000 heartbeats. The retry decision is made after an original failure. Compare one independent restart to the best informed choice between one restart and two endings of 128 tokens from the saved prefix. The oracle knows the conditional probabilities before choosing. It cannot see future draws. The margin is absolute solve probability across the workload, including easy successes and terminal failures. It excludes adaptive cut selection, repair prompts and wall-clock optimality.

## Ordered decisions

| Quantity | Goedel-Prover-V2-8B | DeepSeek-Prover-V2-7B |
|---|---:|---:|
| Decision at draw | 353 | 558 |
| Distinct statement IDs through that draw | 314 | 475 |
| Clean trials, 789 needed | 336 | 541 |
| Hits, stop at 17 | 17 | 17 |
| Originals passing Lean | 84 | 310 |
| First siblings passing Lean | 87 | 301 |
| Original live at 128 and known to fail at 256 | 265 (75.1%) | 225 (40.3%) |
| Original failed and a suffix passed | 19 | 14 |
| Of those, fresh reference also failed | 9 | 7 |
| Original passed and randomized audit hit | 7 | 8 |
| Unresolved required verdict charged as a hit | 1 | 2 |
| Total draws issued, including batch overrun | 360 | 564 |
| Full output allowances charged, 1,650 available | 700 | 999.5 |
| Actual generated tokens | 156,246 | 161,860 |
| Nonpadding prefill tokens | 536,894 | 747,018 |
| Timed groups, minutes | 42.7 | 60.7 |

The two last batches included seven and six extra draws respectively. All were charged and excluded from inference. Neither budget was exhausted. The 805 figure was a maximum. Resuming to 805 after the hit boundary would change the planned experiment. Group timings exclude initial digest checks and model loading.

An audit hit is a binary measurement. The first two outcome rows under original failures use known verdicts only. Whenever a failed original has a successful ending, the protocol requests a fresh reference. It can therefore identify confirmed suffix-only recoveries. In contrast, when all three endings fail it skips the fresh attempt. Fresh references were requested only 27 and 34 times through the respective decisions. Their success percentages cannot estimate the overall restart policy. The nine and seven observed exclusive recoveries all came from distinct IDs within each model. Across these two lists, 13 of 16 original failures and 13 of 16 failed references were truncated and unaccepted at the cap. This motivates a horizon stress test. It does not show they would have passed given more tokens.

## Verification and run integrity

The [recount](recount.json) agrees with both frozen ledgers on the stopping index, counts, charges and eligibility. All 2,200 nonabsorbed endpoint evaluations across issued calls ran under the resource-limited judge. All 673 successes were rechecked on a second worker. The first pass includes 5 and 97 Lean resource failures respectively, distinct from the three unknown verdicts. Resource failures occurred on 0 of 17 Goedel hits and 4 of 17 DeepSeek hits. Verifier limits are part of the target.

* Goedel draw 211 had an unresolved third ending after about 30 seconds. DeepSeek draw 490 had an unresolved first sibling after about 30 seconds.
* DeepSeek draw 521 had an unresolved original after 0.19 seconds. The console reported an internal Lean panic about an excessively large natural-number exponent in this group. That statement contains a large exponent tower. The saved worker record reports exit or timeout and does not independently attribute the panic.
* All three were charged conservatively. Even treating them as clean would leave 16 and 15 hits at the observed stops, with neither study having reached 789 clean trials. That sensitivity cannot reconstruct the unobserved rest of either schedule.

## Implications for the theorem

Write Q for fresh failure probability on a theorem and X for conditional failure given a prefix. The target is G = E[X(Q − X²)₊]. The exclusive recovery probability is π = E[QX(1 − X²)]. The [audited bound](../../branching/audit/AUDIT.md) gives G ≤ π − 4π³. Randomized sibling-first measurement has ideal hit rate 1.5π. Its calibration still controls false certification under the stated assumptions. The 81.62% lower power guarantee requires π ≤ 1.1% and ideal execution. That planning condition implies at most 1.65% ideal hits. Even excluding unknowns, the observed counts were 16/353 and 15/558. These are descriptive stopped fractions, with no fixed-sample inference implied.

**Why the hit count cannot settle optimality on its own.** Two possible workloads give exactly the same ideal hit probability. In the first, 34% of theorems have X equal to .8 with probability 5/8 and zero otherwise. The remainder always fail. This gives π=.0306 and G=0. In the second, every theorem has X=.2 with probability 3/16 and X=1 otherwise. This gives π=.0306 and G=.030375. Thus the same hit rate can correspond to zero gain or more than three points. These are analytic examples, not fitted explanations. Richer outcome histories can distinguish information discarded by the hit count.

**Supplementary stopping-aware calculation.** For context only, the model-wise one-sided 95% upper limits for G from the time of the 17th hit are approximately 4.51 points and 2.88 points. These are exploratory, with no simultaneous or new confirmatory claim. For a stop at draw t there were at most 16 ideal hits in the first t−1 draws under the conservative coupling. Observing a 17th hit this late or later has probability bounded by BinCDF(16,t−1,p), where p=1.5π. Invert at .05, divide by 1.5 and apply the monotone cubic bound. Equivalently the ideal time to 17 hits is negative binomial and charging unknowns as hits can only move that time earlier. Assign a trivial upper bound if the 17th hit is never observed before stopping. This avoids treating the stopping index as a fixed sample size.

## Paper decision

A paper claiming empirical certification at two points is unsupported. The stronger direction is to explain when a low-cost audit can resolve a decision and when it discards crucial information. Equal-leaf independence comparisons already appear in [Pemantle and Peres, Theorem 1 and the following remarks](https://arxiv.org/pdf/math/0404044#page=3). [Cost-aware Lean routing](https://arxiv.org/abs/2606.04883) is also established research. The distinct contribution to defend is the uniform amplification result and finite-budget analysis for a specified measurement class. The ceiling concerns that class and its worst-case power, separate from optimality of a deployed search policy.

The leading practical risk is significance and scope under [ICML's evaluation criteria](https://icml.cc/Conferences/2026/ReviewerInstructions). A compelling next study would collect complete paired blocks on a fresh diagnostic cohort, including fresh references when all endings fail. Compare the binary audit against a method using the full history at matched cost. Include an informative difference in either direction and test sensitivity to longer horizons, verifier limits and a second executable domain. Keep these stopped runs intact. Any new threshold, test or workload requires a separate design. No precise acceptance probability is supported.

## Reproduction

The source ledgers are [Goedel](../confirmation/goedel/result.json) and [DeepSeek](../confirmation/deepseek/result.json). The ordered tables use zero-based indices with a counted indicator. All draw numbers above are one-based. See [Goedel draws](goedel-draws.csv), [DeepSeek draws](deepseek-draws.csv), [Goedel accounting](goedel-summary.csv), [DeepSeek accounting](deepseek-summary.csv) and [secondary calculations](secondary.csv). The original readiness report and its launch status are historical snapshots.

From runs/readiness, these commands read existing groups and regenerate the analysis without sampling models. The secondary script requires NumPy, SciPy and Matplotlib.

    python3 -B review_study.py > findings/recount.json
    python3 -B findings/analyze.py
    ~/miniconda3/envs/ct/bin/python -B findings/secondary.py
