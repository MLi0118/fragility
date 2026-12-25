# Automation-aware Lean generation

**Decision — stop scaling this approach for an ICML methods paper.** The frozen model did worse numerically when prompted to set up a symbolic finish. Under the tested verifier, none of its 64 new draws provided an extra solve beyond ordinary verification and theorem-only automation at 256 tokens, even after searching every parsed top-level block. Cost and novelty are also weak. This experiment cannot rule out a different training objective.

[Experimental design and reproduction](METHODS.md) · [Literature review](LITERATURE.md) · [Validation log](results.log)

## New generation experiment

The GPU was busy. I ran 176 CPU generations with Goedel-Prover-V2-8B Q8. The primary comparison used the same 64 problems and paired seeds for the two prompts. Half were miniF2F validation and half screened Lean-Workbook. The test split stayed sealed. On each failed sample the primary policy drops the last top-level block and tries Lean tactics on the remaining goals. The alternative tries the same portfolio on the theorem after introductions and simplification. Each permits one fallback. The changes are instructions to a frozen model. We did not train the prover.

| Prompt and cap | Raw | With prefix fallback | With theorem-only fallback | Generated tokens | Slots with prefix fallback |
|---|---:|---:|---:|---:|---:|
| Concise, 128 | 9 | 23 | 21 | 7,754 | 119 |
| Aware, 128 | 6 | 21 | 21 | 7,999 | 122 |
| Concise, 256 | 19 | **27** | **27** | 13,698 | 109 |
| Aware, 256 | 17 | **23** | 26 | 14,560 | 111 |

All counts are out of 64. The [primary comparison](fresh_tests.csv) was 35.9% versus 42.2%, a difference of **−6.25 percentage points** for aware. The paired 95% percentile bootstrap interval was −14.06 to 0.00 points. Aware alone won one problem and concise alone won five, exact two-sided McNemar p = .219. Six discordances give little precision. We neither established harm nor ruled out a small benefit. Aware trailed on miniF2F validation (10 vs 11) and Workbook (13 vs 16). Both arms produced 62 structurally parseable responses. Only 20 aware and 25 concise reached an end token. A capped proof can still pass Lean.

At 256, aware used 16,006 prompt tokens versus 14,726 for concise. Its output cost was 633 tokens per solve versus 507. The theorem-only solver on its own proved 17. Running it **before** concise generation and bypassing those 17 tasks achieved 27 with 10,667 generated tokens and 111 slots. That saves 22.1% of generated tokens relative to concise plus prefix fallback with two extra slots and the same solve count. The solved sets differ by one in each direction. This is a simple engineering baseline. Shared CPU batching and unequal verification costs preclude a wall-time claim. See [costs](costs.csv) and [per-dataset results](fresh_summary.csv).

On the [16 matched secondary problems](shared16.csv), lemma-first solved 8, concise 7, standard 7, solver-specific 7 and aware 6 after fallback at 256 tokens. A one-problem lead selected from several variants is insufficient to promote lemma-first.

## Was the wrong handoff point hiding a good idea?

Trying automation after **174 parsed blocks per prompt** tests whether another cutoff could change the result. Both bare and preprocessed solver controls were tried from the root. We rechecked successful prefixes without the final solver. This removes false credit when deleting a broken ending already fixes the proof.

| Diagnostic on the 64 problems | Aware | Concise |
|---|---:|---:|
| Raw verification or either root solver | 26 | 27 |
| At least one prefix genuinely needing automation when both roots fail | 7 | 11 |
| Of those, also missed by raw verification | **0** | **3** |
| Solves with all options available | 26 | 30 |
| Attempt slots if searching sequentially, with root and raw checks first | 259 | 252 |
| Optimistic generated-token savings through the first useful handoff | 3.3% | 6.4% |

The three additional concise solves include [mathd_algebra_422](../../data/Valid/mathd_algebra_422.lean), where the model established the inverse of a linear function, and two Workbook problems. One is a weak example. On lean_workbook_plus_67231 the model tried zero and its commentary reasoned about a negative number even though natural subtraction truncates at zero. Lean's acceptance validates the formal statement. It does not certify the commentary or the intended informal math.

The savings estimate assumes free knowledge of the first successful block and stops there, with ordinary generation otherwise. It measures a narrow opportunity in these observed streams, with no penalty for prediction errors. [Handoff scan](steps_summary.csv) · [Stripped checks](opportunity_summary.csv) · [Stopping costs](savings_summary.csv)

## What survives on the larger archive?

The retrospective analysis covers 640 distinct older problems, 2,240 streams and 8,960 capped views. The three Phase 4 arms reuse the same 240 problems. The archived models did not receive the new aware instruction. These results test the mechanism and competing policies. They are not additional independent tests of the prompt. Here every failed draw is eligible, including completed failures. The earlier pilot only intervened on unfinished draws.

| Archive and short cap | Two short raw | Two short with root | Two short with prefix | Root then one double-length draw | Two with root vs prefix at 1,536 |
|---|---:|---:|---:|---:|---:|
| Goedel, 256, 240 problems | 95 | 118 | 124 | 145.5 | 172 vs 169 |
| Concise Goedel, 256, 240 | 111 | 125 | 136 | 148 | 173 vs 169 |
| DeepSeek, 256, 240 | 160 | 162 | 169 | 170 | 179 vs 179 |
| Goedel 3C, 512, 400 | 268 | 280 | 284 | 274.5 | 299 vs 296 |

Fractional counts average the two choices of which draw to take. The strongest short-cap Phase 4 gain was concise Goedel, 136 vs 125, +4.58 points with pointwise 95% interval +2.08 to +7.50, p = .0034, Holm-adjusted p = .103 across 32 archive tests. Yet root automation followed by one longer sample averaged 148 solves on fewer generated tokens (244 vs 329 per problem), fewer prompt tokens (151 vs 345) and fewer checks (1.66 vs 2.58). The short policy did not reliably beat stronger alternatives.

Some two-draw wins against one longer draw were substantial. At 768 on 3C, prefix completion won 295 vs 278 with the longer root control, but two draws with root already solved 294. At 512 on DeepSeek, the corresponding counts were 179, 173 and 178. Repeated sampling explains most of these wins. At the earliest cap in each of the four rows, just **one problem per row** had a verified nonempty prefix gain still missed by both unassisted 1,536-token streams. A long proof costs more, so this is evidence about unique reach, not speed. [Archive tests](archive_summary.csv) · [Costs](budget.csv) · [Long control](against_long_root.csv) · [Attribution](support.csv)

## Could a learned selector rescue it?

We trained on 890 failed Phase 3C views, with only 25 prefix-only and 34 root-only wins. A regularized predictor chose where to apply one fallback. At 256 tokens it recovered 68 failed Goedel streams versus 70 for the stronger fixed choice, 56 versus 56 on concise Goedel and 21 versus 19 on DeepSeek. On fresh data it recovered 9 versus 9 for aware and 9 versus 8 for concise. These small, inconsistent differences give little reason to scale the selector. The quotas are descriptive offline analyses. [Routing results](routing.csv) · [Quota comparisons](allocation.csv)

## Recommendation

Keep solver-first generation as a baseline. End investment in these prompts, fixed prefix repair and simple learned routing as the main contribution. [Thor](https://arxiv.org/pdf/2205.10893) already learns when to invoke a hammer. [Quarry](https://arxiv.org/pdf/2606.17981) ranks plans by predicted solver difficulty. [APOLLO](https://arxiv.org/pdf/2505.05758) already repairs generated Lean proofs with tactics. A stronger claim would need to show that training a generator to **create new, cheap opportunities relative to alternative actions** improves verified results at measured equal cost. The present data have few such examples. I would prioritize a different question over a large training run. No tested variant currently supports a confident positive ICML submission.

The pre-run investment targets were a replicated three-point improvement or 15% cost saving at maintained quality, plus a distinct contribution. These are project decisions, not conference thresholds. A large effect could emerge with a different solver, more compute or training. The smaller screen, quantization, one seed per new problem, heavy censoring, reused archive and limited solver portfolio constrain the conclusions.
