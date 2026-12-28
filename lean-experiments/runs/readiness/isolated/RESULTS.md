# Isolated verification and expanded restart certificates

**Run status** — All five frozen samples complete. 13,920 independent scheduled draws with replacement, 13,780,210 generated tokens and 69,636.25 output equivalents. No study exceeded its cap. This file is the run record. [Proof checks](GUARANTEES.md) · [Reproduction](README.md) · [Chart](bounds.png)

## Main finding

In the independent DeepSeek-Prover-V2-7B follow-up on the 242 eligible miniF2F test statements, the expanded oracle's advantage over always restarting lies between **0.58 and 1.83 percentage points** with at least 95% simultaneous coverage in that follow-up, conditional on the measurement assumptions. Restart is strictly suboptimal within this action class and within the two-point margin. An implementable selector may capture less than the oracle. Even the lower endpoint does not guarantee an achievable improvement for a learned selector.

One draw starts with a capped 256-token proof. After failure both methods get one additional allowance of 256 tokens. The oracle knows conditional success probabilities and chooses a fresh proof or two independent endings from token 128. The expanded choice also permits one 192-token ending after token 64, with unused budget expiring. Replays are offline measurements. The gain averages over all original draws, including successes. All bounds in this log are absolute percentage points. No conclusion about arbitrary restarts, search, alternative verifiers or accuracy on unseen theorems follows.

## First study

[Plan](PLAN.md) · [Frozen bindings](freeze.json) · [Exact cutoffs](cut.log) · [Ledger and sampler audit](recheck.log)

The same two models ran on the same two workloads. Each cell below gives a one-sided upper limit. The first number uses the frozen simultaneous 95% family of eight tests. The number in parentheses is the individual 95% limit. Error allocation was .025 for DeepSeek miniF2F expanded and 1/280 for each of the other seven.

| Model / workload | Draws / distinct | Midpoint | Expanded | Expanded test price / maximum passing |
|---|---:|---:|---:|---:|
| [DeepSeek / miniF2F](dm-results.json) | 3,840 / 242 | **1.49** (1.39) | 2.34 (2.28) | 1,385 / 1,169 |
| [DeepSeek / Lean-Workbook](dw-results.json) | 1,440 / 1,036 | **1.75** (1.52) | 2.72 (2.26) | 460 / 308 |
| [Goedel / miniF2F](gm-results.json) | 1,440 / 241 | **1.88** (1.65) | 2.63 (2.18) | 440 / 308 |
| [Goedel / Lean-Workbook](gw-results.json) | 2,400 / 1,368 | 2.57 (2.41) | 3.59 (3.28) | 1,240 / 608 |

Three midpoint decisions passed. All four expanded decisions were inconclusive at two points, including the targeted DeepSeek result. These results stand unchanged. Inconclusive tests provide no evidence by themselves that gain exceeds the margin.

The [auxiliary lower tests](AUXILIARY.md) were locked after generation started, before any reference or replay observations. They excluded the first 240 DeepSeek miniF2F draws. The lower bounds use an independent error allocation, 1/160 per endpoint, forming a separate 95% family. See [exact lower results for DeepSeek miniF2F](dm-lower.json), [DeepSeek Workbook](dw-lower.json), [Goedel miniF2F](gm-lower.json), [Goedel Workbook](gw-lower.json).

| Model / workload | Midpoint lower | Expanded lower | Additional joint midpoint range | Additional joint expanded range |
|---|---:|---:|---:|---:|
| DeepSeek / miniF2F | 0 | 0 | 0–1.51 | 0–2.39 |
| DeepSeek / Workbook | 0.15 | 0.07 | 0.13–1.81 | 0.02–2.82 |
| Goedel / miniF2F | 0.29 | 0.26 | 0.26–1.94 | 0.23–2.73 |
| Goedel / Workbook | 0.80 | 0.87 | 0.77–2.61 | 0.83–3.68 |

The last two columns are an [additional analysis](intervals.log) using half each original error allocation to cover all 16 limits together at 95% by union bound. It was specified after data collection. The two separately frozen 95% families jointly guarantee at least 90% by union bound. Different lower estimators need not preserve the order of the two nested action spaces. The expanded oracle can always choose a midpoint action.

## Why the follow-up was needed

In the original 3,840 DeepSeek miniF2F draws, two statements accounted for 28 of 34 draws with unresolved verdicts, 613 of 629 unresolved nonabsorbed endpoint occurrences, and 434 of 1,385 price units. The same two statements also had unresolved isolated calls in older data. The failure concentration allowed a cheaper way of handling the uncertainty. The [sharp per-theorem ceiling](GUARANTEES.md) limits any one statement's expanded gain to 15.8954 points. For two equally weighted statements out of 242 the maximum total contribution is **0.1314 points**. Treating them this way on the original data gives a [retrospective sensitivity value](matched.log) of 1.79. That calculation used the data that suggested the partition.

I therefore fixed a new sample before generating any follow-up output. The 240 sampled statements exclude amc12a_2008_p25 and amc12a_2020_p4. Both remain in the target with their original weights. Every one of the other 240 appeared in the new sample. The theorem ceiling protects the two omitted statements regardless of the disposition of their proofs. The new run used fresh streams, a new schedule and tickets, with **no recycled judgments**. The eight-replay table was reused as fixed, while the sixteen-replay table was trained on earlier DeepSeek miniF2F counts. The follow-up was chosen in response to the initial failure. Its sampling is independent conditional on this design. It does not replicate on a new benchmark or validate a general choice of exclusions.

[Follow-up protocol](STRATA.md) · [Local lock](strata-lock.json) · [Primary results](sd-results.json) · [Independent reconstruction](sd-audit.log) · [Exact threshold tails](sd-direct.log)

| Depth | Output equivalents | Price / cutoff | Two-point null tail upper bound | Upper limit |
|---|---:|---:|---:|---:|
| 8 | 19,149.5 | 1,301 / 1,366 | .002870 | 1.92 |
| 16 | 23,747.5 | 1,259 / 1,394 | .001144 | **1.83** |

The depths share the first eight indexed probes, screens and rounding tickets. The cost at depth eight is the implied cost of truncating the run. Do not add the two costs. The separate 95% follow-up family allocates .025 to the sixteen-replay upper test, .0125 to eight, and .0125 to a common lower test using sixteen. The latter yields **0.58**. The exact worst-case tail for 1.83 was .023838, versus .028229 for 1.82. The lower test evaluates independent held-out outcomes of a probe-informed choice, then averages over assignments conditional on counts. It lower-bounds the value of knowing the probabilities. The two upper limits differ in both depth and error allocation.

## Controls and ablations

**Scoring.** The exact optimization gap for the depth-eight historical objective is below 2.57 × 10⁻⁹. The new score decreased the observed mean expanded upper proxy in each of the four initial cells, by 0.049, 0.109, 0.069 and 0.055 points in table order. Individual paired 95% bootstrap intervals all included zero. An exploratory equally weighted average across the four cells decreased 0.071 points, paired stratified bootstrap interval for new minus closed of −0.130 to −0.012. This is an estimator contrast, distinct from the policy gain. On Goedel Workbook the realized ticket price actually rose from 1,227 to 1,240. The first DeepSeek miniF2F run saved 0.225 proxy points by using feasible missing outcomes versus charging every uncertain draw the maximum. [Matched analysis](matched.log) · [Detailed score controls](dm-controls.json)

**Depth and rounding.** In the [follow-up](sd-controls.json) fitted minus closed paired differences were −0.061 points at eight (bootstrap −0.126 to 0.001) and −0.012 at sixteen (−0.080 to 0.053). The sixteen-replay closed and optimized scores had identical realized prices of 1,259. Under new independent rounding tickets on these same observations the optimized test would pass about 78.45% of the time at eight and 99.97% at sixteen, compared with 37.02% and 99.20% for closed scores. These conditional probabilities differ from power on a new sample. A [secondary deterministic betting check](deterministic.log) without random tickets gives upper limits of 2.11 and 1.99 points. This corroborates the main decision at sixteen. The optimization alone cannot explain the result.

**Fixed budget.** [Follow-up simulation](sd-power.csv) resamples the empirical joint price and cost law with fresh ticket randomness. All depths here use the same .025 level for comparability. Each size reserves 2.5 empirical standard deviations of total cost. Overruns count as failures. There are 30,000 simulated studies per setting. At a 20,000-equivalent budget, estimated pass rates were 13.6% for four closed, 55.5% for eight closed, 70.4% for eight fitted, 76.5% for sixteen closed and 78.4% for sixteen fitted. The strongest tested method on that budget was the fitted sixteen-replay score. The simulations reuse the observed distribution and omit uncertainty in that distribution. They cannot establish optimality outside the tested designs.

**Adaptive counting.** The smaller midpoint choice admits a cheaper sequential comparison. It stops at first clearance and skips a second ending following success. Its implied costs and individual 95% limits versus the fitted midpoint analysis follow. These are descriptive paired controls. The counting rule uses a different gate and has no earlier action.

| Setting | Counting cost / upper | Fitted cost / upper |
|---|---:|---:|
| DeepSeek / miniF2F | 9,967 / 1.34 | 12,190 / 1.39 |
| DeepSeek / Workbook | 3,937 / 1.84 | 4,739 / 1.52 |
| Goedel / miniF2F | 4,211.5 / 1.99 | 4,832 / 1.65 |
| Goedel / Workbook | 7,537.5 / 2.63 | 8,918 / 2.41 |

**Actual retry policies.** Each entry spans feasible paired outcomes over unresolved binary labels in points. Negative gain favors restarting. Always take the named action if the prefix is live and restart otherwise. For a learned comparator I fit ridge regressions of the two paired differences on original token length, diversity, repetition, prompt length and first-token distribution features at the three segment starts. The fixed penalty was 100 after training-fold standardization. Five folds were assigned by normalized theorem template. Unknown training differences were omitted, predictions used no probe outcomes at inference, and the rule chose restart if neither predicted gain was positive. The displayed ranges condition on those fitted choices. They are descriptive missing-outcome ranges, without sampling uncertainty. Linked files give pointwise bootstrap summaries with predictions held fixed.

| Setting | Restart success % | Midpoint gain | Early gain | Learned gain |
|---|---:|---:|---:|---:|
| [DeepSeek / miniF2F](dm-controls.json) | 47.27–48.02 | −3.07 to −2.03 | −2.47 to −1.54 | −0.52 to +0.10 |
| [DeepSeek / Workbook](dw-controls.json) | 57.57 | −2.22 | −1.81 | −0.76 |
| [Goedel / miniF2F](gm-controls.json) | 28.47–28.61 | −1.25 to −1.11 | −1.67 to −1.53 | −0.76 to −0.56 |
| [Goedel / Workbook](gw-controls.json) | 36.42–36.46 | −2.71 | −2.04 to −2.00 | −0.50 |

**Adversarial laws.** [Coherent synthetic stress tests](stress.log) and [power values](stress.csv) include exact counterexamples to uniform improvement. At q = Z = 1/2 with X equally likely 0 or 1 the true expanded gain is zero, while the fitted eight-step mean is 3.85 points. This illustrates why an inconclusive upper test cannot establish that branching helps by two points. A 41-point probability grid with nested mean constraints produced a worst fitted bias of 7.68 points versus 8.95 closed. This grid comparison has no continuum guarantee.

## Reliability and resource record

[Combined audit](overview.log) · [Verification checks](final-checks.log) · [First study raw accounting](dm-accounting.json) · [Follow-up accounting](sd-accounting.json)

| Tag | Draws | Triggered | Draws with unknown | Output equivalents | Generated tokens | GPU segment hours | Elapsed hours |
|---|---:|---:|---:|---:|---:|---:|---:|
| dm | 3,840 | 185 | 34 | 17,843 | 3,360,214 | 7.44 | 9.50 |
| dw | 1,440 | 85 | 1 | 6,827.75 | 1,184,359 | 2.77 | 2.85 |
| gm | 1,440 | 85 | 2 | 7,517.5 | 1,726,664 | 4.71 | 4.74 |
| gw | 2,400 | 203 | 7 | 13,700.5 | 3,072,657 | 8.59 | 8.65 |
| sd | 4,800 | 209 | 5 | 23,747.5 | 4,436,316 | 9.85 | 9.90 |

Total generator elapsed time was 35.64 hours, including waits for verification after decoder initialization. GPU segments used 33.36 hours. The verification calls accumulated about 188.18 hours across parallel workers. Output equivalents charge the assigned generation caps even at EOS. They omit verification, prompt processing and padding. Initial runs include optional policy controls. The aggregate audit has 54,870,938 active prefill tokens and 17,497,476 padded decode slots.

The check reconstructed all 163,124 new random segment keys, compared them to 67,587 historical keys, and found no reuse. It reproduced every first-token choice, prefix linkage, role, gate, charge and decision. No conflict was observed among repeated resolved grades, including 765 matching occurrences across the two DeepSeek miniF2F runs. There were 94,175 nonabsorbed endpoint occurrences, 84,909 pairs of evaluations after local deduplication, zero within-pair status differences, and 714 unresolved pairs. Fresh single-thread REPLs were created separately whenever Lean was required. Agreement includes two unresolved checks. Unknowns were never silently imputed as failed proofs.

Three of 55 exploratory conditional permutation checks gave p < .05. Fresh lag on gw was .0206, midpoint pair on dw was .0385, and midpoint lag on gm was .0301. None survived correction over the checks and the signals did not repeat on the follow-up. The diagnostics use 10,000 permutations per statistic including the observed assignment. Only 83–204 fully resolved triggered draws were available per study. Neither this check nor seed uniqueness proves independence or eliminates systematic verifier errors.

The first launcher was named queue.py and conflicted with a standard Python import. Both programs stopped before creating any raw batches. Renaming only that launcher resolved it. The error remains in the initial logs. No locked sources or schedules were replaced.

## Research assessment

The defensible contribution combines upper and lower guarantees on the value of choosing among saved prefixes with a sharp ceiling that permits entire hard-to-verify strata to be protected. The empirical evidence includes a prospective, nonzero interval below two points, several transferable midpoint results and clear failures to certify elsewhere. I would treat this as a credible ICML methods result with substantial review risk from the limited benchmark scope, short decoder horizon, conditional sampler assumptions and high audit cost. The learned policy is a weak baseline. No finding establishes a universal gain for the new estimator, a global optimality theorem for restart, or statistical generalization beyond these fixed distributions. The [earlier prior-art review](../design2/audit/PRIOR_ART.md) also documents overlap in the random-walk component. No priority or acceptance probability is inferred from the experiment.
