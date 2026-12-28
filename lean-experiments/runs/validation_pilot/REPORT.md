# Validation pilot for cost-aware proof retries

**Decision — hold large-scale confirmation.** Earlier branching creates genuine live retry opportunities. The original 768-token checkpoint has too few such events on this cohort to be a convincing primary demonstration. Variable GPU batch shapes changed conditional sampling probabilities on identical input IDs. A fixed layout passed the targeted checks and is the best candidate for a follow-up.

![Live failures and policy-specific recoveries](opportunities.svg)

## What ran

We used the same 50 development statements from screened Lean-Workbook fold 3 for Goedel-Prover-V2-8B and DeepSeek-Prover-V2-7B. A salted ordering excluded IDs and normalized templates from the prior manifests listed in [the frozen protocol](protocol.json). There were no replacements. The final miniF2F test split was untouched. Statement screening and deduplication cannot exclude semantic overlap or pretraining exposure. Sampling without replacement from this development pool does not establish the iid workload assumption for confirmation.

Both models used local BF16 weights on one RTX 4000 Ada GPU, the Phase 4 model-specific prompts, temperature 0.7, top 20 followed by top-p 0.95 and Lean 4.9.0. The four Goedel and two DeepSeek shards matched their pinned hashes. We used a segmented sampler that rebuilds exact token IDs at each boundary for originals, fresh references and siblings. The previous CPU Q8 results use a different numerical implementation. The initial GPU attempt stopped on a mask layout issue before recording any draws. We aligned the explicit causal and left-padding mask and reran. [Digests](digests.json) · [Generation log](gpu.log) · [Code](sample_gpu.py)

We generated two independent-seed root streams A and B, plus endings S and T from A's saved prefix at each nonterminal cut, even if A succeeded. EOS prefixes are absorbing. Each cut provides a four-outcome diagnostic block. A and B are shared across horizons, so **50 theorem units** per model are available for each comparison. The 300 model-cut records are dependent. We collected extra outcomes to check the proposed sequential rule offline. We did not execute a hard-budget confirmation campaign.

The two suffixes each have half the full output allowance. A policy can spend this on the original prefix only if it was live at the cut. The practical comparison below restarts on an already terminated failed original under both policies. Eligible means nonterminal at the cut and failed at the endpoint, regardless of the intermediate Lean verdict. The endpoint alone decides success. The original staged event occurs if A and B fail and either S or T succeeds. This rate π bounds the advantage of a selector knowing prefix and fresh failure probabilities under the exact model. An observed exclusive recovery need not be a predictable improvement.

## Results by theorem

| Model | Cut → horizon | Eligible | A solved | Restart total | Reuse with EOS fallback total | Live restart only | Live reuse only | Audit hits |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Goedel | 128 → 256 | 35 | 14 | 20 | 16 | 4 | 0 | 1 |
| Goedel | 256 → 512 | 22 | 23 | 27 | 27 | 1 | 1 | 1 |
| Goedel | 768 → 1,536 | 8 | 28 | 33 | 33 | 0 | 0 | 0 |
| DeepSeek | 128 → 256 | 16 | 32 | 32 | 33 | 0 | 1 | 2 |
| DeepSeek | 256 → 512 | 5 | 34 | 34 | 34 | 0 | 0 | 0 |
| DeepSeek | 768 → 1,536 | 1 | 34 | 34 | 34 | 0 | 0 | 0 |

Every total is out of 50. On Goedel at 128, one additional live failure was solved by both alternatives. The paired comparison on discordant pairs is 4 vs 0 (two-sided exact p=.125). The other comparisons give p=1. These are exploratory tests. Ties and tiny counts cannot establish equivalence. Goedel's apparent five-solve restart advantage over a policy that always retries a prefix at 768 disappears entirely with EOS fallback. All five recoveries were already terminal at the cut. DeepSeek's only exclusive suffix recovery came at the earliest cut.

At 128/256, 70% of Goedel and 32% of DeepSeek statements were eligible. Approximate pointwise 95% Wilson intervals under independent sampling are 56–81% and 21–46%. At 768/1,536 the corresponding fractions are 16% (8–29%) and 2% (0.4–10%). The short horizon also censored 31 Goedel and 7 DeepSeek originals, compared with 5 and 0 at the long horizon. A short horizon changes which proofs have time to finish.

**Holding the original endpoint fixed at 1,536** separates the availability of a prefix from the effect of reducing the endpoint. Of 22 failed Goedel originals, 21, 17 and 8 remained live at 128, 256 and 768. For DeepSeek the counts were 14, 5 and 1 of 16. These counts measure availability only. The 128 and 256 suffix probes ended at 256 and 512, respectively, so they do not measure suffix performance to 1,536. Testing that question would require a different cost comparison.

[Practical fallback comparison](fallback.csv) · [Fixed endpoint](constant_horizon.csv) · [All trials](theorems.csv) · [Pure two-suffix comparison](summary.csv) · [Routes](paths.csv)

## Sampler and implementation checks

* **Seed handling passed the recorded checks.** All 1,900 reserved seeds, including audit coins and unused terminal slots, were distinct. We regenerated the independent PCG64 streams from their recorded seeds, verified every active segment's first uniform, reconstructed its first token from the recorded top-20 logits, checked exact prefix IDs and token lengths, and tested for repeated initial streams. The first token of two independent draws can be identical. For example, 31 of 31 Goedel pairs at 256 matched against 30.81 expected conditional on the recorded probabilities. Across 38 [stream comparisons](streams.csv) using 6,400 reserved uniform pairs per comparison, irrespective of EOS, no same-position values matched exactly. The largest absolute Pearson correlation was .0250 (unadjusted p=.0453, unremarkable across 38 checks). These checks address seed separation and simple correlations. They cannot prove independence of outcomes or exclude effects of shared batch scheduling.
* **The two fresh roles merit a follow-up.** With DeepSeek, five theorems were solved only by A and none only by B at each horizon (exploratory paired two-sided p=.0625 at each). Four of the five were common to all horizons. These comparisons reuse root draws. Goedel had 4 vs 6, 3 vs 4 and 3 vs 5. These small counts can occur by chance. Randomize which fresh stream is designated A before sampling and check role symmetry on independent development draws. See the [fresh comparisons and eligibility intervals](fresh.csv).
* **Fixed-shape repeats passed.** All 11 same-seed duplicates matched over the first 12 generated tokens. Nine of 11 different-seed pairs also matched over this short window. This is consistent with concentrated distributions. In 132 teacher-forced positions across the 11 cases, replacing the custom cache with the standard Transformers cache at matched shape changed zero conditional distributions. Changing unrelated neighboring inputs at fixed shape also changed zero.
* **Variable shapes failed the exact-law assumption.** At the first token after the cut, there were two unequal sibling-pair distributions among 375 comparisons, both from the same DeepSeek prefix at 128 on lean_workbook_plus_29081. Identical input IDs in the original and first sibling assigned token 1107 probability 5.431%, while the second sibling assigned it 10.500%. A 2 × 2 replay with batch sizes 13 and 15, widths 448 and 504, and both identical and perturbed neighbors reproduced the effect of width at either batch size. This cannot be attributed to a different random seed because the discrepancy precedes sampling. The affected T was unused by that trial's realized ASB audit route. That does not establish fidelity at unrecorded steps.
* **A workable fix emerged.** With the same three-slot geometry and identical input at each prefix, the first-token laws agreed within all 125 nonterminal model-cut blocks. Repacking into that geometry changed the first-token law relative to production on 4 of 84 Goedel and 2 of 41 DeepSeek prefixes. Keep layout deterministic as a function of prompt and cut only. Lock batch size, padding, backend, dtypes and reset schedule for all roles. Fill inactive slots rather than resizing based on verdicts. A one-position check does not validate a full path.
* **Full saved suffixes passed a targeted fixed-layout regression.** We forced each original suffix to its recorded end in four identical slots, rounding the prompt plus prefix length up to a multiple of eight. The 11 short-control cases and the affected DeepSeek prefix contributed 2,330 token positions across 12 paths. All four slots agreed on ordered top-20 IDs and scores at every position. Two paths differed from the variable-layout pilot at their first position. The [replay](path_regression.csv) tests within-batch role symmetry on identical forced inputs. It cannot retroactively correct the pilot or guarantee independence under a live branching schedule.
* **Cache continuation needs its own target definition.** Changing batch size changed 9/132 teacher-forced distributions, adding 32 pad positions changed 6/132, and processing the last prompt token separately changed 7/132. The latter changed the sampled token under the same uniform at two positions. Define fresh candidates with the same segmented resets as the suffix implementation. Avoid extrapolating to uninterrupted decoding without additional checks.

[Sampler statistics](sampler.csv) · [Short replay controls](controls.csv) · [Teacher-forced comparisons](teacher.csv) · [Controlled padding replay](deepseek/drift.json) · [Goedel fixed-shape results](goedel/shape.json) · [DeepSeek fixed-shape results](deepseek/shape.json)

## Verifier and compute

We verified 391 unique Goedel and 214 unique DeepSeek theorem-token endpoints, including intermediate checks. Exact duplicate endpoints shared a verdict. The guard, concurrent execution, state reuse and timeout recovery tests all passed. Worker limits counted as unsolved, with separate uncertainty analysis. Five distinct Goedel endpoints on two statements reached the 45-second and then 180-second worker limits. These account for about 62.5% of Goedel's summed first-pass checking time. The two IDs are lean_workbook_plus_4582 and lean_workbook_plus_54477. DeepSeek had no worker limits. Resource failures are unsuccessful under the defined verifier. No missing declaration audit was observed. Separate Lean resource errors occurred on four Goedel and three DeepSeek endpoints. They count as failures under this verifier.

The second pass rechecked 248 endpoints (141 Goedel, 107 DeepSeek), including all 175 successes, all five worker limits and 68 other endpoints selected by hash. All 248 verdicts agreed. Every successful proof had identical extracted text and axiom audit in the second pass. This checks reproducibility in this environment. Wall-clock timeouts can still vary with load.

Varying the five worker-limit outcomes while preserving identical endpoint labels gives a Goedel 256 reuse-minus-restart difference with fallback between −1 and +1 solve, and at 768 between −1 and 0. The staged event at Goedel 256 can be 1 or 2 of 50. Other staged counts are unchanged. All uncertainties are pointwise by cut. Repeated views of the same timeout are one unknown.

The production batches emitted 78,529 Goedel and 29,130 DeepSeek output tokens, excluding diagnostic replays. They processed 218,556 and 106,312 nonpadding prefill tokens. Combined synchronized batch times were 86.8 seconds of prefill and 1,042.2 seconds of decode including sampling and padding overhead, excluding setup and extra controls. They are not serial policy runtimes. The [cost replay](costs.csv) assumes the same segmented rebuild schedule and counts actual branch tokens, including EOS. It also sums stored unique verification times within each policy and theorem. Realized wall time depends on scheduling and cache reuse. At Goedel 128 the fallback policy saved 9.52 generated tokens per theorem versus restart but added 83.24 prefill tokens and 0.50 Lean checks. The half-cost assumption is justified only for the fixed output caps.

[Runtime totals](profile.csv) · [Endpoint rechecks](audit.csv) · [Verifier tests](verifier_tests.log)

## What this means for a confirmation study

The sibling-first audit uses A and S. If both pass, stop. If both fail, use T and check B only on T success. If A and S split, check B. A B success stops without a hit. On B failure, count a hit with probability 3/4. In the remaining 1/4, use T and hit on T failure. Under the model the hit probability is 1.5π. All five possible call sequences occurred across the 300 records (AS 161, AST 132, ASB 5, ASBT 1, ASTB 1). We also enumerated all binary outcomes and coin values on a grid of probabilities to check the hit and cost formulas. The replay averaged 1.66–1.91 fresh-cap equivalents and 2.32–2.76 calls per theorem. The full diagnostic protocol costs more.

Even under the ideal iid model, zero hits in 50 gives a one-sided 95% upper bound of 3.88% on π after dividing by 1.5. One hit gives 6.09% and two give 8.04%. The pilot cannot establish either the 1.1% planning condition or a two-point guarantee. Treat these calculations as illustrative, given the numerical drift, development sampling and repeated cuts. The [theory audit](../branching/audit/AUDIT.md) concerns a fixed binary test family and a defined oracle selector, not arbitrary repair.

1. Before scaling, implement fixed layouts in the live sampler and extend the saved-path regression to mixed inputs and the actual stopping schedule. Compare the full conditional distribution or retained top-p probabilities step by step across A/S/T roles, cache resets and neighboring inputs. Prespecify deterministic failure handling and resource limits, and automate axiom rechecks. Do not change a trial's execution geometry in response to its outcomes.
2. Use 128/256 as a candidate early stress condition for both provers. It offers real opportunities for retention but also censors longer proofs. Keep 768/1,536 as a terminal-heavy comparison. Consider an intermediate half-horizon on new development data before freezing a primary workload. If comparing earlier cuts at the same final horizon, derive a new cost-matched action set.
3. Draw fresh theorem units from the declared target distribution with a justified iid or finite-population analysis. Freeze all statistical choices and handle multiple claims. Report both live-conditional effects and overall coverage, plus prefill, output and verifier costs. Reserve the independent test split. No confirmation study was started.

## Reproduction

From the project root, read the saved artifacts with the commands below. They do not run models.

    python3 -B runs/validation_pilot/analyze.py
    python3 -B runs/validation_pilot/paired.py
    python3 -B runs/validation_pilot/diagnose.py
    python3 -B runs/validation_pilot/diagnostics_extra.py
    python3 -B runs/validation_pilot/plot.py
    python3 -B runs/validation_pilot/validate_results.py

The pilot was frozen by freeze.py, generated by sample_gpu.py and verified by check_lean.py. early_lean.py allowed the same DeepSeek verification to run concurrently with Goedel rechecks. The serial verifier skips previously saved results. integrity.py checks local weights. controls_gpu.py, shape_test.py and path_regression.py only perform teacher-forced diagnostics using saved token sequences. The raw artifacts include the exact input hashes, RNG seeds, first-step logits and verifier outputs.
