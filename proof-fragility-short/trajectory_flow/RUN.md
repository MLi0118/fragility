# Running the restart pipeline

Start with [the toy summary](TOY.md) and [the restart study](RESTART.md). Work from the trajectory_flow directory unless indicated. Use a new output directory for each run.

## Completed locally

Python 3.12 with NumPy 2.5.5 ran the graph studies. Lean used leanprover/lean4:v4.36.0-rc1 through elan. Local inference used PyTorch 2.11.0, Transformers 5.5.4, the Mac GPU and Qwen2.5-1.5B-Instruct snapshot 989aa7980e4cf806f80c7fef2b1adb7bc71aa306. Inference reads a local model directory. No model weights are bundled.

### Reproduce both graph runs without a GPU

```sh
python -B -m unittest test_generation
python -B online.py scratch/uniform rerun/uniform
python -B online.py scratch/qwen rerun/qwen --logits results/online/qwen/qwen.npy
```

The cached logits are paired with readable prompts in results/online/qwen/qwen.json. Both runs sample new six-action paths during search. Seeds 101, 211 and 307 generate 120 graphs apiece. Independent training graphs use seed + 10000, with 180 graphs and ten trajectories per graph. A ridge regression predicts terminal success from the chosen action and local two-step features. At the final step we hide the membership and contrast fields. The simulator supplies feedback between attempts. The run only writes results after Lean agrees on all emitted scripts.

The same per-instance uniform draws couple the methods. Each gets four retries and stops on success. Diversity minimizes counts after the same recent three-action context at the same position, retaining base probabilities on ties. Repulsion downweights matching actions smoothly by exp(−context mismatches), averaged over failures. Value adds clipped log odds. Combined averages the two scores. Extra controls use temperature 2, uniform actions and exact conditioning on paths outside the failed set. Exact conditioning subtracts the probability of each forbidden suffix at each step. The latter controls were added after inspecting the first comparison.

### Recompute local model predictions and the term pilot

Set QWEN to the snapshot directory. Use cuda instead of mps for a compatible NVIDIA device.

```sh
mkdir -p rerun
python -B qwen_policy.py "$QWEN" rerun/logits.npy --device mps
python -B online.py scratch/new rerun/new --logits rerun/logits.npy
python -B prover.py core "$QWEN" rerun/terms --device mps --batch 16
```

Core mode caches the two allowed token distributions for the proof grammar. The first choice is f, g, h or k and the second a, b, c or d. Lean checks each distinct term per theorem per round. Reported cost counts sampled decisions, excluding prompt and cache construction. A small token-value table uses training instances 1000–1179. The original 48-instance inference run was filtered for exact training statements and duplicates before reporting. The driver now excludes those six up front. Batching and device precision can change marginal sampling outcomes.

## Fresh DeepSeek Workbook run · pending

This stage requires a local DeepSeek-Prover-V2-7B checkpoint, the original short study's data and src directories, Transformers, PyTorch, tokenizers and the configured optimizing-lean-agents checkout with its Mathlib REPL. Use an isolated Lean worker environment for generated code. Set SHORT to proof-fragility-short and MODEL to the local checkpoint. Run from the configured optimizing-lean-agents root.

```sh
python "$SHORT/trajectory_flow/prover.py" workbook "$MODEL" unused --plan
python "$SHORT/trajectory_flow/prover.py" workbook "$MODEL" pilot41 --limit 3 --device cuda --seed 41
python "$SHORT/trajectory_flow/prover.py" workbook "$MODEL" workbook41 --device cuda --seed 41 --tokens 1024 --budget 4096
```

The plan lists 198 initial failures and at most 3,960 new attempts across five policies. Only the plan and a stand-in test of token selection, cache handling and stopping were run here. Neither the actual DeepSeek forward pass nor the external REPL integration was available locally. Inspect the pilot before scaling up. The reference driver decodes one sequence at a time and batches verification per round. It is designed for transparent scoring rather than throughput.

All methods start with the same archived first failure. The model receives the original statement on each retry. A raw tokenizer preserves whitespace. The reference base truncates to the top 64 tokens and takes a 0.95 nucleus within that set. This differs from the original vLLM sampler. Every arm shares that base and random draws keyed by problem, seed and round. The hard rule chooses among the least-repeated supported tokens after a matching three-token context anywhere in past failures. The soft rule subtracts the fraction of attempts containing that continuation. A smoothed token occurrence log-ratio trained on other theorem folds provides a weak value proxy. It is not a semantic critic. Combined uses equal weights. Strength defaults to 1. Stop after four retries, verified success, or exhaustion of the per-theorem generated-token allowance. Initial failure and prompt costs are excluded. The worker reports verification errors separately by aborting on missing or system-level results. Output files are checkpointed per completed round.

## Reading results

Each results/online subdirectory contains rows.json and summary.json. Solves are cumulative at 1, 2 and 4. Delta arrays show the four-retry percentage-point difference from restart and paired 95% bootstrap limits from 10,000 draws. Duplicate counts include matches to the initial failure. Costs mean actions for graphs and sampled tokens for terms. The terms audit retained statements and initial bodies. Earlier archived replay and learned-flow scripts have separate instructions in README.md, HISTORY.md and EXPLORATION.md.
