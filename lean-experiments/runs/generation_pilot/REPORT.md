# When can Lean finish a short model-generated proof?

**Decision.** Give early symbolic completion one tightly controlled replication. The strongest lead is learning where it is worth paying to invoke Lean automation. A full-scale methods paper is premature. A longer uninterrupted sample is competitive, and most of the learned selector's performance can be recovered from the theorem statement.

## Evidence for a positive mechanism

Start a normal model proof. If the verified token cutoff is unsolved and generation has not ended, drop the last top-level block, which may be incomplete. Use the remaining proof as context and generate an `all_goals` tactic with a fixed portfolio of solvers including ring, omega, norm_num, linarith and nlinarith. The stronger control starts over at the theorem, introduces binders, tries simplification, and uses the same portfolio. Both use one additional Lean submission per eligible stream. No solver choice uses later tokens, and a parser rejection or timeout never counts as success.

The table counts distinct theorems with at least one success in two streams. Each row uses the same archived model starts for every short-budget policy. The rightmost column compares one uninterrupted stream at twice the per-stream cap, averaged over which draw to use.

| Pool | Cap per short draw | Problems | Two short | Two short + root automation | Two short + prefix completion | One longer |
|---|---:|---:|---:|---:|---:|---:|
| 3C Goedel Workbook | 512 | 400 | 268 | 278 | **284** | 263 |
| 4 Goedel | 256 | 240 | 95 | 116 | **123** | 129.5 |
| 4 DeepSeek | 256 | 240 | 160 | 160 | **167** | 166.5 |
| 4 concise Goedel | 256 | 240 | 111 | 123 | **135** | 135 |

Against root automation the paired gains were 1.50 points [0.50, 2.75], 2.92 [0, 5.83], 2.92 [0.83, 5.00] and 5.00 [2.50, 7.92]. Only the concise comparison survived Holm correction across summary.csv (12 wins and zero losses, exact p = .00049, adjusted p = .0454). It was a follow-up selected after looking at earlier results. The gain split evenly across Workbook (72 vs 66) and miniF2F validation (63 vs 57). Phase 4 uses the same 240 problems in each row, and Goedel prompt variants share seeds. These are exploratory results. The effect says that some partial solutions contain useful mathematical information.

**Costs change the conclusion.** At the same maximum generated-token allowance, concise completion matched one longer sample while using 330 vs 309 actual generated tokens per problem and 2.47 vs 1 verifier submissions. On 3C the advantage over one longer sample was +5.25 points [2.88, 7.75] at 493 vs 431 generated tokens and 1.86 vs 1 submissions. The stronger baseline of two short draws plus root automation reduces the 3C advantage to 1.5 points. There is no demonstrated matched wall-clock advantage. If generation resumes on an unsuccessful early check and runs up to 1,536 tokens, the concise result is 172/240 vs 171/240 for the root control. The other models gain at most one distinct theorem over that control. This is primarily a tight-budget effect.

[Full comparisons](summary.csv) · [Equal maximum token schedules](frontier.csv) · [Per-stream records](summary_problem.csv) · [Other checkpoint variants](early.csv)

## Can a model predict which checks are worthwhile?

Train regularized logistic regression on the two 3C streams' unfinished prefixes at 512. Predict the probability of a verified completion using counts of syntax, mathematical operators and tactics plus character TF-IDF. Transfer to Phase 4 at 256 without fitting on its outcomes. Rank the batch of eligible attempts across the two streams. At half the available calls the results were as follows.

| Prover | Calls used / eligible | Random expected | Short statement first | Learned statement only | Learned with prefix | All calls |
|---|---:|---:|---:|---:|---:|---:|
| Goedel | 154 / 307 | 34.6 | 36 | 48 | **51** | 69 |
| DeepSeek | 58 / 116 | 8 | 6 | **10** | 9 | 16 |

These are successful checks on individual streams. A theorem can contribute twice. The Goedel ranker captured 74% of all available early completions with half the calls. Its advantage over random survived correction within the gate table (adjusted p = .0128). Against the statement-only ranker p = .617. Its AUC was .712 on Goedel and .586 on DeepSeek. The DeepSeek result gives little evidence of transfer. This is an offline batch allocation experiment. It should be compared against scheduling by expected solve gain per actual second on a new cohort.

[Gate results](gate.csv) · [Feature ablation](ablation.csv) · [Paired ablation tests](ablation_tests.csv)

## Repair after a completed failure

For the first archived full draw with status failed, generate six proof candidates programmatically. Use original problem IDs and statements. Cut keeps the text before the error block. Splice replaces a faulty claim proof or removes a block and retains the downstream argument. Local edits individual lines. Replay places top-level fragments under try so failures can be skipped. Sketch extracts up to six candidate intermediate claims and asks Lean to re-prove them independently. Direct starts from scratch. The control is the archived independent second full draw with a cap of 1,536. The portfolio is a union of up to six calls with different costs.

| Source | Failures | Restart | Direct | Cut | Splice | Local | Replay | Sketch | Union |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3C Goedel | 93 | 20 | 5 | 8 | 5 | 3 | 8 | 6 | 11 |
| 4 Goedel | 49 | 11 | 8 | 10 | 5 | 0 | 9 | 8 | 10 |
| 4 DeepSeek | 53 | 5 | 3 | 3 | 3 | 2 | 3 | 2 | 6 |

These are 195 failure cases across overlapping model cohorts. The union adds four, four and three successes respectively beyond the corresponding restart draw. This is a possible cheap supplement with no new model tokens. No individual repair approach consistently beats restarting. Comparisons here are descriptive because an LLM restart and a tactic portfolio have very different costs.

[Results](completed.csv) · [Generated candidates by hash](completed_problem.csv)

## Fresh generation

The host GPU was 99% busy. A new CPU batch sampled Goedel-Prover-V2-8B Q8 at temperature 0.7, top-k 20, top-p .95. From the completed first DeepSeek failures with at most 384 output tokens, take the five lowest salted hashes per dataset. Each gets a concise restart, compiler-feedback rewrite, request for a different strategy with feedback, and a lemma-first request. All 40 draws use distinct seeds and at most 160 new tokens. Feedback includes the original failed script and the first 300 characters of the error. The longer prompts cost extra prefill. The model is prefilled through the unchanged statement and indentation. The parser does not search for favorable snippets. This is a small, difficult, cross-model diagnostic. Workbook statements can be false, and the short cap is especially restrictive for planning and decomposition.

[Fresh results](fresh.csv) · [Every prompt](plan.json) · [Per-attempt parse, costs and verdict](fresh_problem.csv)

Restart solved **1/10**, repair **1/10**, change of strategy **0/10** and lemma-first **2/10**. The one extra lemma-first success was [mathd_algebra_547](fresh/3.json). The other successful problem was mathd_algebra_480. Thirty-five outputs passed the structural parser. Only nine out of forty reached EOS, so budget censoring is severe. A single additional success (paired p = 1) is a lead for another pilot, with no reliable evidence of improvement.

## Reproduction and limitations

Run `bash runs/generation_pilot/rescore.sh` from the original project. This reuses the saved generations and Lean results. The CPU launch was gen.py. The tactic generators were search.py, exits.py, reclaim.py, claims.py, replicate.py and concise.py. Each has a saved plan. fresh.py parses new generations. audit.py rechecks successes in a separate Lean pool. Archived and generated candidates are tied to original statements. Every success must pass the existing axiom and no-sorry checks. Identical symbolic candidates on the same target share a verification record, with each policy charged separately in the comparisons. Exact token stream prefixes were taken from the archived verifier. No miniF2F test data were sampled.

Each model is evaluated separately. Intervals resample 10,000 whole theorems and keep both draws together. Paired sign flips are exact for up to 16 nonzero differences or use 32,768 draws, with an exact binomial test for binary discordances. Holm correction is separate per table. All analyses are exploratory, with overlap between cohorts, follow-up comparisons and multiple tables. Gate intervals condition on the trained model and the observed selection, without reranking each bootstrap sample. In summary.csv, level attempts reports counts over both streams with the rate difference computed by averaging streams within theorem, and level theorems counts each theorem at most once. The frontier averages both possible short-draw orders, stopping on success. Checks are submissions, not equal-cost operations. Wall-time figures mix archived and concurrent measurements, and are unsuitable for claims about deployment speed. The early policy uses an extra check on unresolved live attempts. Failed parsing, timeouts and exhausted budgets receive zero credit for a solve.

## Paper decision

Neural and symbolic collaboration already appears in [Thor](https://papers.nips.cc/paper_files/paper/2022/hash/377c25312668e48f2e531e2f2c422483-Abstract-Conference.html). [Compiler-guided repair](https://arxiv.org/abs/2610.26942) and [Lean action routing](https://arxiv.org/abs/2606.04883) are also prior art. This brief check does not establish novelty. The best remaining question is whether training the generator to reach a state that cheap Lean tactics can finish beats normal decoding at matched elapsed time. Train on disjoint problems using verified early completions as supervision. Compare against concise and lemma-first generation, fixed checkpoints, a theorem-only predictor, root automation, uninterrupted decoding and repeated short samples. Charge all verification, prefill and generation. Proceed beyond replication only if performance is robust across models and datasets and survives stronger baselines.
