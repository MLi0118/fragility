# Lean proof fragility, restart and reuse

## How close is restarting to the best retry?

**On DeepSeek-Prover-V2-7B and the 242 eligible miniF2F test statements, an oracle choosing among three retry actions improves success over restart by 0.58 to 1.83 percentage points.** This is a simultaneous 95% confidence interval from a fresh 4,800-draw follow-up, conditional on the sampling and verification assumptions. Restart is within two points of this oracle. The positive lower limit also rules out exact optimality in this setting.

[Full results and limitations](lean-experiments/runs/readiness/isolated/RESULTS.md) · [Mathematical guarantees](lean-experiments/runs/readiness/isolated/GUARANTEES.md) · [Reproduction guide](lean-experiments/runs/readiness/isolated/README.md) · [Earlier studies](#reading-the-numbers)

Each initial proof has a 256-token limit. After failure, restarting spends the next 256 tokens on a fresh proof. A **midpoint oracle** can instead buy two independent endings from token 128. The **expanded oracle** can also buy a single 192-token ending from token 64, leaving 64 tokens unused. The oracle knows conditional success probabilities before acting. It cannot see future outcomes. Replays measure those probabilities offline. The gain is averaged over all initial attempts, including successes.

![Upper limits for both models and workloads, followed by the independent DeepSeek interval](lean-experiments/runs/readiness/isolated/bounds.png)

### First study

The [frozen plan](lean-experiments/runs/readiness/isolated/PLAN.md) covers eight one-sided upper limits with simultaneous 95% coverage. All entries below are percentage points. Draws sample statements uniformly with replacement, so the draw count exceeds the number of distinct theorems.

| Model and workload | Draws | Midpoint upper limit | Expanded upper limit |
|---|---:|---:|---:|
| [DeepSeek on miniF2F](lean-experiments/runs/readiness/isolated/dm-results.json) | 3,840 | **1.49** | 2.34 |
| [DeepSeek on Lean-Workbook](lean-experiments/runs/readiness/isolated/dw-results.json) | 1,440 | **1.75** | 2.72 |
| [Goedel on miniF2F](lean-experiments/runs/readiness/isolated/gm-results.json) | 1,440 | **1.88** | 2.63 |
| [Goedel on Lean-Workbook](lean-experiments/runs/readiness/isolated/gw-results.json) | 2,400 | 2.57 | 3.59 |

Three midpoint bounds met the two-point target. All four expanded tests were inconclusive. An upper limit above two leaves open whether the true gain is smaller. The [auxiliary lower tests](lean-experiments/runs/readiness/isolated/AUXILIARY.md) have their own error allocation.

### Why the follow-up changed the conclusion

In the first DeepSeek miniF2F run, two statements accounted for 28 of 34 draws with unresolved checks. We derived a sharp ceiling on the gain for any theorem under these three actions. At their original population weights, those two statements can contribute at most **0.1314 points** together. The [follow-up protocol](lean-experiments/runs/readiness/isolated/STRATA.md) charged that worst case to the upper bound and zero to the lower bound, then independently sampled the other 240 statements. The target still covers all 242. The original 2.34-point result remains in the table.

| [Follow-up results](lean-experiments/runs/readiness/isolated/sd-results.json) | Upper limit | Shared lower limit from 16 replays | Output equivalents |
|---|---:|---:|---:|
| 8 replays | 1.92 | 0.58 | 19,149.5 |
| 16 replays | 1.83 | 0.58 | 23,747.5 |

These bounds have a separate simultaneous 95% guarantee. Both depths use the same sample and the eight-replay cost is included in the sixteen-replay cost. One output equivalent reserves 256 generated tokens. Prompt processing, padding and verification add real cost.

Across the five runs we recorded **13,920 draws, 13,780,210 generated tokens and 84,909 paired endpoint evaluations** after local deduplication. Lean checks ran in fresh, single-threaded processes. No resolved grades conflicted on repeated inputs. Unresolved labels were included conservatively. The [audit](lean-experiments/runs/readiness/isolated/overview.log) checks for dependence and repeated verdicts. It cannot prove sampler independence or rule out systematic grading errors.

The conclusions apply to the measured decoder, capped Lean verifier and fixed empirical distributions. The same benchmarks had been used in development. A learned selector may fall short of the oracle. Arbitrary editing, different token budgets and adaptive search after a retry fall outside this analysis.

### Research trail

| Question | Evidence and code |
|---|---|
| How does cost change the fixed-cut theorem? | [Cost-aware theory](lean-experiments/COST_AWARE_RESTART_THEORY.md), [workload bounds](lean-experiments/WORKLOAD_RESTART_CERTIFICATES.md), [sparse moments](lean-experiments/SPARSE_MOMENT_CERTIFICATES.md), [literature review](lean-experiments/RESTART_NOVELTY_REVIEW.md) |
| How many samples and where should they branch? | [Finite-sample simulations](lean-experiments/runs/finite_cert/REPORT.md), [allocation](lean-experiments/runs/branching/REPORT.md), [independent audit](lean-experiments/runs/branching/audit/AUDIT.md) |
| What did the first model runs show? | [Validation pilot](lean-experiments/runs/validation_pilot/REPORT.md), [readiness checks](lean-experiments/runs/readiness/REPORT.md), [initial confirmation](lean-experiments/runs/readiness/findings/REPORT.md), [oracle analysis](lean-experiments/runs/readiness/oracle/REPORT.md) |
| What made certification feasible? | [Replay design](lean-experiments/runs/readiness/design2/REPORT.md), [proof audit](lean-experiments/runs/readiness/design2/audit/AUDIT.md), [multilevel comparisons](lean-experiments/runs/readiness/design2/multilevel/REPORT.md), [deep replay](lean-experiments/runs/readiness/deep_replay/REPORT.md) |
| Why isolate verification? | [DeepSeek confirmation](lean-experiments/runs/readiness/overnight/REPORT.md), [earlier verifier discrepancies](lean-experiments/runs/readiness/extension/RESULTS.md), [prospective study](lean-experiments/runs/readiness/isolated/RESULTS.md) |

### Earlier experiments

This branch preserves the two original studies from [restart-study at 59c7700](https://github.com/MLi0118/fragility/tree/59c7700df14567626610d66c6b0aa90234650a0f) and adds the [Lean experiment archive](lean-experiments/README.md). The original studies and the new runs have different models, datasets and evaluation protocols. This is a research record, not a single leaderboard.

| Decision | Evidence that mattered most |
|---|---|
| Stop scaling predicted cuts | One stable label from 60 initial samples in our pilot. On 100 Workbook problems the repair rule scored 259/400 replays against 262 for restart. |
| Keep a simple budget-aware baseline | At 768 + 768 tokens, even a perfect choice on the recorded outcomes could add only four Goedel and one DeepSeek successes over the better fixed rule in 480 replays each. |
| Defer flow matching and diversity steering | No exact duplicates in 880 standard real-prover pairs. Switching models explained much of the apparent reranking gain. |
| Run theorem-only automation as a control | Asking the prover to prepare a symbolic finish solved 23/64, versus 27/64 for concise generation with the same fallback. |
| Keep cross-problem transfer as a hypothesis | On 231 stricter targets, hints from failed proofs raised coverage from 107 to 129. A mathematical heuristic reached 135 and a bigger symbolic search reached 137. |

## Reading the numbers

A **restart** samples a new proof from the original theorem. A **cut** keeps earlier proof steps and regenerates the rest. **Continuation** resumes the original token stream when a budget interrupts it. **Root automation** runs Lean tactics directly on the theorem. **Hindsight** chooses after seeing outcomes and measures headroom only among the recorded options.

A solve requires an accepted Lean proof of the fixed statement. Multiple attempts, swapped draw orders and budget checkpoints on the same problem are dependent. Counts labeled replays are not independent theorems. Fractional counts average possible orders or randomized choices. Compare rows within a study. A gain against uniform random order, a single long proof or a weak solver can disappear against a better fixed rule. A small or inconclusive result does not establish that a strategy can never work.

## 1. Earlier team studies preserved on this branch

| Experiment | What happened and why it did not settle the question |
|---|---|
| [Short-proof localization and scaling](proof-fragility-short/README.md) | Predict the step after which sampled suffixes stop recovering. Top-1 was 39.3% at 61 labels and fell to 27.8% at 209 labels from 191 problems. That still beat the constant 11.5% baseline. Top-3 reached 42.1%. Block prediction looked better but lacked an updated largest-block control. Changing Lean timeouts affected small cohorts. Good localization alone did not deliver more proofs. |
| [Using the predicted cut](proof-fragility-short/README.md#known-negative-result) | In the earlier 32-label, three-seed evaluation, restart solved 86/96, predicted cuts 61 and oracle cuts 83. A bad retained prefix can block a new strategy. The inherited note mentions a larger rerun without reporting its outcome. |
| [Agent pipeline on 85 problems](proof-fragility-icml/README.md) | The first run favored predicted cuts 16 to 11 over random cuts, but each arm sampled different starts. With shared starts both solved 13, versus 12 with feedback. Predicted cuts used 10.39M prover tokens versus 9.70M for random and 5.16M for feedback. Prompt drops also differed. The original apparent advantage did not survive the control. |
| [Fixed-cut theory, controlled graphs and noise sweeps](proof-fragility-short/trajectory_flow/RESTART.md) | With the same conditional sampler, equal retries and a cut fixed independently of the unseen suffix, conditioning on failure makes prefix reuse no better on average. Cheaper suffixes can buy extra tries. Informative feedback can also change the answer. The theorem leaves adaptive repair and unequal costs open. The [graph audit](proof-fragility-short/trajectory_flow/README.md) checks the simulator, not transfer to competition math. |
| [Toy diversity and flow generation](proof-fragility-short/trajectory_flow/TOY.md) | On constrained Qwen graphs, diversity solved 165/224 versus 43 independent, 78 repulsive, 69 value and 68 combined. Uniform actions already solved 157, double temperature 113 and excluding repeats 132. Diversity also won on a small proof-term task. Value won on the uniform graph, 206/250 versus 170. Repetition and informative lookahead made these very different environments from ordinary Lean proofs. |
| [History, direct scoring and conditional flows](proof-fragility-short/trajectory_flow/HISTORY.md) | On 479 synthetic failures, four retries solved 452 with direct prediction, 442 with flow and 452 with local lookahead. Keeping only the latest failure cost a handful of solves. The evidence did not isolate a benefit from flow or long history. |
| [Probability shifts, direct feature transport and Workbook reranking](proof-fragility-short/trajectory_flow/EXPLORATION.md) | Four checks gave 22 solves for max-min diversity versus 19.69 expected random on 198 failures. The interval crossed zero and 174 pools contained no alternative success. Moving continuous features often decoded to the same discrete choice. [Tuned replay and temperature controls](proof-fragility-short/trajectory_flow/RESTART.md) showed how much changing concentration alone could do. |
| [Remote DeepSeek pilot](proof-fragility-short/trajectory_flow/remote/README.md) | Four of 12 attempts passed, all on one of two theorems. This validated the adapter. The inherited launch record supplies no final main-run comparison. |

## 2. Can we locate and repair the step that broke a proof?

**Infrastructure and Phase 2.** We pinned [miniF2F validation declarations](lean-experiments/data/README.md), generated completions over fixed headers, enforced a strict [parser](lean-experiments/parsing.py) and checked [Lean verdicts and axioms](lean-experiments/verifier.py). The [CPU smoke run](lean-experiments/runs/cpu/manifest.json) sampled eight 512-token answers on four problems. Three passed across two theorems. [Suffix smoke tests](lean-experiments/runs/cpu/suffix-smoke.json) used shortened successful proofs. These tiny, selected checks establish that generation and replay work. They cannot estimate repair performance.

**[Phase 2B — label yield, boundary stability and repair replay](lean-experiments/PHASE2B.md).** Two Goedel attempts on each of 30 validation problems gave 34 accepted proofs and only eight eligible completed failures. We probed recovery after successive prefixes and repeated promising boundaries with fresh draws. Only one label survived, at step one. Three failures never recovered, two had incomplete resource-limited evidence, one recovered again later and one boundary moved. Nested traces showed that a single top-level step often hid much of a proof. One useful prefix even repaired a case where no sampled restart succeeded, which the label definition excluded. Choosing a repair on separate draws tied restart at all four tested budgets. There was too little reliable supervision to train a predictor.

**[Phase 3A — richer cuts and the timing of repair](lean-experiments/PHASE3A.md).** We ran 328 generations covering restarts, exact continuation, nested cuts, top-level cuts and backoff. After two initial proofs the learned action rule and restart both solved 41/60 replays. Hindsight reached 42. On a retrospective first-failure subset, hindsight reached 9.5/30 versus 5 for restart, mostly from two problems. The apparent early opportunity justified a fresh test. We also screened Workbook statements for close templates and benchmark overlap. Passing elaboration does not establish that a statement is true.

**[Phase 3B — frozen rule on 100 new Workbook problems](lean-experiments/PHASE3B.md).** We used 524 generations, four scoring draws per follow-up action and an independent fifth restart for the timing check.

| Test | Result and limitation |
|---|---|
| Continue if capped, otherwise cut near the first compiler error | 259/400 versus 262 restart. The difference was −0.75 percentage points with a paired 95% interval of −5.00 to +3.25. Continuing capped cases only reached 268. All nine problems recovered by continuation were also solved by at least one restart. |
| Nested and top-level cuts | On eligible failures, nested cuts scored 2/48 versus 11 restart. Top-level cuts scored 6/52 versus 7. The menus overlap and the samples are small. |
| Early versus delayed repair, order reversal and repeated draws | The independent delay gate recovered nine of 44 failures. The larger gain after delaying weakened when the gate was rotated. Swapping the same two actions tied at 277/400 by construction. Only three of six early preservation preferences persisted on new draws. |
| Predict the better action or choose in hindsight | Grouped learning tied restart at 132/200. Using paid pilot draws as free information reached 136. Hindsight over all actions reached 276/400. A lucky extra draw can mimic the value of a policy. |
| Prompt costs and clipping | The rule used 16.9% more full token units per solve. Ideal caching suggested 6.9% savings with an interval crossing zero. Recharging the entire prefix under a strict ceiling reduced the rule to 231/400. A shorter suffix does not guarantee a cheaper run. |

## 3. What if we only decide whether to continue or restart?

**[Phase 3C — 400 Workbook problems](lean-experiments/PHASE3C.md).** We took two streams per theorem and replayed both orders. At the 768-token checkpoint with another 768 available, one long attempt solved 538/800. Two fixed attempts solved 572, always continuing live proofs 570, learned routing 569, an error heuristic 573 and hindsight 582. Simply retrying completed failures without checking live attempts reached 569. Of 139 live decisions, only 22 had different recorded outcomes. The learned policy saved 0.12% per solve against two fixed attempts. Neither other splits nor 30, 60 and 90 second limits produced a reliable advantage. At 512 tokens always continuing was faster than learning.

**[Phase 4 — model, dataset, budget and prompt replication](lean-experiments/PHASE4.md).** We used 120 validation and 120 Workbook problems shared by Goedel and DeepSeek, two orders each. At 768 + 768, Goedel continuation scored 323/480 versus 312 restart and 327 hindsight. DeepSeek tied at 352 with 353 in hindsight. The transferred controller did not improve on the stronger fixed actions. The sampled ceiling was too close to justify an expensive hidden-state probe there.

- With the same 256-token prefix, extending the remaining allowance from 256 to 1,280 reduced Goedel's continuation advantage from +14.79 to −0.21 points. DeepSeek moved from +4.38 to −0.83. This rules out a blanket claim that continuation rarely helps.
- Fresh suffixes on live prefixes beat fresh restarts 20/102 to 6/102 for Goedel and 4/18 to 2/18 for DeepSeek. The eligible cohorts were small. Changing to a concise prompt shortened Goedel outputs and reduced the observed advantage, with uncertain differences. The timing of interruption matters.

**[Retry policy and theory screen](lean-experiments/runs/restart_screen/REPORT.md).** These replays tested whether the theory suggested a useful intervention.

- Two short suffixes solved 12/51 live Goedel cases versus five for two short restarts and seven for one long restart. Among 40 cases that later failed in the original stream the comparison was two versus one long restart. Reprocessing the preserved context can erase the cost advantage.
- Choosing the winning action using separate pilot samples gave small or negative gains on new draws. Repeated routing by predicted quality, success per token, compiler errors and exponential changes in action probabilities barely moved the best fixed schedules. At 1,536 tokens, repeated rate selection scored 569 versus 572 on Phase 3C and 324 versus 323 on Phase 4 Goedel. The 3C deadline replay also favored simple schedules.
- Spending remaining tokens on Goedel after DeepSeek failed scored 361 versus 354. The interval crossed zero, the gain came from Workbook, and selected tokens per solve rose from 426 to 571. This was an offline test of choices among saved actions. We did not train a continuous trajectory generator here.

## 4. Can we use failure as a signal to explore elsewhere?

The [diversity audit](lean-experiments/runs/diversity_diag/REPORT.md) identified 3,690 stored model outputs including smoke tests and conditioned suffixes. [Interactive tables](lean-experiments/runs/diversity_diag/tables.html) can be downloaded and opened locally.

| Experiment | Evidence and decision |
|---|---|
| Exact, normalized, tactic-skeleton and opening repeats | The standard Phase 3C and Phase 4 Goedel and DeepSeek streams contained zero identical raw pairs out of 880. Only three of 287 ordered retries repeated after normalization. Around 80–84% began with the same tactic, including many winners. The severe exact repetition seen in the toy setup was absent. |
| Are winners farther from failures? | We compared passing and failing retries within problem by token TF-IDF, tactic Jaccard and opening matches. In the mixed six-draw pool the TF-IDF gap was −12.84 points. Matching candidate sources reduced it to −2.41 with an interval crossing zero. Model identity can masquerade as distance from failure. |
| Offline reranking | We tested exact expected random order, deduplication, skeleton filtering, farthest-first text and tactic distances, short and long proofs, a completion proxy, logged confidence where available and value-diversity mixtures at budgets 1, 2, 4 and 8 where feasible. In the 44-problem restart pool, two checks solved 12.40 in expectation at random, 12.15 with TF-IDF and 16 shortest-first. End-of-answer alone reached 15.20. |
| Value, mixed models and practical controls | In six-candidate pools, two checks with a value-diversity mixture reached 181.67/240 versus 175.40 random. Switching models already achieved 75.47% versus 75.69% for the mixture. At four checks the mixture gained just 0.47 points over random. On 3C, lowest mean token loss gave 262/400 versus 269 random and 277 shortest. Two samples there cannot test sequential confidence plus diversity. |
| Selection cost and upper bounds | Pre-generating the six candidates cost 607,669 output tokens. Billing only the selected answers understates cost. No main reranking gain over random survived the full table correction. The continue/restart oracle also left little room at the original split. We deferred repulsive generation based on these diagnostics. |

## 5. Can Lean finish or fix an unfinished proof?

**[Generation and repair pilot](lean-experiments/runs/generation_pilot/REPORT.md).** We compared symbolic completion after an interrupted attempt against restarting automation from the theorem, longer decoding and direct repair.

- **Early completion.** Drop the last incomplete block and run a fixed tactic portfolio. With two 256-token concise Goedel attempts, this solved 135/240 versus 123 with theorem-only automation and 111 without automation. One 512-token attempt already averaged 135 while using fewer generated tokens and checks. Resuming to 1,536 tokens reduced the gap against root automation to 172 versus 171.
- **Which checks are worth buying?** A model fitted on earlier Workbook prefixes captured 51 of 69 successful Goedel checks using half the slots. Statement-only features captured 48. The difference was inconclusive, and DeepSeek scored nine versus ten for statement-only. The model appeared to learn much of the signal from problem difficulty.
- **Completed failures.** We tested direct automation, cutting before the error, splicing or removing bad blocks, local edits, replaying usable fragments and reconstructing intermediate claims. Even the union of up to six repairs solved 11/93 on 3C versus 20 with an independent restart. On Phase 4 it reached 10/49 versus 11 for Goedel and 6/53 versus 5 for DeepSeek. Verification and generation costs differed.
- **Fresh generation after ten DeepSeek failures.** Goedel restart and compiler-feedback rewrite each solved one, explicit strategy change zero and lemma-first two. Only nine of 40 short draws reached a stop token. A one-problem lead was insufficient evidence to switch prompts.

**[Automation-aware replication](lean-experiments/runs/aware/REPORT.md).** We ran 176 fresh generations on 64 new problems and reanalyzed 640 older problems separately. Unlike the pilot, every failed draw could receive a fallback, including a completed failure.

| Comparison | What limited the approach |
|---|---|
| Prompt steering | After fallback, aware versus concise scored 21 versus 23 at 128 tokens and 23 versus 27 at 256. At 256 the paired difference was −6.25 points, p = .219. On 16 shared problems, lemma-first solved eight, standard, concise and solver-specific seven each, aware six. This tests frozen-model prompts only. |
| Exhaustive handoff and removing the solver | Trying 174 block endpoints per main prompt added zero aware and three concise solves beyond raw verification and the two root controls. We stripped the final solver to check for already finished prefixes. Even free knowledge of the first useful handoff saved only 3.3% and 6.4% of generated tokens on these streams. |
| Longer samples and root-first controls | On the 240 archived problems, concise prefix completion reached 136 versus 125 with root automation on two short draws. Running automation first and spending the same maximum output budget on one longer draw averaged 148 using fewer prompt tokens, output tokens and verification slots. At long caps the initial advantage largely vanished. |
| Learned action and call allocation | Of 890 failed training views only 25 favored prefix alone and 34 root alone. On Phase 4, the selector recovered 68, 56 and 21 failed streams versus 70, 56 and 19 for the better fixed choice. Ranking a batch of checks under quotas also gave no consistent transferable advantage. |

The [automation literature review](lean-experiments/runs/aware/LITERATURE.md) explains how prior work already covers learned solver calls, solver-friendly decomposition, symbolic repair and routing. A novel claim would require a measurable improvement over a competitive solver-first policy.

## 6. Can a failed proof teach us to solve another problem?

**[Standalone claim discovery](lean-experiments/runs/discovery/DESIGN.md) — incomplete.** The [pilot](lean-experiments/runs/discovery/pilot.py) extracted 1,013 distinct intermediate claims, kept the original binders and tested the corresponding proof blocks in isolation. The [run log](lean-experiments/runs/discovery/pilot.log) records 14,600 distinct checks across claims, 400 training statements, 192 Workbook and 55 validation targets. Of 351 claims seen only in unsuccessful sources, 103 had at least one isolated block pass. Eight simple tactics were tried separately. The archive contains no completed learned-versus-root ranking evaluation or independent audit for this screen. Useful labels alone cannot show improved proving. The proposed assumption-removal and disproof extensions remain open.

**[Transfer of mathematical hints](lean-experiments/runs/transfer_lab/REPORT.md).** We extracted expressions from square-nonnegativity tactics, generalized variable names and signs, and used a linear program to propose useful squares for different problems. Lean checked every proposed proof against its own target. We transferred inputs to an existing mathematical theorem. No new language model was trained.

| Experiment | What we learned |
|---|---|
| Development on two Workbook folds | Combining mined hints with signed pairs solved 78/119 versus 65 and 76/115 versus 62. A stronger symbolic dictionary reached 69 and 67 respectively. These folds informed pattern selection. |
| Four patterns on 368 new targets | Four patterns selected from failed attempts reached 223, compared with 203 for signed pairs, 217 for frequent patterns and 222 for patterns selected from successes. Four hand-written patterns solved exactly the same 223 problems. This is a tie on the primary replication question. |
| Algebraic overlap | Normalizing expanded polynomials by variable permutation and scale removed 130 repeats. Seven further cases lacked usable fingerprints. We emphasize the remaining 231 targets. This post-hoc screen cannot guarantee absence of pretraining or family overlap. |
| Strict failure-only donors and removal tests | Only 43 completed failures on 26 donor problems with neither draw successful supplied the 80 extra classes. On the stricter set the basic solver solved 107 and the failure-only library 129, a gain of 9.52 points with a 95% interval of 6.06 to 13.42. Removing one transferred class broke 19 of those 22 extra scripts. This establishes actual use within those scripts. |
| Does failure offer a unique advantage? | Successful-source hints solved 128/231 and the full library 130. The strict library won two and lost one against successful sources. Stronger algebraic ranking reached 135, wide symbolic search 137 and the union 139. The two extra union solves over wide search gave p = .50. |
| Search efficiency and size controls | The full library used 30,340 final LP columns versus 264,956 for wide search on 368 targets. Random and small-coefficient subsets were weaker. Ranking by sampled zeros and coefficient alignment reached 245 versus 243 for the full library at equal final LP width. Proposal time was small next to Lean verification. Fewer columns alone do not establish an end-to-end speedup. |

See [methods and overlap controls](lean-experiments/runs/transfer_lab/METHODS.md), [donors](lean-experiments/runs/transfer_lab/origins.csv), [individual hint removals](lean-experiments/runs/transfer_lab/strict_removal.csv) and the [literature review](lean-experiments/runs/transfer_lab/LITERATURE.md). Existing work covers reusable lemmas, learning from failures, compact mathematical bases and certified inequality solving. We have yet to show that failure-derived supervision improves on strong symbolic or synthetic alternatives outside this narrow family.

**[Verifier scheduling](lean-experiments/runs/transfer_lab/schedules.csv) and [deadline extensions](lean-experiments/runs/transfer_lab/deadlines.csv).** We trained on 800 earlier attempts and replayed six candidates on each of 240 problems. At three seconds per problem, predicted success per verification second reached 174 versus 171 shortest-first and 160.1 expected random. At ten seconds it trailed shortest-first 182 to 183. Extending half of late jobs after three seconds also gave no consistent gain. These replays use recorded durations and assume cheap interruption. They do not establish live throughput improvements.

## Earlier open question about hint transfer

The strongest open question is whether **training on which hints actually change outcomes** can beat an equally funded symbolic method on new mathematical families. Require independent targets, equally sized synthetic and successful-proof libraries, a current SOS solver, and actual end-to-end timing. Stop if a mathematical heuristic explains the gain. A separate idea, certifying that an intermediate claim is false under its local assumptions, has no completed pilot here. Compiler rejection by itself cannot establish falsity.

## Archive and verification

- [Project setup, generation and phase commands](lean-experiments/README.md) and [data provenance](lean-experiments/data/README.md). The earlier phases used miniF2F validation and screened Lean-Workbook. The later certification studies also used the eligible miniF2F test statements. The runtime and tokenizers must be provisioned separately.
- [All experimental records](lean-experiments/runs) include raw attempts, verdicts, plans, predictions, analyses, tests and logs. Some directories exceed GitHub's file listing limit. Clone the branch for a complete local view. Historical scripts and manifests can include original machine paths. Run regeneration in a separate working copy.
- To check the archived evidence without a GPU, model download or Lean install, run the following from this branch's repository root.

```bash
python3 verify_archive.py
```

The checker validates this README's local links, the restart study manifests, 15,472 earlier manifest entries, the standalone claim checks and selected transfer counts. It normalizes the line endings of two Phase 3A CSVs and checks the Phase 3C README snapshot before Phase 4 was appended. This is a file-integrity and recount check. The actual Lean audits are recorded separately in the phase reports. We omitted installed runtimes, weights, compiled executables, transient locks, caches and duplicate ZIP bundles.


For the mathematical checks, use a Python environment with NumPy, SciPy and SymPy. The recorded analysis environment used Python 3.14.8, NumPy 2.5.4, SciPy 1.18.1 and SymPy 1.14.0.

```bash
cd lean-experiments/runs/readiness/isolated
OPENBLAS_NUM_THREADS=1 python3 -B final_checks.py
python3 -B ceiling.py
```

Each study folder contains its own schedule and tickets. Numbered raw batches store generated tokens and stream records. Matching Lean files store verdicts and the corresponding raw batch digest. Treat generated proofs as data. See the [CPU replay instructions](lean-experiments/runs/readiness/isolated/README.md) for rebuilding the result tables without rerunning the models.
