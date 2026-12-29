# Optional CPU workstation adapter

**Launch record.** The two-theorem smoke test ran on the shared workstation using DeepSeek-Prover-V2-7B Q8 and Lean 4.9. All 12 attempts completed. Four accepted proofs passed a separate audit. They solved the same theorem, so this pilot only validates the pipeline. The main run started on 2026-12-22 at approximately 10:33 UTC in a persistent session. No full-run performance is claimed here.

The pilot used 192 tokens and one round. Six attempts hit that cap. The main run uses 1,024 tokens per attempt, up to four rounds, seed 41, 12 slots and nine low-priority CPU threads. The GPU was busy. A measured maximum prompt length of 829 tokens allowed a 2,048-token decoder context, reducing KV allocation from 18,720 MiB to 11,520 MiB. Review [pilot results](../results/remote_pilot/audit.json) separately from the main run.

From the experiment directory on the workstation, check progress and completed paired cohorts with

```sh
tail study.log
env/bin/python summarize.py study
```

The launcher writes study/report.txt after generation and study/audit.json after rechecking all distinct accepted proofs. Check the exit code in study.log and inspect any worker limits before interpreting results. The two pilot problems reappear in the full cohort. Do not add the pilot rows to the study.

The adapter reads an existing team runtime with decode_ds.cpp, a matching compiled llama.cpp, deepseek-q8.gguf, the original tokenizer, a Lean 4.9 Mathlib REPL, verifier.py and parsing.py. It uses a private working directory and builds its own decoder. Shared accounts allow other users of that account to see stored data. Use only an authorized environment and approved data.

From a separate work directory with build.py, run.py, guide.hpp, summarize.py, launch.sh, audit.py, prover.py, generation.py, workbook.py, flow.py and the two ds_harvest JSON files under data/, activate an isolated environment at env/ with NumPy and tokenizers==0.22.2. Set TEAM to the existing project root. Ensure lean is on PATH.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE GOMP_SPINCOUNT=0
python build.py "$TEAM/runtime"
nice -n 10 python -B -u run.py "$TEAM" pilot --pilot --cap 192 --rounds 1 --threads 9
```

Inspect the known proof, prompt round trip, raw proof bodies, output token counts, rejection rates and verifier outcomes before scaling. An incompatible verifier or tokenizer invalidates comparisons. An early stop due to a resource limit is not a verified mathematical failure. Make sure a pilot passes and capacity is available first.

```sh
bash launch.sh "$TEAM" >>study.log 2>&1
```

The six policies share first failures and token draws seeded by theorem and round. The control uses a fixed top-64, 95% nucleus, while temp14 rescales the same supported logits at temperature 1.4. The four interventions are hard three-token context avoidance, soft repulsion, token-value guidance and equal-weight combination. Counts refer to a maximum 198 problems × 6 policies × 4 retries, with early stopping. At Q8 CPU speed the full run may take many hours. Rerunning the same command resumes logged outcomes. Do not run overlapping jobs in the same directory.

The decoder is derived at build time from the existing project adapter. The template checks fail if the upstream source changes. This setup uses quantized generation and a different verifier version from some earlier studies. Its results must be reported separately. It records generated token IDs, verdicts and proof bodies, with no access credentials.
