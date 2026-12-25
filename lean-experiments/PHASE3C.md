# Phase 3C · When should a prover continue or restart?

**Decision — stop investing in this version of the learned controller.** With 1,536 new tokens available, the learned policy solved 569 of 800 paired replays. Two fixed 768-token attempts solved 572. The policy saved about six hundredths of a second per solve. The clearest practical benefit came from allowing another attempt after a completed failure.

## Main comparison at 768 tokens

| Policy | Verified / 800 | Solve rate | Generation seconds per solve | Generation + verification seconds per solve |
|---|---:|---:|---:|---:|
| One uninterrupted attempt | 538 | 67.25% | 36.66 | 42.45 |
| Two fixed attempts | 572 | 71.50% | 41.91 | 48.33 |
| Continue whenever still generating | 570 | 71.25% | 40.35 | 47.83 |
| Learned choice | 569 | 71.13% | 41.67 | 48.27 |
| Restart on early Lean errors | 573 | 71.63% | 40.57 | 48.05 |
| Hindsight, restart on ties | 582 | 72.75% | 40.92 | 47.24 |

Every staged policy stops on a verified proof. If generation ended at or before the checkpoint without solving, it tries a fresh sample. If still generating, the two-attempt policy restarts and the other policies can continue the exact sample. An additional control performs no intermediate Lean check on live attempts and retries completed failures. It scored 569/800 in 47.71 seconds per solve.

The learned policy improved on a single uninterrupted attempt by **3.875 percentage points** (paired 95% interval +2.25 to +5.50) but needed 13.7% more time per solve. Two fixed attempts improved on a single attempt by 4.25 points (+2.375 to +6.125) at 13.8% more time per solve. They often use more of the available budget after an early failure.

Against two fixed attempts, the learned difference was **−0.375 points** (−1.25 to +0.375). The estimated time saving was **0.12%** (−1.64% to +1.82%). The learned policy won on four theorems, lost on seven and tied on 389 when combining the two replay orders. Against always continuing live proofs, it lost 0.125 points (−1.00 to +0.75). The error heuristic gained only one replay over two fixed attempts (+0.125 points, −1.00 to +1.375). That is inconclusive.

## Why the decision mattered so little

Of the 800 initial attempts at 768 tokens, 515 were already verified and 146 had ended unsuccessfully. Restarting those 146 recovered 31 successes. The remaining 139 live, unsolved attempts covered 97 theorems.

| Result on the same 139 live prefixes | Count |
|---|---:|
| Both actions solved | 14 |
| Neither action solved | 103 |
| Only continuing solved | 10 |
| Only restarting solved | 12 |

Only **22 of 800** replays had different recorded success outcomes for the two actions at a live decision. The learned policy chose the successful action on nine of those 22. Restarting always would pick 12. The 22 observations are paired sample disagreements, so a single win does not establish which action has higher underlying success probability.

Even choosing the successful action with hindsight increased coverage by only 1.25 points over two fixed attempts. A more generous retrospective analysis picks the faster action whenever success is tied, including when both fail. It saved 6.1% per solve at maximum recorded coverage. Both hindsight results use information unavailable to a deployed system. They describe this particular menu, checkpoint and set of sampled trajectories.

## Other checkpoints and time budgets

| First / remaining tokens | Two fixed attempts | Continue live proofs | Learned choice | Learned minus fixed, points (95% interval) | Time saved per solve vs fixed |
|---|---:|---:|---:|---:|---:|
| 512 / 1,024 | 566 | 563 | 568 | +0.25 (−0.75 to +1.25) | 3.47% |
| 768 / 768 | 572 | 570 | 569 | −0.375 (−1.25 to +0.375) | 0.12% |
| 1,024 / 512 | 566 | 568 | 564 | −0.25 (−1.00 to +0.375) | 0.13% |

At 512 the time saving relative to the corresponding fixed split was 3.47% (0.61% to 6.18%). Always continuing live proofs at that checkpoint was faster still at 46.39 seconds per solve, versus 48.13 for learning. The observed gain at 512 did not repeat at the later cuts. The checkpoints reuse the same generations. These secondary comparisons are exploratory, without multiple-comparison correction.

As an additional check, we counted solves whose recorded generation and verification finished within each time limit. Each entry uses the original verification result at the policy's stopping point. There is no extra chance to check a partial proof at the deadline.

| Time limit | One long attempt | Two fixed 768 attempts | Learned at 768 |
|---|---:|---:|---:|
| 30 seconds | 464 | 468 | 468 |
| 60 seconds | 526 | 549 | 547 |
| 90 seconds | 536 | 567 | 564 |

None of these comparisons shows a learned advantage. The 20% practical savings target was missed.

## How the experiment was run

- The [protocol](runs/phase3c/protocol.json) pinned 400 fresh, elaboration-screened Lean-Workbook statements from fold 1, selected by a salted hash. There was no overlap in identifiers, exact statements or normalized templates with Phase 3B. We used no supplied solutions or miniF2F test generations. The previous similarity screen cannot exclude semantic duplicates or pretraining exposure. Treat this cohort as development data.
- The NVIDIA RTX 4000 Ada was available. We used Goedel-Prover-V2-8B in BF16 with batch size one, temperature 0.7, top-k 20 and top-p 0.95. Phase 3B used a CPU Q8 conversion and a different sample. Only within-run comparisons support the conclusions here.
- Two independently seeded trajectories per theorem ran until a stop token or 1,536 new tokens. Both reused the same prompt cache and first-token logits. Each generation had its own random stream. A same-seed smoke test after cache reset reproduced all tokens and sampled log probabilities. Every continuation uses the actual uninterrupted trajectory. A restart uses only the alternate stream up to its assigned cap. Unused budget from early termination is left unused. No future tokens enter the decision features.
- Swapping which trajectory goes first gives two paired replays per theorem, **400 independent sampling units** for uncertainty analysis. In particular, at 768 the two fixed attempts give the same coverage in either order. Reusing the two trajectories for offline comparisons is deliberate. A replay pays for only its chosen path. Total generation was 383,408 output tokens in about 5 hours 28 minutes.
- The [controller](phase3c_policy.py) fits ridge regression to the binary continuation outcome minus the matched restart outcome, using only live unsolved prefixes. Features include prompt length, visible proof structure, repetition, sampled token surprise and Lean diagnostic locations. Each checkpoint has separate five-fold out-of-fold predictions. Both trajectories of every theorem share one fold. Scaling and fitting use only other folds. The decision threshold, penalty and feature definitions were fixed before experimental generation. The simple error heuristic restarts on a non-goal error at least three lines before the prefix ends.
- Primary intervals resample entire theorems 10,000 times and condition on the fitted choices. An exploratory 2,000 resample analysis refit the controller each time. Its learned-minus-fixed solve-rate interval was −1.375 to +0.875 points. This pilot cannot rule out small benefits or say what other provers would do.
- Generation time includes a single measured prompt prefill per replay and synchronized, cumulative GPU generation times, including sampling. Continuing pays only the additional segment. Restart uses the same prompt cache. We add the measured parse and verifier times, including failed checks and timeout retries. Numbers are sums of measured segments from a shared offline run, not independently timed deployments. They exclude process startup, training, feature and routing overhead, disk access and resource contention while holding cache during an online Lean check. Time per solve divides total time across successes and failures by verified successes. No FLOP or energy claims are implied.
- All 1,271 distinct stopping points were scored from exact token IDs, with the original statement and strict parser. These included 539 accepted, 186 completed failures, 458 censored, 36 empty, 18 malformed, 13 extra responses, one prohibited response, 17 Lean resource failures and three worker timeouts after retries. Every accepted checkpoint passed rechecking in a separate Lean pool with matching proof body and axiom report. A single accepted prefix did not yield an accepted full-length response. All failures remained in the denominator. The three timeout endpoints gave eight possible solved/unsolved assignments. The learned-minus-fixed gap was −0.375 points in every assignment, including after refitting. The [audit](runs/phase3c/audit.json) independently reconstructed both fixed baseline counts at every checkpoint.

## What this means for a paper

There is no convincing efficiency or accuracy advantage for this learned binary decision. The data support a useful engineering trade-off between one cheaper attempt and two attempts with higher coverage. They provide weak support for a standalone ICML methods submission. Avoid scaling this controller or tuning on fold 1. A new study would need an independently motivated decision that changes outcomes more often, an independent cohort, and replication across generators and budgets. A diagnostic paper would also need evidence that the small opportunity for improvement generalizes.

The [paired results](runs/phase3c/results.json), [episode table](runs/phase3c/episodes.csv), [fitted models](runs/phase3c/models.json) and [additional checks](runs/phase3c/sensitivity.json) are available for inspection.
