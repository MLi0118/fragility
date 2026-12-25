# Phase 3A · When can repair help?

**Decision: hold off on training a neural controller.** With two initial proofs per theorem, a simple learned policy matched restart exactly under full prompt accounting. Even choosing the best successful action in hindsight added only one success across 60 replays. A separate exploratory analysis points to testing the decision after one attempt instead.

## How we measured it

We reused the frozen 30 miniF2F validation theorems and their two initial Phase 2B attempts. These are development results. We did not generate on test problems. The checkpoint was the same Goedel-Prover-V2-8B Q8_0 CPU conversion used in Phase 2B. GPU memory was unavailable. There was no BF16 comparison.

We built nested tactic intervals from Lean's allTactics traces, filtering inline expansions and merging duplicate starts. A nested cut is the last eligible nested tactic start at or before the first reported error. An earlier parent or the first nested start supplied a second option on completed failures where distinct. All 24 original nonzero top-level positions on the eight completed failures were retained. We separately tested direct continuation at all 14 generation caps by appending tokens to the original IDs, preserving even the interrupted Unicode code point. The original statements, verification checks and Phase 2B labels were unchanged.

We fixed 82 distinct action prompts, including one shared restart for each relevant theorem. There were four fresh draws per action at temperature 0.7, top-k 20, top-p 0.95, capped at 1,024 new tokens. We used the first two draws for development and the other two for scoring. The 328 generations used 170,043 output tokens and 303,452 logical prompt tokens. Generation ran for about 4 h 26 min. The 32 historical action records have different budgets and are kept separate.

| Action | Verified completions | Draws |
|---|---:|---:|
| Restart | 9 | 60 |
| Continue interrupted proof | 6 | 56 |
| Top-level cut | 1 | 96 |
| Nested cut | 6 | 88 |
| Earlier nested cut | 3 | 28 |

These groups are drawn from different sets of attempts. Their raw fractions cannot rank the policies. There were 172 completed failures, 87 censored draws, 38 Lean resource failures, one unresolved worker limit after retries, and five empty or formatting rejections. Only verified completions count as successes. Resource and formatting outcomes are retained and do not establish mathematical impossibility. Four draws give very imprecise estimates. For example, 0/4 has a Wilson 95% upper bound of about 49%.

## Main comparison across all 30 validation problems

Each replay pays for the two original generations, stops if either solved, and otherwise allows one additional draw. The two scoring draws give **two replays of the same 30 problems**, not 60 independent problems. Twenty problems already solved in both replays. The table counts a unit for each input and generated token. This is a proxy, not measured FLOPs, wall time or verifier cost. All policies have the same new-token limit. Longer prompts can raise total cost. Most failed problems have no admissible top-level cut, so unavailable actions fall back to restart.

| Policy | Successes / 60 | Token units per solve | Savings vs restart |
|---|---:|---:|---:|
| Restart | 41 | 3,487 | 0% |
| First available top-level cut | 41 | 3,481 | 0.2% |
| First direct continuation when available | 40 | 4,009 | −15.0% |
| First available nested cut | 40 | 3,895 | −11.7% |
| Grouped baseline model | 41 | 3,487 | 0% |
| Best successful action in hindsight, restart on all failures | 42 | 3,403 | 2.4% |

The additional solve was mathd_algebra_421, by retaining a single top-level step. Allowing even the cheapest failed action in hindsight raised full-prompt savings to only 2.9% on this split. These are bounds within the recorded draws and menu only. They say nothing definitive about untested actions or other budgets. Nested and continuation successes all occurred on problems the other initial attempt had already solved.

The grouped baseline uses ridge-regularized binomial logistic regression and a separate ridge model for output length. It chooses predicted success probability divided by predicted additional token cost. Its inputs are prompt length, previous generation length, amount retained, tactic depth and action/attempt type. It uses no probe outcomes from its target fold. Five development folds were assigned before fitting. The average action-level Brier score on scoring draws was 0.085386 versus 0.085383 for training-fold prevalence. Lower is better. There was no evidence of improved prediction.

Under hypothetical perfect prefix caching we charge only tokens beyond the exact common token prefix, including sharing the initial theorem prompt. The model saved 3.8% on the fixed split. Every saved token came from unsuccessful episodes. Two of the six possible two-versus-two partitions lost a solve. Repartitioning reuses the same draws and is a sensitivity check only. The more optimistic cost-minimizing hindsight bound under perfect caching was 9.3%. The [comparison table](runs/phase3a/comparison.csv) includes paired 95% intervals from 10,000 theorem-level bootstrap samples. They condition on the sampled attempts, draws and fitted models.

## Exploratory timing analysis

After seeing the sibling effect, we looked at the 15 first-attempt failures or interruptions with fresh action trials. We excluded 14 first-attempt successes and one extra-response rejection without a fresh restart arm. No second-attempt action was available in this replay. These are conditional recovery counts and cannot be compared as absolute solve rates to the main table.

Across two scoring draws per first-attempt case, restart solved 4/30, the grouped model solved 4/30 and hindsight solved 7/30. The latter improved cost per solve by 41.6%, entirely attributable to two problems, amc12a_2008_p4 and amc12a_2003_p1. The paired 95% interval spans 0% to 79.1%. Selecting actions by their first two observed outcomes gave 5/30, with all improvement on one theorem. That diagnostic uses extra samples whose costs are excluded. It is not a deployable efficiency result. All six draw partitions gave hindsight two or three extra successes here, while the grouped model never exceeded restart. Under perfect caching the grouped model actually lost one solve on the primary split.

## Future training pool and leakage controls

The cached [Lean-Workbook](https://huggingface.co/datasets/InternLM/Lean-Workbook) snapshot contained 25,214 rows representing 13,517 IDs. We read only IDs and formal statements, with no provided proofs, tactics, answers or proof status. We screened against all 244 validation and 244 test declarations using only statement text for exclusion. The test declarations came from the local Goedel miniF2F file. No test continuations, outcomes or test text are stored in the training pool. The screen normalizes whitespace, short variable names and numeric constants. It excludes template similarities at 85% against the benchmark and 94% within training using RapidFuzz ratio. It removed 357 benchmark-like and 1,429 additional similar entries. This conservative heuristic can remove distinct problems and cannot guarantee semantic separation, pretraining cleanliness or coverage of future benchmarks.

Lean 4.9 elaborated 11,287 of the remaining 11,731 declarations with only the expected unsolved-goal error. The five folds are keyed by normalized template. [The pool](runs/phase3a/workbook/statements.json) contains **statements only**. They have not been sampled or labeled for recovery, and header acceptance does not certify provability.

## Recommendation

Test the decision immediately after a first attempt on an independent, fixed development cohort. Compare one equally budgeted restart, exact continuation, and a cut suggested by Lean. Charge any online probes and measure actual cached compute and verification time. Keep the full cohort in the evaluation, with conditional analyses for failed and interrupted attempts. Require a reproducible improvement across problems and held-out draws before investing in a neural predictor. Keep the final benchmark sealed for evaluation.
