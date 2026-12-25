# Phase 2B · miniF2F validation pilot

**Hold predictor training.** We got one reproducible fragile-step label from 60 initial attempts. It was the first step. The most interesting repair was excluded by the definition of a fragile step.

## Protocol

We used the first 30 problems in the previously fixed miniF2F validation order, including the four previously debugged examples. The held-out test set was excluded. Five development folds group all descendants by theorem. We did no fitting. This is exploratory evidence and cannot rule out pretraining exposure.

The GPU was occupied. We used a local Q8_0 conversion of Goedel-Prover-V2-8B with llama.cpp on CPU. Keep these results separate from BF16 Transformers measurements. Two samples per theorem, 1,536 new tokens per sample, temperature 0.7, top-k 20 and top-p 0.95. The CPU runner used 24 slots, 10 threads, 3,328 context tokens per slot and about 19 GiB resident memory. It reuses identical prefills across batched continuations. We logged 348 distinct seeds. Hardware, scheduling and changes to batch composition can affect reproducibility.

Lean 4.9 checked the fixed statements and audited successful theorem dependencies. A worker timeout triggered rechecking of saved outputs. The retry allowed up to 120 seconds for a timed-out verification without changing the Lean heartbeat settings. No generation was replaced. The 1,536-token cap, cohort and precision all differ from the earlier CPU check, so this is not a controlled comparison.

## Initial generation

| Outcome | Attempts |
|---|---:|
| Verified | 34 |
| Complete Lean failure | 8 |
| Unfinished at cap | 13 |
| Extra response | 3 |
| Malformed at cap | 1 |
| Lean resource limit | 1 |

At least one initial proof passed on 20/30 theorems. There were 14 actual cap hits, including the malformed continuation ending in a partial Unicode character. All eight eligible failures were multi-step with mapped diagnostics. They cover six theorems, three of which already had a successful sibling. Thus only three of the ten unsolved problems would have a repair candidate after a two-attempt batch under this eligibility rule.

Initial generation used 45,865 output and 14,060 input tokens in 3,673 seconds to the last output (12.5 generated tokens/second including setup). The 288 probes used 105,853 output and 164,112 logical input tokens. Logical counts charge each prompt separately even when the decoder physically shares work.

## Label yield and the scope of the diagnostic

We sampled eight continuations at each of 32 restart or retained-prefix positions. The endpoint of a complete failed proof was fixed to zero without sampling. Continuation caps were twice the removed suffix tokens, clipped to 256–2,048. Binary and exhaustive search shared primary draws. Fresh batches retested both sides of two candidate boundaries (32 draws).

| Disposition | Attempts |
|---|---:|
| No success from restart or any tested prefix | 3 |
| Resource errors made the probe evidence incomplete | 2 |
| Recovery returned at a later prefix | 1 |
| Boundary changed on fresh sampling | 1 |
| Accepted | 1 |

The two comparable searches agreed on step 1, with only one surviving fresh checks. This cannot establish binary search reliability. The accepted case, mathd_numbertheory_30 attempt 0, had 5/8 and 7/8 restart successes versus 0/8 twice after step 1. The current guard rejects a whole eight-draw probe if any draw has a Lean resource error, even when some other draws succeed. This is conservative. A future prospective rule should distinguish positive witnesses from uncertainty about negative cases.

The algebra divisibility problem ending in xypzp6dvdx3y3z3 gave 0, 0, 2, 0 successes at prefix lengths 0, 1, 2, 3. Both successful suffixes were distinct and passed the axiom audit. The observation is compatible with sampling noise. Zero in eight is not a proof of impossibility. This example motivates studying the value of a prefix directly without conditioning on a successful restart.

A separate Lean trace inspection found a median of 22 distinct tactic-start lines versus 3.5 top-level steps. The first step contained more than half the body lines in 4/8 cases. Lean's first reported error mapped to the first macro-step in 6/8. Trace-based counts are diagnostics only. No label was changed by this analysis.

## Exploratory repair replay

We replayed all eight complete failures, without conditioning on label acceptance. Each of two directions used four primary draws per action to select the lowest-cost successful action, defaulting to restart, then the other four to score it. The hindsight column chooses using the scored outcomes themselves. It is optimistic by construction. Each episode can use up to four draws of a single action. The 16 episodes share the same eight initial failures and are not independent theorems.

| Additional prompt + output token budget | Restart | Hindsight | Selection on separate draws |
|---:|---:|---:|---:|
| 512 | 1/16 | 1/16 | 1/16 |
| 1,024 | 2/16 | 2/16 | 2/16 |
| 2,048 | 4/16 | 5/16 | 4/16 |
| 4,096 | 7/16 | 8/16 | 7/16 |

At 4,096 the split-draw comparison spent exactly the same 47,705 total token units as restart. In a post-hoc check of all 70 ordered four-versus-four partitions, 62 tied and eight gained one solve. All gains came from one theorem. These reused partitions are not independent replications. Across the smaller budgets all 70 tied on solve count. Charging the prompt once per action instead of on each retry also gave no split-draw solve gain with the original split.

The replay excludes initial generation, action selection, verification and model training costs. It uses action-specific labeling caps, counts verified completion only when all logged tokens fit, and does not simulate unobserved attempts. Its budget is a proxy, not FLOPs. It estimates neither end-to-end speedup nor statistical significance. A model that has to pay for four probes per action would face greater costs.

## Decision

Keep the initial split, prompts, exclusions and labels frozen. Next, compare top-level and nested tactic boundaries on a new development cohort. Test whether the probability of verified completion per unit of compute predicts when to branch. Use separate draws for action selection and scoring, and record all outcomes including resource failures. Measure the incremental value of repair after the initial batch, with a restart option on every theorem. Recheck on the intended BF16 backend before drawing performance conclusions. Do not train or tune using test problems.

## Artifacts

- [Run manifest](runs/phase2b/manifest.json), [all initial attempts](runs/phase2b/attempts.json) and [labels](runs/phase2b/labels.json)
- [Analysis](runs/phase2b/analysis.json), [split sensitivity](runs/phase2b/sensitivity.json) and [segmentation](runs/phase2b/segmentation.json)
- Raw generations and matching Lean checks are under runs/phase2b. The runs and runtime directories are ignored by version control.
