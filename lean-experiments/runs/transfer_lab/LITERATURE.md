# Which positive result could still be new?

I searched arXiv titles, abstracts and full text, general web results, proceedings and the Lean solver repository. Searches included reusable lemmas, cross-problem proof transfer, library learning ablations, failed proof mining, hindsight relabeling, theorem generalization, solver certificates, learned sum-of-squares bases, proof ranking and verification scheduling. I used the authors’ descriptions, with method checks on close overlaps. This is a targeted novelty review. It cannot establish priority or rule out other systems. Several papers are preprints. The papers below were not rerun and their reported numbers are not directly comparable to our results.

## 1. Can knowledge transfer across different problems?

The key question is which **specific artifact** from problem A makes a difference on B. A larger memory can bring more searches and repairs even when no stored lemma matters.

| Precedent | Implication |
|---|---|
| [LeanDojo and ReProver](https://arxiv.org/abs/2306.15626) extract accessible premises and retrieve them while proving. | Library access and premise selection are established baselines. |
| [LEGO-Prover](https://arxiv.org/abs/2310.00656) grows a collection of verified skills. [DreamProver](https://arxiv.org/abs/2604.26311) proposes, abstracts and consolidates lemmas across training problems for unseen theorems. | A growing library or a training-time consolidation step would closely overlap. |
| [Library Learning Doesn’t](https://arxiv.org/abs/2410.20274), [a LEGO-Prover reanalysis](https://arxiv.org/abs/2504.03048) and [the EACL evaluation paper](https://aclanthology.org/2026.eacl-long.163/) question how much improvement comes from actual reuse. | Record the originating proof, generated intervention, target proof and the outcome with it removed. Hold verification, search and repair effort fixed. |
| [OProver](https://arxiv.org/abs/2605.17283) integrates retrieved verified proofs, repair data and iterative training. [Seed-Prover 1.5](https://arxiv.org/abs/2512.17260) accumulates experience through agentic reinforcement learning. | Retrieving successful examples for another attempt or learning from experience is already well explored. |

**Opening.** Test when a failed *donor* proof provides a reusable ingredient even if no successful solution of the donor is available. An example in our pilot is an algebraic expression inside a failed tactic. On a different problem it can be renamed, squared and checked independently. The transfer unit is much smaller than a proof or lemma. The use of a failed donor matters only if this offers utility beyond equally cheap synthetic ingredients.

## 2. Can failed attempts provide useful training examples?

| Precedent | Implication |
|---|---|
| [Learn from Failure](https://arxiv.org/abs/2404.07382) studies trial-and-error training in propositional logic. [Minimo](https://arxiv.org/abs/2407.00695) develops hindsight relabeling in proof search. | A failed trajectory can already receive useful supervision. Neither fact alone distinguishes our method. |
| [STP](https://arxiv.org/abs/2502.00212) uses self-play conjecturing and proving. [Bourbaki](https://arxiv.org/abs/2507.02726) learns with generated subgoals. [Segment-level supervision](https://arxiv.org/abs/2605.11905) builds training examples between single tactics and full proofs. | Creating new goals and slicing traces into smaller units have close precedents. |
| [Compile to Compress](https://arxiv.org/abs/2604.18587) exploits recurring failure modes for value learning and refinement. [Repair, Retry, and the Cost of Hindsight](https://arxiv.org/abs/2610.22698) separates the effects of failed scripts, correct compiler feedback and retry instructions. | Conditioning on feedback needs matched retry controls. Our pilot sends no failed proof text to the target prover. |
| [LeanPolish](https://arxiv.org/abs/2609.38384) studies supervision from accepted edits and failed alternatives. It demonstrates how stopping on first success can create a shortcut for a ranker. | For training, run the full candidate menu on sampled problems. Randomize ordering and evaluate on independent theorem families. |
| [Learning to Disprove](https://arxiv.org/abs/2603.19514) trains models on formal counterexamples. [Faults in Our Formal Benchmarking](https://arxiv.org/abs/2606.29493) audits Lean benchmark validity and evaluation failures. | Verifier rejection is not evidence that a mathematical claim is false. Certified counterexamples could separate an impossible target from an inadequate strategy. |

**Opening.** A more informative label is a paired intervention on an unrelated target. Does adding a pattern to a competitive solver produce a proof it otherwise misses, and how much time does it cost? Train a selector on those labels, including cases where adding the hint hurts. This requires training and evaluation on different mathematical families. Our frequency and support rankings are small non-neural pilots. No generative model was fine-tuned.

## 3. Can the prover discover useful abstractions?

[Proof-Refactor](https://arxiv.org/abs/2606.03743) extracts helper declarations from generated proofs. [MathlibLemma](https://arxiv.org/abs/2602.02561) mines and proves missing folklore lemmas. [TacMiner](https://arxiv.org/abs/2503.24036) finds reusable tactics using dependence graphs. [DreamProver](https://arxiv.org/abs/2604.26311) directly targets transferable abstraction. These papers cover most versions of automatic helper-lemma discovery. Our pilot discovers **input patterns for an existing theorem** about nonnegative squares. It does not create a new mathematical lemma.

There is a separate research line on mathematical certificates that substantially raises the bar.

| Work | Closest overlap and necessary control |
|---|---|
| [DSOS and SDSOS](https://arxiv.org/abs/1706.02586) and [column generation](https://arxiv.org/abs/1512.05402) | Restricted dictionaries and adaptive expansion of a linear or conic search are classical. Signed pairs are a basic baseline. Compare against adaptive mathematical selection. |
| [AIPS](https://arxiv.org/abs/2406.14219) and [neural and symbolic Olympiad inequality proving](https://arxiv.org/abs/2502.13834) | Synthetic inequalities and learned guidance for mathematical tactics are established. Compare with a purely synthetic training corpus at equal size and cost. |
| [Neural Sum-of-Squares](https://arxiv.org/abs/2510.13444) | A Transformer predicts a compact monomial basis for a semidefinite program with a fallback. Our candidates can be multi-term polynomials. Learning to make the search space smaller is already a crowded claim. |
| [NSPI, ICML 2026](https://proceedings.mlr.press/v306/zuo26f.html) | The LLM proposes an approximate sum-of-squares decomposition of the current problem, then symbolic computation refines it and Lean checks it. Our proposals transfer from other problems and require no new target LLM call. The empirical benefit of that distinction remains open. |
| [IneqAgent](https://arxiv.org/abs/2610.20681) and [Lean’s public SOS implementation](https://github.com/leanprover/sos) | IneqAgent combines several symbolic backends with planning. The public Lean tactic can search for and check certificates directly. Neither system was installed in our pinned Lean 4.9 experiment. Beating a small nlinarith-based baseline does not imply an improvement over these systems. |

**Opening.** Learn when to reuse a small set of solver ingredients across tasks and when to spend more on an adaptive solver. A usable model has to improve the time to a Lean-accepted proof against a strong solver-first strategy, including all failed checks. A paper should transfer to a second certificate family. A possibility is discovering which expressions should be multiplied by known nonnegative constraints when proving inequalities with hypotheses. This is substantially harder than the unconstrained test here.

## 4. Other directions screened

**Verifier scheduling.** [Learning Lean Feedback](https://arxiv.org/abs/2610.21881) trains fast evaluators to predict compiler outcomes and feedback. [ProofServe](https://eunomia.dev/_content-assets/docs/papers/proofserve.pdf) measures the cost of checking AI-generated Lean code. [LEVER](https://arxiv.org/abs/2610.11862) optimizes cost and quality during proof search. [Cost-quality routing](https://arxiv.org/abs/2606.04883) chooses whether to continue a Lean target or restart. Our narrower question was whether predicted success per verification second helps even when proofs are already generated and Lean retains final authority. It barely improved over short-first ordering.

**A certified diagnosis of failed steps.** Construct counterexamples to individual intermediate claims in context, release the paired invalid and corrected steps, and evaluate whether a trained policy avoids repeating the same mathematical error. The [counterexample](https://arxiv.org/abs/2603.19514) and [repair](https://arxiv.org/abs/2610.26942) literature implies that the strongest new element would be proving a specific *intermediate* obstruction and measuring downstream improvement over ordinary compiler feedback. The local assumptions must be consistent and the failure must survive under those assumptions. Untested.

**Out-of-family evaluation.** Measure whether a library helps after quotienting by algebraic identities, renaming and scale, then hold out entire proof strategies. Benchmark auditing already has precedents. Use this as an evaluation requirement for learning claims. Our normalization removed many apparently distinct problems. It does not cover arbitrary mathematical equivalence.

## Judgment

I did not find a direct demonstration of this exact combination of failed-only donors, executable square-pattern transfer and intervention tests. That observation offers a narrow opening. It is insufficient to establish novelty, particularly given the existing work on library learning, optimization dictionaries and Lean-certified SOS. The contribution worth testing is whether unsuccessful search offers training information that a strong, problem-specific symbolic method cannot obtain as cheaply on its own.
