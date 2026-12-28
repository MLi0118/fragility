# Readiness for confirmation

**Ready for the prespecified 128/256 audit.** All 48 ordered development decisions reproduced. No live verdict was unresolved. The 24-statement follow-up per model has insufficient power for the two-point claim. Keep the earlier 64 cut exploratory, since it recovered proofs that a later cut missed.

## Scope

The bounded follow-up used 24 new Lean-Workbook fold 3 statements per model, paired across Goedel-Prover-V2-8B and DeepSeek-Prover-V2-7B. The previous 50-statement pilot was used for verifier regression only. No confirmation schedules, confirmation trials or final miniF2F test generations were created. The fixed-layout follow-up added an earlier 64-token reset. The sampler and verifier differ from the first pilot. Keep their results separate.

The [protocol](DESIGN.md) fixes 805 independent theorem draws **with replacement** per model from [1,888 screened fold 4 statements](population.json). This is the finite workload being studied. Each occurrence gets fresh randomness and its own verification. The 805 draws can include repeated statements. The [environment check](environment.log) found no ID or normalized-template overlap with the 24 development cases or prior Workbook IDs in 23 local manifests. The filter limits both tokenized prompts to 512 tokens. It cannot identify all paraphrases or training contamination.

The primary question is whether a perfect selector can gain two percentage points of overall solve probability over always restarting after failure. The only alternative is two independently sampled suffixes from a single saved prefix at token 128. The horizon is 256. This leaves one fresh attempt or two endings of 128 tokens in the retry budget. The result applies to the fixed decoder and resource-bounded Lean judge. It does not imply universal optimality, a wall-clock advantage or negligible gains conditional on an individual live failure.

## What happened at the earlier checkpoint

All direct comparisons share the same original attempt capped at 256 tokens. An eligible failure is still generating at the indicated cut and fails at 256. Both policies can restart after an already terminal failure. Totals include originals solved on the first try. Complete diagnostic blocks supply the unrequested outcomes after the live audit has completed. They do not count toward confirmation.

| Model | Cut | Fresh retry cap | Eligible | Restart solved | Reuse with fallback solved | Only restart | Only reuse |
|---|---:|---:|---:|---:|---:|---:|---:|
| Goedel | 64 | 256 | 18 | 8 | 8 | 1 | 1 |
| Goedel | 64 | 192 | 18 | 7 | 8 | 0 | 1 |
| Goedel | 128 | 256 | 17 | 8 | 6 | 2 | 0 |
| DeepSeek | 64 | 256 | 12 | 12 | 13 | 0 | 1 |
| DeepSeek | 64 | 192 | 12 | 12 | 13 | 0 | 1 |
| DeepSeek | 128 | 256 | 10 | 12 | 13 | 0 | 1 |

At cut 64 a 192-token suffix fits once inside a retry allowance of 256, leaving 64 unused. The 192-cap comparison uses a truncated fresh reference for equal nominal retry cost. At cut 128 the same 256 allowance funds two complete endings. The control with one shorter fresh attempt changes the comparator. No row has enough discordant pairs to distinguish these policies reliably. Each row uses the same 24 development statements per model.

On Goedel, lean_workbook_plus_54224 was recovered at 64 even though the original, the fresh reference and both 128 endings failed. A different statement was solved only by restarting when comparing against 64 under the 256 allowance. This demonstrates that the chosen action set matters. It gives no evidence that a deployed controller could predict which action would work. The DeepSeek comparison at 128 had one reuse-only recovery. Claiming restart dominates arbitrary checkpoint selection would go beyond this design. [Paired results](paired.csv) · [Per-statement records](details.csv)

## Sampler and online audit

The [decoder](fixed.py) always uses 12 slots, masks unused space and rebuilds the KV cache at each boundary. The widths at starts 0, 64 and 128 are 512, 576 and 640. Each segment records an input hash, output IDs and a digest of the ordered top-20 IDs and scores at every step. A fresh role swap is chosen per index. Subsequent segments use their own seed. Terminal prefixes are absorbing. The controller runs on verdicts as they arrive by stage. Each batch of diagnostic calls comes only after its live decisions are saved.

We repeated every required, nonabsorbed random stream under a different batch composition. All 198 segment inputs, complete sampled paths and digests of ordered top-20 scores and IDs matched across 16,168 token positions. Of those segments, 175 moved to a different slot. The 104 Goedel segments covered 9,545 positions and 94 DeepSeek segments covered 6,623. All 211 within-case pairs with a common segment input gave equal first-token probabilities, including the extra diagnostics. [Summary](metrics.csv) · [Goedel replay](goedel-replay.json) · [DeepSeek replay](deepseek-replay.json)

Both original and reference fresh draws used different streams on all 48 model-statement pairs. No two complete fresh token sequences matched. Goedel solved 6 versus 8 with the two fresh roles, with two discordant pairs favoring the reference. DeepSeek solved 12 versus 11, with one discordant pair favoring the original. Role assignments swapped in 8/24 and 13/24 trials. Across ten reserved-uniform comparisons of 1,536 pairs each, absolute correlations were below .029. At 128, the Goedel original and first sibling shared the next token 18 times in 20, compared with 17.81 expected under independent sampling. Similarity alone is a weak test. These checks support the implementation and cannot prove conditional independence. [Random streams and collisions](independence.csv)

In 214 directly checked endpoint calls, including diagnostic completions and excluding absorbed copies and the separate short-reference control, both workers agreed. Four reached the deterministic Lean resource limit. With original options, one DeepSeek sibling was restored on an already successful original. This does not change a policy recovery or hit. The other three remained unsuccessful. None of the required live decisions had an unresolved verdict.

The online and offline decisions matched on all 48 cases. Goedel had 0 hits and DeepSeek had 1. Goedel used no live reference calls in these two batches. Its references were collected later for diagnostics. The rare four-call routes were exercised by scripted tests and in earlier pilot data, not by the 48 live audits. A small sample cannot validate every possible execution path on hardware.

## Verification and cost

The [judge](judge.py) uses 50,000 Lean heartbeats and a recursion depth of 1,000. These computational limits define failure under this verifier. Physical resource failures and ambiguous execution such as watchdog, inconsistent success recheck or missing audit consume a hit if required. They cannot supply evidence favoring a pass. Success requires the original guarded parser and an allowed-axioms audit, repeated on a separate worker. A severe implementation failure halts the run. The argument for conservative handling assumes a well-defined ideal verdict and no effect of the error on other proof draws.

Two workers agreed on all 180 old regression endpoints. The five prior wall-clock timeouts became four Lean resource failures and one incomplete proof. Of 175 prior successes, 78/86 Goedel and 83/89 DeepSeek still passed. Fourteen previously accepted proof endpoints lost credit at this lower computational limit. These are endpoints, some for the same statement. In a separate higher-limit check at 100,000, three old timeouts again exceeded the 30-second guard, while two tested successes returned. [Stress check](compare.log)

Rescoring all the original 128/256 pilot endpoints at 50,000 reduced both policies by one solve on each model. The pairwise differences stayed at +4 for Goedel restart and +1 for DeepSeek reuse. The respective audit counts stayed at 1 and 2. These are development sensitivities. The original pilot still used variable shapes. [Rescored data](old_pilot_limits.csv)

Live required calls charged 45 full-draw equivalents on Goedel and 43.5 on DeepSeek across 24 trials each. The two audits emitted 9,545 and 6,623 output tokens. Synchronized prefill, decoding, verification and success rechecks extrapolate to about 1.2 hours per model for 805 trials on this RTX 4000 Ada. Two batches per model are a weak basis for timing. This estimate excludes loading, hashing, diagnostic calls, additional logging, abnormal stalls and unrelated machine load. Data-dependent branching, parallel occupancy and early stopping can change it substantially. [Cost accounting](costs.csv)

## Statistical and implementation checks

The primary Goedel test uses the [audited sibling-first rule](../branching/audit/AUDIT.md) with up to 1,650 fresh output allowances. A hit counts against certification. Ordered passage requires 789 completed clean trials before the 17th hit or budget exhaustion. The cap is 422,400 reserved output tokens per model. All calls are charged even for early EOS. Diagnostic and replay calls in this development study are separate. DeepSeek is a fixed-sequence replication. Only claim formal replication if Goedel and DeepSeek pass. This order allows each test to use .05. A negative result is inconclusive.

[Scripted tests](tests.log) covered 224 decision, censoring and unresolved cases, 289 exact rational probability combinations, and five full-length ledger scenarios. A separate reader rederived the decisions, including the 16/17-hit boundary and a cap reached at exactly 3,300 half-units. The fake ledger tests use scripted labels, with separate real-trace tests of the [integrity checks](guard.log). Every group reserves worst-case cost before launch, except for final singleton trials checked call by call. Extra calls in a decisive batch remain charged. The offline guard accepted the live development groups and detected all ten deliberately corrupted examples.

The one-sided false certification probability is at most 4.975% under the assumptions. The prior lower power bound of 81.62% requires the exclusive-success rate π to be at most 1.1% and the ideal execution assumptions to hold. Treating unknowns as hits protects size but can reduce power. At π=1.5% the ideal uncapped pass probability is only 36.3%. These are planning scenarios, not pilot estimates. Even zero live audit hits in 24 independent trials would give a one-sided 95% upper bound near 7.82% on π using the 1.5 multiplier. [Power scenarios](power.csv)

## Artifacts

[Reproduction and operation](README.md) · [Frozen local digests](lock.json) · [Study runner](run_study.py) · [Independent recount](review_study.py) · [Development manifest](dev.json) · [Earlier pilot](../validation_pilot/REPORT.md)
