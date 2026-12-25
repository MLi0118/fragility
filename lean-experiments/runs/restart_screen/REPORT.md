# Can theory-guided retry selection deliver a positive ICML result?

**Decision — stop scaling this two-stream controller.** Remaining budget predicts when a fresh draw has trouble catching up. Our predictor could not turn that observation into a substantial, repeatable improvement over strong simple schedules. The proposal needs an intervention that changes the available proofs to appreciably increase coverage on these samples.

## Scope and decision rule

This was a fast CPU screen using archived real Lean attempts. The GPU was busy. There are no fresh theorem generations or new Lean verifications. A 200-problem, 40-draw study at even 400 output tokens per draw and the archived DeepSeek rate of 11.6 tokens/s would require about 77 hours for one model before verification. We used the independent resamples already present at 768, existing exact verified endpoints across more budgets, and measured segment times where available. Results are exploratory on previously inspected development data. The [plan](design.md) set a practical target of a replicated three percentage points or 15% cost savings at maintained quality. This is an investment threshold, not a conference rule.

## 1. Does cheaper resampling reverse the ranking?

After 768 tokens of an unfinished unsolved first proof, the first generation is sunk. Use two new suffixes each capped at 768, one alternate stream capped at 1,536, or two fresh restarts each capped at 768. All policies stop at success. Average over orders and random single suffixes. Outcomes are actual verifier flags.

| Eligible Phase 4 group | n | One suffix | Two suffixes | One full restart | Two short restarts |
|---|---:|---:|---:|---:|---:|
| Goedel live at 768 | 51 | 10 | 12 | 7 | 5 |
| Goedel live, then originally failed by 1,536 | 40 | 1 | 2 | 1 | 1 |
| DeepSeek live at 768 | 9 | 2 | 2 | 1 | 1 |
| DeepSeek live, then originally failed by 1,536 | 7 | 0 | 0 | 0 | 0 |

Goedel two suffixes vs two short restarts gained 13.73 points [5.88, 23.53], paired p = .0156. Compared with one full restart the gain was 9.80 [0, 19.61], p = .125. A single suffix already had a higher observed rate than a full restart on the live cohort. No clear reversal. Among eventual Goedel failures the second suffix added one success, p = 1 against the full restart. Conditioning on the original later failure is retrospective. Only independently drawn suffixes enter this comparison. The eligible live sample differs from the full distribution of failed proofs in the fixed-cut theorem, so this does not test the theorem verbatim.

The two-suffix Goedel policy averaged 1,155 new tokens and 1.80 checks, versus 1,217 tokens and one check for a full restart. Charging every prompt token again gives 3,027 vs 1,489 token units. These are two accounting conventions. Uncached prompt processing and autoregressive decoding have different costs. Logged verifier segments averaged 15.78 vs 10.95 seconds, without serial CPU generation times. A win under a shared output cap does not establish a wall-clock win. [Results](budget.csv) · [Problems](budget_problem.csv)

## 2. Does the winning action repeat?

Choose using one or more pilot draws of each action, split ties uniformly, then score the choice on distinct remaining draws. Average symmetric splits within each theorem. Even pilot information is free in this diagnostic. These choices are neither a deployable policy nor an upper bound on unknown action probabilities.

| Group | Pilot draws per action | Best fixed success | Selected on disjoint draws | Gain in points [95% CI] |
|---|---:|---:|---:|---:|
| Phase 3B continue, 26 | 2 | 26.92% | 27.72% | +0.80 [−2.88, 5.13] |
| Phase 3B compiler repair, 14 | 2 | 19.64% | 21.13% | +1.49 [−3.27, 8.33] |
| Phase 4 Goedel, 51 | 2 | 20.26% | 17.65% | −2.61 [−4.58, −0.98] |
| Phase 4 DeepSeek, 9 | 2 | 22.22% | 22.22% | 0, no observed difference |

Phase 4 here uses all live A cases, including the original suffix and B clipped at 768 as one paired draw, plus two fresh pairs. Eligibility uses only the A checkpoint. Full-failure selection is excluded. The small DeepSeek sample cannot establish equivalence. [All pilot sizes](pilot.csv) · [Problems](pilot_problem.csv)

## 3. Predict and route before seeing future tokens

We trained separate regularized logistic models for each action's success and ridge models for the fraction of the remaining budget used. Inputs are the 12 existing visible prefix and Lean diagnostics plus log checkpoint, remaining and total allowances. No suffix text or future verdict enters those inputs. Phase 3C uses five-fold theorem-wise predictions. Phase 4 uses models trained exclusively on the 400 earlier Phase 3C Workbook problems, with disjoint identifiers. Phase 4 comprises 120 miniF2F validation and 120 Workbook problems shared across Goedel, DeepSeek and the correlated concise Goedel prompt. Training checkpoints start at 512, so 256 is an extrapolation.

Quality maximizes predicted success. Rate maximizes negative log predicted failure divided by expected additional tokens. This is a heuristic for variable costs and correlated attempts. A third rule restarts on an early compiler error. At a completed failure all staged rules attempt a fresh sample if budget permits. We test fixed checkpoints and repeated decisions, charging each check. Recycling runs until EOS or budget, then uses the largest available alternate cap fitting the remaining tokens. The simple reference maximizes observed solves over fixed cuts, long, retry-on-EOS and recycling, breaking ties by fewer generated tokens. Selecting the reference in hindsight makes it a demanding descriptive benchmark.

At **256 + 1,280**, Goedel quality, rate and error scored 309, 312 and 314 out of 480, versus 311 restart and 310 continue. The rate gain over restart was +0.21 points [−1.04, 1.67]. DeepSeek scored 349, 346 and 346 against 350 and 346. The earlier 333 vs 311 Goedel oracle comparison held this unusually weak split fixed. Changing the simple schedule alone reaches 323.

| 1,536 new tokens overall | Replay orders | Simple reference | Repeated quality | Repeated rate | Repeated error | Hindsight ceiling |
|---|---:|---:|---:|---:|---:|---:|
| 3C Goedel | 800 | 572 | 568 | 569 | 576 | 584 |
| 4 Goedel | 480 | 323 | 310 | 324 | 325 | 333 |
| 4 DeepSeek | 480 | 354 | 351 | 354 | 354 | 354 |
| 4 concise Goedel | 480 | 320 | 315 | 322 | 323 | 331 |

The ceiling accepts any recorded successful first endpoint or an alternate endpoint that fits after any first checkpoint, optimistically using hindsight. It bounds the sampled two-stream menu, with these endpoints and no extra attempts. It cannot bound fresh suffix resampling, new interventions or unobserved checkpoints. Across 512 to 1,536 tokens the largest such gap over the simple benchmark was 2.71 points for standard Goedel and 1.46 for DeepSeek. The two replay orders are dependent.

The rate predictor at 768 on standard Goedel solved 324 vs 323 (+0.21 points [−0.63, 1.04]) and spent 0.94% more tokens per solve. Across all tested budgets, single and repeated learned rules with no observed quality loss saved at most 0.57% on standard Goedel and 4.68% on DeepSeek. These are favorable post hoc maxima. The best finite or hard exponential action tilt at 1,536, even selected after the fact, scored 571, 324, 354 and 323 in table order. This sensitivity varies the odds of choosing keep vs restart from uniform using the score difference, including hard selection. It does not test continuous flow matching on generated proof text.

[Checkpoint comparisons](routing.csv) · [Best simple references](bench.csv) · [Predicted vs actual gaps](forecast.csv) · [Action tilts](tilt.csv) · [Decisions](decision.csv)

## 4. Time limits and changing provers

3C has measured prompt prefill, generation and Lean verification segments. With 30, 60 and 90 seconds respectively the best simple schedules scored 468, 551 and 567 out of 800. Repeated rate scored 466, 551 and 564. Even an optimistic hindsight choice managed 468, 565 and 579. With no time cutoff the simple reference used 48.33 seconds per solve, repeated rate 49.69 and repeated error 49.66. Offline sums omit scheduling, model fitting and routing overhead. Phase 4 CPU batch logs cannot support equivalent serial timing.

One alternative actually expanded coverage. Starting with DeepSeek and using leftover tokens after completed failures on Goedel gave 361 vs 354 for DeepSeek recycling, +1.46 points [−0.63, 3.75], p = .242. Workbook contributed +8 solves and miniF2F validation −1. Selected tokens per solve rose from 426 to 571. The models use different tokenizers and switching costs are excluded. Starting with Goedel and switching to DeepSeek beat Goedel alone but still fell below DeepSeek alone. No replicated case for funding this as a standalone method.

[Time limits](deadlines.csv) · [Coverage bounds and switching](ceiling.csv)

## Reliability and recommendation

Run `bash runs/restart_screen/run.sh` from the project with the existing archives, tokenizers, NumPy, SciPy and scikit-learn. The [rerun](check.log) checked 8,377 archived JSON and CSV hashes, reproduced prior reference outcomes and token costs on overlapping grids, reproduced 3C timing, and checked disjoint problem identifiers, bounds and policy consistency. Outcome solved is the only success. All other statuses stay in the denominator. Randomized policies use expected scores. Intervals are pointwise 10,000 paired whole-problem bootstraps and p-values use paired sign flips, exact up to 16 nonzero differences and otherwise 32,768 draws. They condition on stored generations and fitted predictions, omit training variability and have no multiplicity adjustment. Post hoc best schedules and oracle contrasts are descriptive.

**Do not launch the full generation sweep on this evidence.** The positive result supports giving an unfinished proof sufficient room. It does not demonstrate that a learned selector or flow beats a good fixed schedule. If the team already has fresh online guidance results, prioritize a matched comparison against tuned restarts, simple sampling changes and direct guidance with full generation and verification costs. The decisive criterion is independent extra coverage at similar cost across provers.
