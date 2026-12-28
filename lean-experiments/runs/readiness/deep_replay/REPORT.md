# Priority 5 • Deep replay on Goedel and DeepSeek

**Retire the old power forecasts. Keep the conditional theorem. Prioritize DeepSeek for a fresh feasibility study.** The earlier planning models missed the joint distribution of fresh and suffix outcomes on real saved prefixes. By step 32, 7/16 Goedel and 8/15 DeepSeek flags cleared. The sample is too small to forecast the 32- and 128-step queues reliably. Neither model has a two-point certificate. Goedel is especially close to the margin on the new exploratory measurements.

[Collection plan](PLAN.md) · [Analysis choices](ANALYSIS.md) · [Methods and additional derivations](METHODS.md) · [Reproducibility](README.md) · [Vector figure](clearance.pdf)

## Measurements

I ran Goedel first and DeepSeek second on the original RTX 4000 Ada with the pinned local BF16 decoder and guarded Lean verifier. A comparison consists of an independent full 256-token attempt and two independent 128-token endings from a previously flagged prefix. The initial lead is one. Add one if only the endings solve, subtract one if only the fresh attempt solves, and leave it unchanged on agreement. The first return to zero clears the flag. That event is evidence used by the test. It cannot determine the best action for an individual prefix.

| Measurement | Goedel | DeepSeek |
|---|---:|---:|
| Counted historical draws | 353 | 558 |
| Resolved flags / historical unknowns | 16 / 1 | 15 / 2 |
| Unique theorem IDs among resolved flags | 15 | 15 |
| New comparisons through common depth 16 | 256 | 240 |
| Additional comparisons on preselected deeper subsets | 144 | 144 |
| New scored endpoints, before replication | 1,200 | 1,152 |
| Unknown verdicts in these endpoints | 0 | 0 |
| Full-generation equivalents, main measurements | 800 | 768 |
| Generated tokens, main measurements | 183,768 | 165,909 |
| GPU segment times, excluding controls | 30.6 min | 19.5 min |
| Cumulative primary judge call times | 14.1 min | 27.4 min |
| Flags cleared by 4 / 8 / 16 comparisons | 5 / 6 / 7 | 7 / 7 / 7 |
| Clearance by 16, illustrative exact 95% interval | 43.8% [19.8, 70.1] | 46.7% [21.3, 73.4] |
| Expected clearances under within-prefix reshuffling | 4.52 of 16 | 5.86 of 15 |
| Fresh solves through common depth | 92/256 (35.9%) | 111/240 (46.3%) |
| At least one ending solves through common depth | 174/256 (68.0%) | 154/240 (64.2%) |

The last two rows are **conditional on selection by an earlier flag**. A screen deliberately overrepresents prefixes where ending success and fresh failure are plausible. Extrapolating these solve rates to ordinary failed attempts would be invalid. All primary observations remain separate from the [inconclusive original studies](../findings/REPORT.md).

These rows cover the initial diagnostic. The GPU and verifier overlapped, so their times must not be summed as elapsed time. Output allowances exclude prefill, checks and padding. Controls to reproduce historical A/S calls and one new triple per model added 26 and 24.5 full equivalents. The follow-up pairing checks used another 112 and 240. Total output allowances including controls and pairing follow-ups were 1,970.5 full equivalents before the final 448-unit extension, 2,418.5 overall. The follow-up Goedel token comparison required no verifier. All successful primary endpoints were checked on two workers. Additional 100,000-heartbeat checks used saved tokens.

## What happened after step 16?

The initial random deep subsets left two Goedel and one DeepSeek survivor at risk beyond 16. Both single prefixes selected for depth 128 had already cleared by step two. I therefore added a [separate exploratory extension](TAIL.md) to obtain complete first-passage information through step 32. Seven remaining survivors per model received the missing 16 comparisons. No original observation was overwritten. Depth-16 analyses and the sensitivity checks below remain separate.

| Step-32 result | Goedel | DeepSeek |
|---|---:|---:|
| Additional clearances among step-16 survivors | 0/9 | 1/8, at step 25 |
| Total cleared by 32 | 7/16 (43.8%) | 8/15 (53.3%) |
| Illustrative exact 95% interval | 19.8–70.1% | 26.6–78.7% |
| Extension endpoints / unknown | 336 / 0 | 336 / 0 |
| Extension GPU segment time | 8.5 min | 5.8 min |

Eight of nine remaining Goedel flags had a lead of at least eight at the cap. The one additional DeepSeek clearance was draw 496, with lead one at step 16. The late sample is too small to support extrapolation beyond 32. Among all measured comparisons, including the original longer subsets and this extension, there were 1,008 full triples (3,024 endpoints). Including the distinct 480 DeepSeek pairing-replication endpoints, all 3,504 scored generations resolved at the original cap. The 224 Goedel pairing-replication endings were inspected for token equality only.

![Observed first-passage paths through 32](clearance.png)

[Goedel through 32](goedel-through32.csv) · [DeepSeek through 32](deepseek-through32.csv) · [All common-depth outcomes including post-clearance observations](paths.png) · [Extension audit](tail.log)

## The most consequential failure was the forecast

The prior models made predictions for the joint counts of fresh and ending failures, conditional on flagging. In each case I evaluated the observed counts against 100,000 simulated studies of the same number of flags. The empirical counts had lower log probability than **every** simulated study under each of the five planning laws. This is a severe model check failure. It does not prove that every possible model consistent with the historical data fails, and it is not a calibrated post-selection significance test.

| Candidate law | Expected clearance by 16 | Observed joint log probability | Median simulated log probability |
|---|---:|---:|---:|
| Goedel P, central | 64.4% | −230.7 | −70.5 |
| Goedel Q | 51.4% | −209.4 | −76.6 |
| Goedel R | 36.1% | −165.9 | −68.0 |
| DeepSeek central | 19.9% | −540.5 | −29.4 |
| DeepSeek alternative | 3.3% | −325.0 | −52.0 |

Goedel P lost to both Q and R, with log likelihood ratios −21.24 and −64.72. The earlier requirement was at least log(20) ≈ 3 against each. Choosing R merely because it lost by less would be unjustified. DeepSeek's central fit expected roughly 5% success on an individual ending and 5% on fresh attempts given a flag. The new measurements give 47.7% and 46.3%. Even when an aggregate clearance fraction looks plausible, the joint law can be very wrong. [Goedel comparisons](goedel-fits.csv) · [DeepSeek comparisons](deepseek-fits.csv)

The earlier [power separation](../design2/audit/REPORT.md) was a mathematical existence result. The new data show a real failure of the specific planning fits. They do not establish that either real system realizes those synthetic witnesses or that their projected power equals actual power.

## What survived the checks?

| Assumption or concern | Evidence and remaining limitation |
|---|---|
| Environment and selection | The pinned weight, software, Lean and protocol digests passed. Original schedules, prompt IDs, routes, indices, guard checks and stopping counts were independently reviewed. No screening completions were reused as new evidence. |
| Reproducible conditional sampling | All 31 old A paths and 31 siblings reproduced exactly, including score traces. Repacking changed 64/64 Goedel and 58/60 DeepSeek segment slots. A fresh triple per model matched under singleton occupancy. These are substantial checks of the tested geometry, with no conclusion about other decoders. |
| Stream separation | Across historical ledgers, main measurements and disjoint follow-ups there were 8,557 distinct segment keys before the extension and 9,673 after it, excluding intentional replays. Input hashes, stream derivation, first-step selection, endpoint lengths and matching-path score digests passed. RNG independence remains a modeling assumption. |
| Serial and cross-arm dependence | The seven main within-prefix checks per model included lag-one dependence, pairing, fresh/ending association, role imbalance and slot effects. No signal survived correction across 14 checks. The smallest raw values were .060 on Goedel ending lag and .046 on DeepSeek pairing. Power against rare or complex dependence is limited. |
| First-token and exact-path collisions | First-token matches were 245 vs 245.06 expected and 238 vs 238.36 expected. Of the first 240 DeepSeek pairs, 40 exact ending strings matched, consistent with 38.52 expected given the observed strings. A separate Goedel extension finding is addressed below. |
| Verifier stability | No disagreements among 542 and 505 duplicate status checks. Identical theorem and token strings never changed status across repeated primary samples. Zero unresolved outcomes here does not imply an iid or zero missingness rate in a new run. |
| Population assumptions | Sampling with replacement and matching conditional gate weights are supported by code and the algebra. The equality of conditional probabilities, complete independence, and representativeness after historical unknowns cannot be established empirically. The target remains the specified screened population with the original endpoint. |

**Targeted follow-ups.** I fixed [two additional tests](REPLICATION.md) after seeing anomalies, then generated disjoint streams. Neither replicated. Conditional on each prefix's totals, the main DeepSeek sample had 86 double failures vs 79.52 expected, exact two-sided p = .0477. With 240 new pairs on those same prefixes there were 73 vs 75.42 expected, p = .514. Goedel had 9 identical token-string pairs vs 3.89 expected in the extension (p = .0098), eight on draw 230. Repeating 112 pairs on that draw gave 2 vs 2.34 expected (p = 1). These checks reduce concern about a persistent pairing defect. They cannot rule out dependence.

[Goedel checks](goedel-perm.csv) · [DeepSeek checks](deepseek-perm.csv) · [Pairing](pairing.csv) · [String matches](collision.csv) · [Fresh-seed checks](followup.log) · [Independent recount](recount.log)

### DeepSeek depends on the verifier budget

The original endpoint uses 50,000 heartbeats. Deterministic limit failures are known failures under this definition. I reran each distinct resource-failure endpoint with 100,000 heartbeats and kept other verdicts unchanged for sensitivity on the original diagnostic before the later extension.

| Quantity | Goedel | DeepSeek |
|---|---:|---:|
| Original resource failures | 5/1,200 | 95/1,152 |
| Distinct such endpoints passing at 100k | 2/5 | 27/49 |
| Additional successes counting repeated strings | 2 | 69 |
| Clearance count by 16 at 50k → sensitivity at 100k | 7 → 7 | 7 → 6 |
| Order-averaged clearance at 50k → 100k | 28.2% → 27.9% | 39.1% → 31.6% |

DeepSeek draws 482 and 511 lost their clearance while 394 gained one. This changes which retry action looks better. The check holds selection fixed, and cannot estimate the workload under a changed verifier. Retain 50k for comparability and define any other endpoint separately with new screening. [Goedel sensitivity](goedel-limit-impact.csv) · [DeepSeek sensitivity](deepseek-limit-impact.csv)

## Implications for certification

1. **Use all observed comparisons to evaluate order sensitivity.** Averaging over independent permutations of fresh outcomes and ending pairs gives 28.2% clearance for Goedel and 39.1% for DeepSeek, versus the observed 43.8% and 46.7%. Given the recorded totals, the chance of at least seven clears under random reordering was 6.28% and 27.95%. Counting the one realized ordering is valid in a prospective test but noisy here.
2. **Treat the two-point margin as uncertain.** A new signed lower proxy and permutation upper proxy use the same 16 comparisons per resolved flag. Their expectations on ideal iid draws bracket the oracle gain. With the earlier unknown flags scored pessimistically, sample values in percentage points are **1.63 and 2.36 for Goedel** and **0.71 and 1.33 for DeepSeek**. If historical unknowns contribute zero, they are 1.82 and 2.17, and 0.95 and 1.09. These are noisy estimates of different bounding quantities. Their numerical range is not a confidence interval. [Derivation and scope](METHODS.md) · [Numerical checks](bracket.log)
3. **Both retrospective checks remain inconclusive.** Averaged likelihood evidence for a one-point alternative against the two-point boundary gives 0.050 for Goedel and 2.85 for DeepSeek. A single prespecified test would require 20. Even the original replay ordering gives 0.19 and 4.38. Inverting the averaged diagnostic gives indicative upper endpoints of 4.18 and 2.45 points. This analysis was developed after observing historical results. No new confirmatory claim follows.
4. **Do not budget using the old 80% claims.** At 544 draws with at most 14 flags, Goedel needs an effective retained-flag probability at most 2.152% to reach 80% power even with unlimited total processing. DeepSeek at 663 draws and at most 18 flags needs at most 2.308%. Using only the resolved historical incidence scaled to the doubling gate, these require approximately 64.4% and 35.6% of flags to clear by the proposed cap. Counting old unknowns in the gate rate instead changes these to 66.5% and 43.2%. Goedel looks difficult. DeepSeek is sensitive to unknowns, the verifier and the tail. These are conditional planning thresholds. At step 32 the measured 43.8% falls short of both Goedel thresholds and 53.3% exceeds both DeepSeek thresholds. Sampling uncertainty spans the thresholds on both models. These are necessary rate checks and ignore total queue cost.
5. **The sample size itself matters.** If the true gain were 1.5 points, even free observation of permanent flags would give only 33.5% and 38.8% power for those count plans. At one point the ceilings are 86.5% and 92.1%. Scheduling cannot rescue an undersized trial. [Sensitivity calculations](sensitivity.log)

## Recommendation for the paper

**Keep the research direction, change the empirical claim.** There is now real two-model evidence that fitting shallow data can lead to misleading forecasts for an adaptive audit. The mathematical contribution combines a fixed-action oracle target, a separation between the cost of individual clearances and aggregate estimation, and finite-sample certification under explicit observation rules. The new reflection calculation also identifies precisely where the upper and signed lower quantities disagree. Establish its relationship to prior ballot and multilevel results before claiming originality. See the [prior literature audit](../design2/audit/PRIOR_ART.md).

For ICML, the strongest paper would predict the cost of a held-out audit, state what the shallow observations can and cannot identify, and evaluate the methods under realistic charges. The prospect of a broad empirical restart-optimality claim has weakened. There is no basis for an acceptance percentage. The current limitations are 31 selected flags, only one additional clearance from steps 17–32, no late-surviving path observed through 128, and no successful prospective certificate.

**Next experiment.** Prioritize DeepSeek on a fresh development workload. Use new independent screens to measure actual doubling-gate incidence, unresolved rates, clearance times and wall-clock cost. Use a common depth of 16 with follow-up to 32 on all survivors and deeper replay on a prespecified random sample **of remaining survivors**. That design directs measurements to the tail. Include a matched Goedel arm to test the cross-model contrast. Measure the effect of the verifier cap on the entire pipeline, including initial screening. Compare simple counting, selective follow-up and an all-outcome statistic on separate held-out traces. Freeze a new independent confirmation protocol and testing family only after that comparison. The original Goedel-first sequence and its inconclusive stopping decisions remain intact.
