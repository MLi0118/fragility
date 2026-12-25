# Do failed Lean proofs tell us where to search next?

**Recommendation — pause repulsive generation and flow matching.** Exact copies were rare. Many attempts opened alike, including successful retries. A mixed pool showed a meaningful advantage over uniform selection, but switching models after a failure captured essentially the same gain. No text-based policy demonstrated superiority to all the practical controls.

[Explore the tables offline](tables.html) · [All runs](inventory.csv) · [Policies](policies.csv) · [Direct comparisons](pairwise.csv) · [Within-problem tests](core.csv) · [Oracle](oracle.csv)

This is exploratory reuse of existing development data. All scores are computed from archived verifier results. No new proofs, verifier outcomes, hidden states, learned scores or generation interventions were created. Neither the synthetic Qwen run nor a separate 22 vs 19.69 reranking file was identified. These data test the proposed mechanism independently of those numbers.

## 1. What the archive can support

The scan covered 10,021 JSON/JSONL files under the project, excluding this output directory. The sibling proof_fragility directory was absent. The audit checked 8,379 archived file hashes, checked raw and verification associations, and decoded stored token IDs for the main runs. The 3,690 stored outputs include smoke tests and conditioned suffixes. Verification replays, clipped endpoints and derived reports do not add generations. See [file manifest](files.csv), [scan](scan.log), [attempt features and status](attempts.csv) and [full inventory](inventory.csv). No historical run was modified.

All listed samplers used temperature 0.7, top-k 20 and top-p 0.95. G denotes Goedel-Prover-V2-8B, D denotes DeepSeek-Prover-V2-7B. Runs use Q8 except BF16 for CPU smoke and 3C. Valid is miniF2F validation. Both means 120 Valid and 120 Lean Workbook problems for initial Phase 4 pools. The miniF2F test split remains unused. Rates below are percentages. Pass@1 averages the fraction solved per problem. Pass@M is observed coverage. The inventory also gives draw-weighted rates, the exact M histogram, caps, status counts and all subgroup and derived views.

| Stored pool | Model / data | Problems | M | Mixed | Pass@1 | Pass@M |
|---|---|---:|---:|---:|---:|---:|
| CPU smoke | G Valid | 4 | 2 | 1 | 37.50 | 50.00 |
| 2B initial | G Valid | 30 | 2 | 6 | 56.67 | 66.67 |
| 2B primary restart | G Valid | 6 | 8 or 16 | 4 | 26.04 | 66.67 |
| 2B primary repair | G Valid | 6 | 8–64 | 1 | 1.39 | 16.67 |
| 2B fresh restart | G Valid | 2 | 8 | 1 | 43.75 | 50.00 |
| 2B fresh repair | G Valid | 2 | 8 | 0 | 0 | 0 |
| 3A restart | G Valid | 15 | 4 | 4 | 15.00 | 33.33 |
| 3A continue | G Valid | 9 | 4 or 8 | 1 | 16.67 | 22.22 |
| 3A nested | G Valid | 14 | 4 or 8 | 2 | 10.71 | 21.43 |
| 3A backoff | G Valid | 5 | 4 or 8 | 1 | 15.00 | 20.00 |
| 3A top | G Valid | 6 | 4–32 | 1 | 0.52 | 16.67 |
| 3B restart | G Workbook | 44 | 5 | 12 | 21.36 | 36.36 |
| 3B continue | G Workbook | 26 | 4 | 3 | 26.92 | 34.62 |
| 3B nested | G Workbook | 12 | 4 | 1 | 4.17 | 8.33 |
| 3B top | G Workbook | 13 | 4 | 2 | 11.54 | 23.08 |
| 3C | G Workbook | 400 | 2 | 50 | 67.25 | 73.50 |
| 4 standard | G Both | 240 | 2 | 27 | 63.96 | 69.58 |
| 4 standard | D Both | 240 | 2 | 15 | 70.625 | 73.75 |
| 4 concise | G Both | 240 | 2 | 26 | 63.33 | 68.75 |
| 4 keep / new | G selected | 51 each | 2 | 4 / 4 | 19.61 / 5.88 | 23.53 / 9.80 |
| 4 keep / new | D selected | 9 each | 2 | 0 / 0 | 22.22 / 11.11 | 22.22 / 11.11 |

The single-draw CPU suffix smoke and 3B initial sets appear in the inventory only. The most useful same-prompt restart pool is **3B.restart**, with five independent 768-token draws on each initially unsolved problem. The fifth was originally used for a timing control. Excluding it gives 3B.four. The known first failure is excluded from both. The 3A restarts have a 1,024-token cap. Older cut experiments mix prompts or caps on selected problems, so their estimates are descriptive. A continuation includes its inherited text for similarity and charges only newly drawn tokens.

**Additional overlapping views** reuse the same theorems. Never add their sample sizes.

- 4.goedel.retry3 and 4.deepseek.retry3 combine the independent B stream clipped to 768 with two extra 768-token restarts on problems where A was still live and unsuccessful. Five Goedel problems and zero DeepSeek problems are mixed. The retry4gate and 3B.with_gate views include an outcome-selected failure and are unsuitable for unbiased ranking claims.
- 4.prompt4 combines standard and concise Goedel. 4.portfolio4 combines standard G and D. 4.portfolio6 adds concise G. Each view has 240 tasks and respectively 52, 59 and 74 mixed tasks. The concise prompt reused standard Goedel seeds. In the six-draw pool Goedel has twice DeepSeek's representation. A random pair can therefore overuse one prover. The main Phase 4 and 3C streams allow 1,536 tokens.
- With M = 2 only B = 1 qualifies. Failure-driven diversity has no second choice in those pools. The large same-prover samples also cannot supply one pass and two failures on the same problem. Claims about that mechanism must rely on the smaller restart sets or the constructed pools.

## 2. Repetition after failures

The denominator is the number of draws with at least one earlier comparable failure in stored index order. The order is a replay convention. We also report the analytic ratio of expected repeat hits to opportunities under uniform reordering. The audit considers the full pool even if an earlier attempt already succeeded. Short or empty outputs can lack a comparable tactic. Raw includes the unedited generated response and any fixed prefill or inherited prefix. Normalization removes terminal protocol markers, comments, blank lines and whitespace between lexical tokens. Different comments with no remaining code can collide.

| Pool | Exact | Normalized | Same skeleton | First head | First two | TF-IDF mean / median / p90 | Tactic Jaccard mean / median / p90 |
|---|---:|---:|---:|---:|---:|---|---|
| 3A restart | 0/41 | 0% | 0% | 100% | 77.5% | .747 / .804 / .933 | .632 / .611 / .925 |
| 3B restart | 0/152 | 3.95% | 3.01% | 91.7% | 75.9% | .737 / .808 / .956 | .615 / .600 / 1 |
| 3C | 0/130 | 0.77% | 1.63% | 80.5% | 56.1% | .749 / .825 / .969 | .643 / .636 / 1 |
| 4 G | 0/86 | 1.16% | 1.22% | 84.1% | 60.5% | .727 / .794 / .966 | .647 / .634 / 1 |
| 4 D | 0/71 | 1.41% | 8.45% | 80.3% | 57.7% | .663 / .734 / .972 | .624 / .633 / 1 |
| 4 concise | 0/84 | 2.38% | 2.44% | 82.9% | 54.3% | .710 / .805 / .952 | .627 / .667 / 1 |

Similarity summaries use all comparable within-problem pairs. The three standard 3C and 4 pools had zero raw duplicates even among **all 880 pairs**, so changing order cannot create them. The 287 ordered retries had three normalized repeats. These are descriptive counts across overlapping tasks. The synthetic 78% was measured under different conditions and pool depth.

| Pool | Normalized FF / FP | Skeleton FF / FP | Same opening FF / FP |
|---|---|---|---|
| 3B restart | 6/133 · 0/19 | 4/119 · 0/14 | 108/119 · 14/14 |
| 3C | 1/106 · 0/24 | 2/100 · 0/23 | 80/100 · 19/23 |
| 4 G | 1/73 · 0/13 | 1/69 · 0/13 | 57/69 · 12/13 |
| 4 D | 1/63 · 0/8 | 6/63 · 0/8 | 50/63 · 7/8 |

FF means another failure after a failure. FP means a pass after a failure. The standard prompt encouraged intermediate have claims. Shared openings, theorem vocabulary and tactic sets provide weak evidence about mathematical strategy. A passing retry often used the same opening. The text measures cannot establish semantic equivalence.

[Ordered retries by outcome](ordered_retries.csv) includes a completed-only sensitivity. [All pair summaries](repetition.csv) also includes unordered FF and FP, which use each eligible pair once regardless of order. [Problem summaries](repetition_problem.csv) retain individual distributions.

## 3. Does diversity buy more solves?

Expected solves with **two submissions**, stopping on success. Fractional counts average random initial draws and ties. MMR here uses a crude completion and text-quality proxy at weight 0.5. No trained value model was available for these pools.

| Pool | Random | Normalized dedup | Skeleton dedup | TF-IDF | Edit | Jaccard | Head bigrams | Short | Long | Proxy | MMR | Ceiling |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3A restart / 15 | 3.33 | 3.33 | 3.33 | 3.75 | 3.12 | 2.58 | 3.00 | 5 | 2 | 4.50 | 4.25 | 5 |
| 3B restart / 44 | 12.40 | 12.70 | 12.38 | 12.15 | 13.05 | 12.32 | 13.08 | 16 | 9 | 15.20 | 15.05 | 16 |
| G two prompts / 240 | 167.50 | 167.67 | 167.63 | 166.25 | 167.00 | 167.46 | 168.33 | 168 | 162 | 168.50 | 167.42 | 175 |
| G + D / 240 | 178.17 | 178.17 | 178.33 | 180 | 179.33 | 179.79 | 180.67 | 177 | 169 | 180 | 181 | 185 |
| G + D + concise / 240 | 175.40 | 175.50 | 175.56 | 178.67 | 178.19 | 179 | 180.01 | 179 | 163 | 178.17 | 181.67 | 187 |

| Pool and rule | All solved | Mixed solved | Difference vs random, points [95% CI] | Paired p | Submissions / solve | Selected tokens / solve |
|---|---:|---:|---|---:|---:|---:|
| 3B random | 28.18% | 8.40/12 | 0 | 1 | 6.34 | 3,571 |
| 3B TF-IDF | 27.61% | 8.15/12 | −0.57 [−3.41, 2.95] | .844 | 6.47 | 3,688 |
| 3B shortest | 36.36% | 12/12 | +8.18 [3.41, 13.86] | .002 | 4.63 | 2,155 |
| 3B MMR | 34.20% | 11.05/12 | +6.02 [1.59, 11.36] | .012 | 4.98 | 2,574 |
| Six-draw random | 73.08% | 62.40/74 | 0 | 1 | 1.83 | 893 |
| Six-draw TF-IDF | 74.44% | 65.67/74 | +1.36 [0.04, 2.76] | .049 | 1.80 | 848 |
| Six-draw shortest | 74.58% | 66/74 | +1.50 [−0.89, 3.81] | .218 | 1.74 | 388 |
| Six-draw MMR | 75.69% | 68.67/74 | +2.61 [1.18, 4.13] | .0004 | 1.75 | 693 |
| Six-draw switch model | 75.47% | 68.13/74 | +2.39 [1.36, 3.53] | <.0001 | 1.78 | 776 |

**The stronger controls change the interpretation.**

- In 3B, just preferring outputs with an end token scored 15.20. Shortest beat that by 1.82 points [0, 4.77], p = .50. It appears much of the length advantage comes from completion. The four-restart sensitivity also reached 16 with shortest and only 12.33 with TF-IDF versus 12.83 random.
- In the six-draw pool, MMR gained 2.57 points over normalized dedup [1.14, 4.10], 7.78 over longest [4.03, 11.88] and 1.46 over proxy alone [0.31, 2.65]. Against shortest the difference fell to +1.11 [−0.76, 3.19], p = .313. Against switching it was +0.23 [−0.71, 1.27], p = .692. A random shared first draw followed by MMR yielded 180.33. No main reranking gain over random survived the conservative full policy-table Holm correction.
- **Fix the prover schedule first.** In the balanced G + D pool, randomly taking one from each prover gave 181.25 vs 178.17 uniform, +1.28 points [0.73, 1.91]. Against two DeepSeek draws (177) it gained +1.77 [−0.52, 4.27], p = .179. It scored 94.75 vs 90 on Workbook and 86.50 vs 87 on Valid. Forcing a switch and using TF-IDF to select the second draw changed the result by −0.10 points [−0.62, 0.42]. In the six-draw pool that incremental change was −0.05 [−0.68, 0.52]. No tested distance clearly improved over a random second draw from the other prover. Choosing one per prover ahead of time gives identical two-call coverage, so this gain requires no feedback about the failed proof.
- **At B = 4**, 3B random, TF-IDF and MMR scored 15.20, 15.00 and 16.00 of 44. The six-draw scores were 184.53, 185.33 and 185.67 of 240. MMR gained 0.47 points [−0.22, 1.17], p = .203. B = 8 is available only for tiny historical pools with more than eight attempts.
- **Logged confidence** exists only in 3C. At B = 1, taking the lowest mean sampled-token negative log probability solved 262/400 versus 269 expected random and 277 shortest. The NLL difference was −1.75 points, p = .064. M = 2 leaves no informative test of NLL plus diversity. This says very little about a trained soundness estimator.

[All budgets and costs](policies.csv) · [Policy versus each control](pairwise.csv) · [Switch comparisons](controls_switch.csv) · [Switch with text selection and EOS controls](specific.csv) · [Dataset comparisons](stratified.csv)

## 4. Are winners farther away?

For each problem, compare all pass–failure pairs (FP) with distinct failure–failure pairs (FF). Require a pass and two comparable failures. Each problem has one vote. The table gives 100 × mean similarity, with the paired difference FP minus FF. Negative favors repulsion. The last two columns hold the first failure fixed and compare candidates generated by the same prover and prompt as each other. A failed anchor may itself come from a different source.

| Pool | Metric | Problems | FP | FF | Difference [95% CI] | p | Matched-source n | Matched-source difference [95% CI] |
|---|---|---:|---:|---:|---|---:|---:|---|
| 3A restart | TF-IDF | 4 | 69.58 | 68.81 | +0.77 [−5.93, 7.52] | .750 | — | — |
| 3B restart | TF-IDF | 8 | 73.16 | 70.27 | +2.88 [−2.16, 8.41] | .375 | — | — |
| 3B restart | Jaccard | 8 | 55.68 | 65.07 | −9.39 [−24.48, 4.37] | .328 | — | — |
| 3B restart | First tactic | 8 | 90.62 | 93.75 | −3.12 [−18.75, 9.38] | 1 | — | — |
| 3B restart | First two | 8 | 68.75 | 68.75 | 0 [−15.62, 12.50] | 1 | — | — |
| G two prompts | TF-IDF | 29 | 68.47 | 65.55 | +2.92 [−3.38, 9.17] | .373 | — | — |
| G + D | TF-IDF | 29 | 54.50 | 68.87 | −14.37 [−23.15, −6.37] | .0023 | 9 | −1.73 [−11.55, 7.65] |
| Six draws | TF-IDF | 49 | 55.02 | 67.86 | −12.84 [−19.22, −6.57] | .0003 | 28 | −2.41 [−8.68, 3.59] |
| Six draws | Jaccard | 49 | 43.05 | 54.89 | −11.83 [−17.71, −5.68] | .0005 | 28 | −2.02 [−8.06, 4.44] |
| Six draws | First tactic | 49 | 63.06 | 78.78 | −15.72 [−28.08, −4.22] | .013 | 28 | +2.38 [−5.36, 12.50] |
| Six draws | First two | 49 | 27.92 | 55.85 | −27.93 [−39.52, −16.75] | <.0001 | 28 | −5.36 [−17.90, 7.14] |

The six-draw first-two association survives Holm adjustment in the main core table (adjusted p = .0047). On the **same 28 eligible problems** the unadjusted TF-IDF gap is −10.36 [−17.84, −2.83], p = .014. Matching candidate source reduces it to −2.41, p = .451. This is consistent with generator differences explaining much of the association. Matching changes eligible pairs and uncertainty, and does not identify a causal mechanism.

Two further checks matter. Keeping only archived solved and completed failed outputs leaves a six-draw TF-IDF gap of −15.01 points on 39 problems, but just two 3B problems qualify. Using the actual 3B initial failure as the reference for all five restarts gives +1.09 [−3.96, 7.01], p = .724 on 11 problems. Only five Phase 4 Goedel triggered cases support that anchored comparison, with −16.78 [−25.12, −8.45], p = .0625. This is a lead with very little independent evidence. The DeepSeek triggered set has zero mixed retry pools.

[Full test](core.csv) · [Individual problems](core_problem.csv) · [Matched subset](stratified.csv) · [Anchor-averaged sensitivity](controls_core.csv) · [Completed only](complete_core.csv)

## 5. Continue or restart ceiling

At 768 + 768 the oracle takes a success whenever possible, breaking ties by lower cost even if both fail. Costs include all episodes. Compare with the better fixed rule by solves, breaking ties by cost. Decisions are available only on a live unsolved prefix. Each problem has two replay orders and is resampled as one unit.

| Pool | Replays | Restart | Continue live | Oracle | Gain over restart | Gain over better fixed [95% CI], points | Tokens saved / solve vs better fixed |
|---|---:|---:|---:|---:|---:|---|---:|
| 3C G | 800 | 572 | 570 | 582 | +1.25 | +1.25 [0.38, 2.25] | 7.29% |
| 4 G | 480 | 312 | 323 | 327 | +3.13 | +0.83 [0.21, 1.67] | 1.92% |
| 4 D | 480 | 352 | 352 | 353 | +0.21 | +0.21 [0, 0.63] | 0.51% |

3C measured time per solve could fall 6.13% under its time-minimizing oracle. The 4 G and D token savings versus restart were 10.79% and 4.25%. These are hindsight ceilings for observed outcomes. At 256 + 1,280 in 4 G, 333 versus 311 solves gives **4.58 points** of opportunity, compared with only 0.83 points for D. At 512 + 1,024 in 3C the gain is 2.25 points. A chance difference between two samples need not be predictable. [All checkpoints and costs](oracle.csv)

## 6. Reproducibility and limits

Run `bash runs/diversity_diag/run.sh` from the project root with the original archive, tokenizers, Python, NumPy, tokenizers and scikit-learn installed. This refreshes diagnostic outputs only. [Tests](tests.log) cover all binary labelings and permutations of a five-item random pool including costs, the edit metric against a reference dynamic program, text handling, label-blind choices, deduplication, paired inference, archive integrity and aggregate checks.

- **Inputs.** Only status solved counts. Censoring, rejected outputs and resource failures remain failures in the main analysis. Predictions use text, generated length and available NLL. Archived verdicts enter stopping, evaluation, and retrospective subgroups. Mixed means at least one pass and one failure. It cannot be identified before checking. There are no trained models or fitted hyperparameters. These reused data are exploratory.
- **Text.** TF-IDF uses case-sensitive Lean lexical unigrams and bigrams including operators, with smoothed IDF fit to unlabeled text within each corpus. This assumes access to the candidate corpus in advance. Tactic heads use a heuristic split on lines and common combinators after removing nested comments. Multiline terms, malformed text and unusual syntax can fool it. Jaccard compares sets of heads, bigram Jaccard compares sets of adjacent pairs, and edit similarity is one minus unit-cost Levenshtein distance divided by maximum sequence length. Missing comparable features are excluded in descriptive statistics. For ranking, a missing vector or empty set has zero overlap, and two empty sequences have zero edit distance. This can reward malformed outputs. The proxy is a separate check for this issue.
- **Policies.** Uniform success is 1 − choose(M − successes, B) / choose(M, B). Random costs also use the exact probability of reaching each draw. At B = 1 pure diversity has a uniform first attempt. Later it minimizes maximum similarity to failures. Raw and normalized dedup stop when unique options run out. Skeleton dedup falls back to the remainder. Short and long use generated token count. Logged value is negative mean token NLL after the sampler's truncation, min–max scaled per problem. Proxy adds 0.5 for EOS and 0.5 for a tactic head without obvious holes, leftover fences or decoding errors. It is a heuristic. MMR uses weight λ on value and subtracts (1 − λ) times maximum TF-IDF similarity at λ = .25, .50 and .75. The first draw maximizes value, while shared variants start uniformly. λ = 0 is far_tfidf. Value is N/A outside 3C.
- **Budgets.** B = 1, 2, 4, 8 only where M > B. PassM is a coverage ceiling with cost shown for random exhaustive search to first success or exhaustion. For M ≤ 16 all policies integrate over initial choices and uniform ties exactly by propagating probability only through failed draws. Only the large 2B repair and 3A top pools use 8,192 seeded paths for nonrandom rules. Small differences there can reflect simulation error. See [problem-level replay](policy_problem.csv).
- **Costs.** Each candidate submitted to the verification pipeline costs one slot, including pre-Lean rejection. A separate status-based lean_contacts_per_solve estimate excludes parser rejects. Timeout retries are unpriced. Ratios divide total expected work across problems by total expected solves. Blank costs indicate no solves. Token counts cover selected generated output, including unsuccessful submissions. Generating all six candidates on 240 problems already cost 607,669 output tokens, about 3,345 per MMR solve versus 693 selected. Different tokenizers limit cost comparisons. No wall-clock or generation saving is established by reranking.
- **Inference.** Each difference uses 4,000 paired bootstrap resamples of whole problems, percentile 95% intervals and a two-sided paired sign-flip test on the mean. We enumerate up to 16 nonzero differences, otherwise use 32,768 seeded random flips with a plus-one correction. This uses a sign-exchangeability assumption. Very small samples can have narrow or degenerate bootstrap intervals despite inconclusive exact tests. Intervals condition on the observed draws and representation. They omit fresh sampling uncertainty. CSV differences and intervals are fractions except fields marked pp. Raw p-values in the text are exploratory. Holm corrections are separate by table, including overlapping views in the main screen. The stratified follow-up is unadjusted. Matched-source results in stratified.csv give equal weight to eligible anchor and candidate-source combinations within a theorem. The controls_core.csv variant averages sources within anchor first.

## 7. Decision

| Direction | Verdict | Reason |
|---|---|---|
| (a) Pre-verification selection | Small controlled follow-up | A model-balanced pair beats uniform selection. Added value from reading the failed proof is unproven. |
| (b) Online negative prompting | Defer | The archive cannot measure how conditioning changes generated proofs. Shared openings are common even among wins. |
| (c) Repulsive or value flow | No-go for now | No stable within-prover distance advantage justifies this investment. |
| (d) Continue/restart probe or soundness | Low priority at 768 + 768 | The choice has little headroom there. Earlier Goedel decisions and direct candidate soundness are distinct, open questions. |

**Best next test.** On fresh held-out problems collect at least eight independent same-prompt draws per model with logged confidence and actual cost. Freeze a balanced source schedule and B = 2 as the primary test before examining outcomes. Compare distance against random selection within that schedule with identical first draws. Include fixed DeepSeek, EOS, shortest, value alone and source switching. Use B = 4 as secondary, account for all generation and verification, and power the test for a prespecified useful improvement on new theorems. Require replication across datasets before investing in online control. The current result is a useful diagnostic and a weak standalone ICML positive claim.
