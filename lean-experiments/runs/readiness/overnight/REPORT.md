# DeepSeek passes a prospective two-point restart audit

**On the specified workload and endpoint, the one-sided 95% upper confidence bound on the oracle's absolute advantage over always restarting is 1.48 percentage points.** The fixed test of a two-point margin passed, with a conservative p-value bound of 0.00003127. A separate implementation reproduced the decision. Every possible rounding ticket would have passed at the two-point margin.

[Protocol](test.md) · [Design digest](freeze.log) · [Decision](decision.json) · [Confidence calculation](interval.log) · [Proofs](THEORY.md) · [Reproduction](README.md)

## What this establishes

A theorem is sampled uniformly with replacement from 1,888 screened Lean-Workbook fold 4 statements. After a failed 256-token DeepSeek-Prover-V2-7B attempt, the reference makes one new 256-token attempt. The oracle knows the true probabilities and can choose this restart or two independent continuations from the original's saved 128-token prefix. The model uses the pinned BF16 reset decoder. Success means acceptance by the specified guarded Lean endpoint at 50,000 heartbeats. This comparison prices output allowances. Verification time, prefix computation and unused output tokens have different costs.

Write $q$ for the fresh failure probability given the theorem and $x$ for ending failure probability given the theorem and prefix. The oracle gain over the full workload is

$$G=E[x(q-x^2)_+].$$

Any selector restricted to these actions, using information available before the retry with the same conditional outcome laws, has gain at most $G$. The confidence bound is unconditional over workload draws. It does not say that every failed prefix is within 1.48 points. Better actions on individual prefixes, positive gains below the margin, different cuts, edits, general tree searches, different models and other verifier budgets remain possible. A zero advantage has not been proved.

This was a **new single-model study**, selected and frozen after development, with one new sample, margin and test. The prior [two-model studies](../findings/REPORT.md) remain inconclusive under their original Goedel-first rule. The confidence level belongs to this new experiment alone. It gives no simultaneous guarantee across all studies or models. The sample used fresh independent streams, with 1,113 distinct IDs in 1,680 draws and 245 of those IDs overlapping development. This is replication on the same empirical distribution. MiniF2F stayed sealed.

## What ran

| Measurement | Development | Fresh confirmation |
|---|---:|---:|
| Draws / distinct IDs | 480 / 432 | 1,680 / 1,113 |
| Original successes | 248 | 872 |
| Mixed screens | 52 | 174 |
| Full triggers / conservative unresolved draws | 22 / 3 | 67 / 2 |
| Full-trigger paths cleared by 8 / 16 / 32 | 7 / 9 / 10 | 18 / 22 / 23 |
| Complete comparisons through 16 | 352 | 1,072 |
| Additional comparisons through 32 on survivors | 208 | 720 |
| New endpoints excluding absorbed copies | 3,675 | 10,914 |
| Duplicate success checks / disagreements | 1,897 / 0 | 5,029 / 0 |
| Actual output tokens | 499,660 | 1,410,713 |
| Decode slots including padding | 693,276 | 1,944,660 |
| Prefill tokens / input slots | 2,123,228 / 4,159,488 | 6,024,752 / 11,416,320 |
| Charged output equivalents including secondary follow-up | 2,800 | 7,958 |
| Wall time including overlapping verification | 72.9 min | 201.2 min |

One local RTX 4000 Ada ran both collections. Confirmation through depth eight used **5,446 equivalents** (3.24 per draw), 2.99% below the planning estimate of 5,614 and within the 6,800 cap. These are 4,200 for screens, 174 for references, and 1,072 for 536 complete comparisons. Primary collection took 132.4 minutes. Secondary depths added 2,512 units. A subsequent slot control added 710. Total allowances including development and controls were 11,468, with 2,067,073 actual output tokens and about 4.66 GPU segment hours. CPU checks overlapped. [Resource recount](recount.log) · [Generation log](test-gpu.log) · [Per-draw scores](test-scores.csv)

The 480 development draws also support a direct comparison because every draw received a fresh reference. Resolving the unknowns in all possible ways, the original followed by a restart solves 285–286 draws. The original followed by two endings, with a restart on a terminal failure, solves 277–278. The paired advantage of restart is 7–9 draws. This noisy comparison with a fixed policy cannot bound the probability oracle. The confirmation collection deliberately omits fresh references on unmixed screens, so a simple direct policy comparison there would be biased.

## How the certificate works

The screen uses four same-prefix endings including the original. If they disagree, request an independent fresh attempt. If it fails, retain the draw and collect eight complete comparisons. Count failed fresh attempts out of nine and failed endings out of twenty, including the screen. Early clearances never alter the primary data. An unknown required verdict contributes the maximum score.

The closed-form construction takes the positive part of an unbiased signed contrast conditional on both totals and corrects for the probability of selection. Its expected score is between $2G$ and the expected survival indicator of the binary doubling gate at the same complete depth. Optimizing the score table with higher-degree Bernstein inequalities can further help under a design distribution. The fitted table has its own universal validity proof. The improvement over the ordered walk in expectation applies directly to the closed form. The fitted version has no uniform dominance result.

The historical replay sample informed the optimization objective, and development selected depth eight. The 210-entry [table](table-8-all-0.18.json) passed all 2,997 integer polynomial inequalities, with 47 equalities, under two implementations. Validity does not require that the distribution used to fit the table was correct. [Derivation](THEORY.md) · [Optimization](optimize.py) · [Recount](recount.py)

Independent precommitted tickets round scores to zero, half or one without changing their means. The preassigned statistic charges 20 per one and 9 per half. The test protects against every rounded-score law whose mean is at least .04 by maximizing a binomial convolution bound. The largest allowed cutoff was 1,043, with size upper bound 4.586%. At 1,044 the bound exceeds 5%. The observed 23 ones and 32 halves cost **748**. Both unknown draws are included. The raw mean score divided by two was 1.1373 points, an estimate of an upper proxy. It is neither the exact gain nor the confidence endpoint.

The largest possible statistic given these raw scores is 836. This rules out lucky ticket selection as the reason the two-point test passed. Inverting the fixed test with the original tickets gives a numerical endpoint of 1.475073 points. The exact rational check at **1.48** gives a tail bound of 0.046651 or less. The two-point p-value bound and the upward-rounded endpoint were checked by separate polynomial arithmetic. No chance of acceptance at a conference follows from this p-value.

## Power and cost

In development, 22 full triggers gave an estimated power of 98.4% at 1,680 draws. Across 4,000 bootstrap resamples the central 90% spread was 23.4% to nearly 100%. The historical fits were unreliable and this spread is why we used a larger independent trial. The fresh sample had fewer triggers (3.99% vs 4.58%), fewer unresolved draws (0.12% vs 0.63%) and **fewer** clearances by 16 among the full triggers (32.8% vs 40.9%). Only one of 45 survivors cleared between 17 and 32. The current data provide little reason to pay for exhaustive deep replay of every survivor.

[Development forecasts](dev-bootstrap.csv) · [Fresh empirical projections](test-bootstrap.csv) · [Exact budget guarantees](exact_power.log)

| Draws | Expected cost under the fresh empirical law | Projected power at depth eight, ignoring overflow | Central 90% bootstrap spread |
|---:|---:|---:|---:|
| 720 | 2,334 | 89.1% | 56.1–99.2% |
| 960 | 3,112 | 96.4% | 70.4–100% |
| 1,200 | 3,890 | 98.6% | 77.8–100% |
| 1,680 | 5,446 | 99.8% | 86.9–100% |

These are projections from the observed law. One real test does not measure the true power, and the bootstrap spread is a sensitivity analysis. The stronger mathematical statement makes explicit assumptions. With iid charged draws, at most 12% mixed screens, at most 5% full triggers and expected score divided by two at most **1.25 points**, 960 draws at a cap of 3,561 give at least **80.49% power**. At 1,680 draws and the actual 6,800 cap, a mean proxy at most 1.375 points gives at least 81.90%. These sufficient conditions concern the mean upper score, including unresolved verdicts. A small true gain alone cannot guarantee these rates. [Proof and other budgets](THEORY.md#5-a-finite-budget-power-guarantee)

![Conditional power guarantees and sensitivity to acquisition order](power.png)

Panel A uses a different budget at each sample size, with at most 1% overflow under the specified incidence assumptions. Panel B resamples entire draws. Open markers replace recorded screening coins and order by the averages described below. [Figure PDF](power.pdf) · [Budget grid](requirements.csv)

## Does the fitted method beat replay counting?

**The strongest evidence is for more information from a fixed batch of comparisons. Adaptive counting remains competitive.** On the fresh traces the adaptive gate alone would have retained 52 draws including unresolved ones. That already gives a nominal binary tail of .0300 at this sample size. Depth-eight adaptive counting retained 36 at 4,409.5 output equivalents with short-circuiting, giving a nominal upper endpoint of 1.41 points. Depth 32 retained 33 at 5,734.5 equivalents. These are offline diagnostics using a different gate and observed coin assignments. None replaces the frozen result.

At 722 draws and a hard cap of 3,000 equivalents the following are pass fractions in 10,000 simulated audits resampling all observed outcomes of each draw together. The same recorded gate coins travel with each sampled draw. The fitted score uses new independent rounding. Numerical noise is at most about 0.5 percentage points in Monte Carlo standard error per entry. Uncertainty about the empirical law is much larger.

| Test | Development | Fresh traces |
|---|---:|---:|
| Adaptive gate alone | 5.4% | 36.0% |
| Original selective plan with fine stage capped at 32 | 60.7% | 84.4% |
| Ordered replay, same complete acquisition at 8 | 59.2% | 82.2% |
| Closed-form score at 8 | 54.0% | 83.4% |
| Fitted score at 8 | 80.6% | 90.5% |
| Adaptive counting, smallest lead first through 32 | 96.7% | 94.8% |

[Development grid](dev-comparison.csv) · [Fresh grid](test-comparison.csv) · [Simulations](compare.py)

**Screen randomization matters.** A separate sensitivity analysis averaged over all 24 assignments of screen roles and both gate coins on each resolved screen. The recorded late trajectories stayed fixed. Adaptive counting through 32 projects 78.6% and 86.7% on the two samples, reversing the apparent ordering at 722. At 960 draws it still projects 93.8% on fresh data at the same 3,000 cap, while complete depth eight overruns frequently and passes only 14.1%. The best practical choice depends on the ability to short-circuit and tune sample size. [Gate sensitivity](gatecheck.log) · [Costs](gatecheck.csv)

**Matched acquisition.** Conditioning on the complete depth-eight totals and averaging all feasible role assignments, pairings and walk orders gives 75.8% binary power versus 90.7% fitted at 722 draws ignoring overflow. The estimated difference of 14.9 points has a paired, pointwise 95% bootstrap spread of +2.3 to +26.5. The fitted advantage over closed form is 7.0 points with spread +0.1 to +18.5. Against screen-averaged adaptive counting through 32 the corresponding spread is −10.0 to +21.2. These exploratory comparisons integrate randomization in different ways and omit model selection uncertainty. They are suggestive, with no general superiority claim. [Paired calculations](paired.csv) · [Sensitivity log](gatecheck.log)

## Assumptions and follow-up checks

* **Sampler.** Upstream model and software digests passed. All 17,629 new confirmation segment streams were unique and disjoint from the 6,370 development and 9,673 historical streams checked. Original prompts, saved prefix tokens, stream derivation, positions, sampled first tokens, replay depths and charge accounting passed the guards. Successes required separate matching Lean checks. No resolved repeated statement-token pair changed status inside either sample.
* **Exchangeability.** Seven common-depth randomization checks per sample covered serial dependence, fresh versus ending association, pairing, role imbalance and slot effects. No individual two-sided result was below .05. The closest check in both samples associated higher fresh batch position with more failures (.05775 and .05115). The exploratory tail check on 928 later comparisons had the same direction, one-sided p = .07886. This observation merits disclosure. [Development checks](dev-permutation.csv) · [Confirmation checks](test-permutation.csv) · [Follow-up plan](SLOTS.md) · [Tail calculation](slot-tail.log)
* **Direct position intervention.** All 174 references and 536 primary comparison fresh attempts were regenerated with the same streams and first slots shifted by at least three places. Every output token and every one of 2,085 segment score traces matched. Slots changed for 2,073 segments. This substantially reduces concern about batch position altering these outputs. It cannot prove independence or cover every geometry. [Control log](slot-gpu.log)
* **Verifier.** Four distinct calls across two confirmation draws were unresolved. Both draws received full adverse credit. This protects the size when unresolved outcomes only raise their own scores and leave all other potential observations unchanged. The new watchdog allowed 120 seconds per call, compared with 30 for development. Logical resource limits stayed fixed. In development the longer watchdog resolved four of five calls, with all five left unchanged in the original ledger.
* **Endpoint sensitivity.** Of 134 distinct development strings originally resource-limited or unresolved, 83 passed on recheck at 100,000 heartbeats. With all other verdicts held fixed the number of original successes rose from 248 to 263, five new flags appeared, and two disappeared. The new flags lack replay data. A higher-limit guarantee requires fresh coverage of the changed screen. [Sensitivity](sensitivity.log)
* **Scope.** The probability model still assumes iid sampling, sufficiently independent pseudorandom streams and the same conditional continuation law for each relevant arm. It assumes correctly recorded nonmissing verdicts and no hidden dependence on earlier results. Passing structural and statistical checks does not establish those assumptions, pretraining independence or representativeness outside this population.

## ICML assessment and next decisions

**Proceed with a methods paper.** The new evidence moves the project from a theoretical proposal with inconclusive applications to one successful prospective application. The strongest contribution is an auditable upper confidence bound on the value of choosing between retry actions, using sparse conditional observations and a score optimized for power while preserving distribution-free validity. The complementary [forecasting counterexamples](../design2/audit/REPORT.md) explain why shallow data alone can give unreliable plans for adaptive methods.

There is clear prior art on [Bernoulli simulation via positive polynomials and walks](https://arxiv.org/abs/math/0309222), [positive approximation](https://arxiv.org/abs/0808.1936), [nested estimation of decision value](https://arxiv.org/abs/1708.05531) and [exact inference for matched outcomes](https://pubmed.ncbi.nlm.nih.gov/33263202/). The novelty candidate is the selection-corrected count construction, its comparison with ordered replay, and its end-to-end finite-budget application. A literature check cannot establish priority. The proof and implementation checks here are internal. See the [prior-art audit](../design2/audit/PRIOR_ART.md).

1. Obtain independent mathematical review of the conditional selection argument, the comparison theorem, the integer polynomial proof and the handling of missingness. Release a compact verification package with the eventual submission.
2. Freeze one external replication with a second model or different workload, plus an adaptive counting benchmark designed before collection. For Goedel, first measure whether its score has enough slack below two points. The previous small [diagnostic](../deep_replay/REPORT.md) makes an equally powered Goedel result uncertain. Do not extrapolate the DeepSeek sample requirement.
3. Evaluate transport to another endpoint by screening it from the start. Compare actual elapsed cost and output allowances under batched fixed-depth and sequential counting procedures. Benchmark the decision class against simple learned selectors to show what the upper limit means in practice.

The remaining risks are narrow action and workload scope, possible overlap with existing statistical methods, and a cheap competitive baseline. The result supports a credible submission effort. An acceptance percentage would have no empirical basis.
