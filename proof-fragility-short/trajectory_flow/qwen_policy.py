"""Cache two-action local prover logits. Model sees the same bounded information as the graph heuristic."""

import argparse
import json
from pathlib import Path

import numpy as np

from online import D, cases


def prompt(t, scores):
    # At the final step the terminal fact is intentionally hidden.
    counts = [0, 0] if t == D - 1 else [round(2 * s) for s in scores]
    return (
        "Choose a Lean tactic to prove P. You can use apply h0 or apply h1. "
        "Prefer the alternative with more known ways to finish. If tied, choose either.\n"
        f"Remaining steps: {D - t}\nh0 : A → P\nh1 : B → P\n"
        f"Known finishes for A: {counts[0]}\nKnown finishes for B: {counts[1]}\n"
        "Return only a single digit, 0 or 1."
    )


def main(args):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.manual_seed(0)
    print("Loading local model on", args.device, flush=True)
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    m = (
        AutoModelForCausalLM.from_pretrained(
            args.model,
            local_files_only=True,
            dtype=torch.float16 if args.device != "cpu" else torch.float32,
        )
        .to(args.device)
        .eval()
    )
    tokens = [tok.encode(c, add_special_tokens=False) for c in "01"]
    assert all(len(a) == 1 for a in tokens)
    prompts = [
        prompt(t, g[2][t, node, :, 1])
        for _, _, g in cases(args.seeds, args.n)
        for t in range(D)
        for node in range(6)
    ]
    cache = {}
    for s in sorted(set(prompts)):
        text = tok.apply_chat_template(
            [{"role": "user", "content": s}], tokenize=False, add_generation_prompt=True
        )
        ids = tok(text, return_tensors="pt").input_ids.to(args.device)
        with torch.inference_mode():
            v = (
                m(input_ids=ids, use_cache=False)
                .logits[0, -1, [t[0] for t in tokens]]
                .float()
                .cpu()
                .numpy()
            )
        assert np.isfinite(v).all()
        cache[s] = (v - v.max()).tolist()
    result = np.asarray([cache[s] for s in prompts]).reshape(
        len(args.seeds), args.n, D, 6, 2
    )
    np.save(args.out, result)
    args.out.with_suffix(".json").write_text(
        json.dumps(
            {
                "model": args.model.name,
                "seeds": args.seeds,
                "n": args.n,
                "logits": cache,
            },
            indent=2,
        )
    )
    print(len(cache), "distinct prompts", result.shape)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("model", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--n", type=int, default=120)
    p.add_argument("--seeds", type=int, nargs="+", default=[101, 211, 307])
    p.add_argument("--device", default="mps")
    main(p.parse_args())
