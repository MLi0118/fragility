# What can a failed Lean proof teach another problem?

**Decision.** The best lead is to learn which mathematical hints are worth trying on a different problem. The pilot validates transfer from failed proofs. It does not establish that learning beats a strong symbolic solver. I would fund a small independent test of that question and would not start a full ICML submission or large model training run on this evidence.

[Related work](LITERATURE.md) · [Design, limitations and reproduction](METHODS.md) · [Integrity checks](rescore.log)

## The positive result

A Goedel proof of Workbook 23198 failed. It contained a hint using the square of a+b−1. We collected that pattern from the [unsuccessful donor pool](origins.csv), renamed variables and allowed sign reversal, since negating a quantity leaves its square unchanged. On an unrelated target, Workbook 74871, the goal was to show that c² + (2d−2)c + d² − 2d + 1 is nonnegative. The expression equals (1−d−c)². [Lean accepted this script](checks/bac092c9b9062f270b4c2312db6b0facb0986371843394cb03d79b7db5dcccf2.json).

```lean
  intros
  nlinarith [sq_nonneg (1 - d - c)]
```

[Removing the hint made the script fail](checks/9b9a5da8f826d0bc34960a4c6f1f8d2b8488cf8228ea8e1b757439fcf4351a12.json). This is a small example of actual transfer. It does not establish that the model discovered a new mathematical theorem or that this was the only possible way to prove the target.

The strict library has 80 pattern classes contributed by 43 completed failed draws on 26 problems. Neither archived draw solved those donor problems. No target needed a new model generation. We selected squares with a linear program, then required Lean to verify the original theorem. The raw 368 problems were held out when choosing four patterns. The stricter 231-problem analysis excludes missing fingerprints and polynomials that repeat after expansion, scaling and variable renaming. The latter is the more informative analysis.

| Method | All 368 | Stricter 231 |
|---|---:|---:|
| Plain nlinarith | 41 | 29 |
| Basic signed-pair square search | 203 | 107 |
| Four frequent failed-source patterns plus basic search | 217 | 114 |
| Four development-selected failed-source patterns plus basic search | 223 | 115 |
| Four hand-written patterns plus basic search | 223 | 115 |
| Successful-source library plus basic search | 240 | 128 |
| Strict failure-only library plus basic search | 242 | **129** |
| Full mined library plus basic search | 243 | 130 |
| Algebraic ranking with same final LP width as full | 245 | 135 |
| Larger symbolic dictionary | 247 | 137 |
| Larger dictionary combined with full mined library | 252 | 139 |

The main four-pattern comparison tied on every one of 368 outcomes. The strict follow-up improved on the basic solver by **22/231 or 9.52 percentage points**, paired 95% interval +6.06 to +13.42, two-sided McNemar p = 4.77 × 10⁻⁷. In 19 of these 22 wins removing at least one class of transferred hints broke the chosen script. The other wins cannot be attributed to any single class by this test. The strict library won two problems and lost one against the successful-source library, p = 1.0. The full union beat the larger symbolic baseline on just two problems with zero losses, p = .50. All these comparisons beyond the four-pattern test are exploratory. A few related problem families could account for many wins.

[Plain checks](plain.csv) · [Reduced and raw counts](clean_results.csv) · [Paired tests](clean_tests.csv) · [Hint removals](strict_removal.csv) · [Per-problem costs and scripts](detail.csv)

### Does the library save compute?

On 368 problems the full library used 30,340 final LP columns versus 264,956 for wide search. Total proposal time in a CPU pass was about 1.16 versus 2.80 seconds, while the summed Lean records were about 390 versus 395 seconds. Even a complete elimination of proposal time would save little on this mix. At the same final LP width the geometric baseline ranked candidates by whether they vanish where the target vanishes, then by coefficient alignment. It solved two more problems than the full library. The geometric baseline also pays to enumerate its pool. These are indicative costs, not a speed benchmark. [Full accounting](match_summary.csv)

### Development evidence and limitations

In fold 4 the joint mined and signed-pair solver reached 78/119 versus 65 for signed pairs. On fold 3 it reached 76/115 versus 62. This motivated the stronger controls. Initial text-based screening missed 130 repeated polynomial forms in the subsequent 368 and seven lacked a usable fingerprint. The stricter table removes them. The new checks cover a narrow slice of real polynomial inequalities, which also includes possible false statements. Prover pretraining exposure and deeper semantic overlap are unknown. We ran 1,788 distinct candidate checks including debugging and ablations. All 969 accepted scripts replayed with matching axiom reports. No unresolved worker timeouts were recorded.

## Other pilots and ideas

A CPU verifier scheduler learned success and duration from 800 old proof attempts. On 240 different theorems with six candidates each, a three-second replay per problem solved 174 using predicted success per estimated second, 171 shortest-first and 160.1 in expectation at random. The paired gain over shortest was 1.25 points [−0.42, +3.33], p = .375. At ten seconds, the learned method solved 182 versus 183 shortest-first. In a separate replay allowing half of late jobs to continue after three seconds, the learned ratio solved 161, 175 and 161 across the three two-draw arms versus 163, 175 and 162 shortest-first. These were historical costs and verdicts. No live speedup was measured. Stop this line. [Replay](schedules.csv) · [Tests](schedule_tests.csv) · [Late jobs](deadlines.csv)

Automatic general-purpose lemma libraries and ordinary failure-conditioned repair both have extensive prior work. A second, untested lead is to certify when an intermediate model claim is false under the actual local assumptions, then teach a model which mathematical step to change. The key feasibility test is how often a cheap checker can supply a valid counterexample before the original prover spends most of its budget.

## The next decision

The best follow-up is a model trained on *which hints actually change the outcome*. Randomly add or remove plausible hints on independent training targets, include successful, failed and purely synthetic donor libraries, and supervise the difference in verified success and cost. Evaluate on an external suite with algebraically disjoint families. Test both unconditional and constrained inequalities, where useful hints include multipliers of known bounds. Freeze a held-out solver configuration. Compete with the geometric selector, adaptive column generation, a current Lean SOS tactic and the same selector trained only on synthetic hints. Count all training data creation, search and checking. A credible positive result needs more solves at matched elapsed time or lower elapsed time at maintained coverage, together with evidence that the learning signal matters. I would stop if synthetic hints or a strong symbolic rule reproduce the improvement. The present pilots do not yet clear that bar.
