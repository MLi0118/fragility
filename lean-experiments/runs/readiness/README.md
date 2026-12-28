# Reproducibility and operation

Use [the readiness report](REPORT.md) and [local study protocol](DESIGN.md) first. The development scripts are separate from confirmation. All paths below are relative to the project root.

## Inspect without launching

The following commands perform artifact checks and scripted tests only. They do not load model weights for inference or issue Lean proof attempts. The digest check reads all six weight shards from local disk.

    bash runs/readiness/dev_checks.sh

The review script reports the state of each study and independently recounts charges and decisions from saved groups. The launch directory should be absent before the first confirmation. The local lock records digests of the inference, verifier and analysis sources, model files, Lean runtime, the top-level Mathlib object and protocol. It does not fingerprint every transitive library, kernel or driver. This is a local freeze. It has no external timestamp or preregistration.

## Development provenance

* setup_dev.py selected the paired development statements and prepared the empirical confirmation population without drawing any confirmation samples. check_environment.py verifies IDs, template separation and both prompt lengths.
* judge.py ran two Lean workers on 175 previously accepted endpoints and five prior timeouts. compare_limits.py was a separate exploratory higher-limit stress check on the five timeouts and two affected proofs available at that point. rescore.py reevaluated the 128/256 pilot, reusing the capped verdict for identical model, theorem and endpoint in that development analysis only.
* development.py generated live 128/256 audits with the same adaptive logic as confirmation, followed by additional diagnostic calls. It repacked the active streams for a complete repeat. The saved full and replay files contain cumulative timings. Do not sum across files. sensitivity.py checked 192-token truncated references and reran the resource failures with the original Lean options. These scripts generate or recheck development data and should not be used as the read-only checks.
* report.py reconstructs the development comparisons from both live and additional outcomes. guard_tests.py checks saved live batches and rejects corrupted inputs. tests.py exercises stopping, interrupted final calls and the count boundary using scripted verdicts only. power_table.py computes mathematical planning scenarios.
* The automatic integrity check in guard.py can halt a future study when reprocessing the same inputs changes first-step top-20 scores, matching complete paths disagree in their recorded scores, a seed is reused, or segment lineage is broken. The saved digest at each segment covers the ordered top-20 IDs and scores for every emitted token. Conditional independence is still an assumption.

## Future confirmation only

run_study.py requires an explicit launch argument, with the model name as its value. The primary study is Goedel. DeepSeek has a separate ledger. Run them in order, on the same GPU and software stack, without other GPU work or resource-intensive Lean jobs competing for capacity. No development checks create the launch schedules.

The first authorized run writes its unique schedule before loading the model. All generated calls retain their original charge even after EOS. A group is recorded before the next group starts. A process can read completed groups and continue with the original schedule. When pending.json survives interruption, preserve the ledger and investigate. Do not rerandomize, discard an expensive group or exclude a trial to avoid a hit. An unresolvable interruption or integrity failure leaves the study inconclusive. A threshold crossing within a group freezes the inferential count in index order and all extra issued calls are still charged.

A single GPU and the two Lean workers implement the live audit. Check the independent recount after completion, report all unresolved trials, and separate the budgeted workload guarantee from descriptive diagnostic comparisons. A later extension to another cut, verifier, model or workload would need its own protocol and testing allocation.

The development summary scripts rewrite their own derived tables from the saved evidence. The launch ledger and original development draws stay unchanged. The two scripts for checking the verifier on saved endpoints, judge.py and compare_limits.py, are separate from these checks. The latter uses only the first 50 Goedel records in storage order, matching the two affected successes and five timeouts included before the regression finished.
