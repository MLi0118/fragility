"""Generate tactic bodies with a single resident Goedel model."""
import os
from pathlib import Path
import torch
from tokenizers import Tokenizer
from transformers import AutoModelForCausalLM

DEFAULT = Path.home() / ".cache/huggingface/hub/models--Goedel-LM--Goedel-Prover-V2-8B/snapshots/dfd02e6271a58375dfbf3ece0175277cf6b6a89a"

class Prover:
    def __init__(self, device="cpu"):
        path = Path(os.environ.get("PROVER_DIR", DEFAULT))
        self.tokenizer = Tokenizer.from_file(str(path / "tokenizer.json"))
        self.ids("  have h : 0 < a := by\n    exact ha\n  · simp [h]\n")
        if device == "cpu":
            torch.set_num_threads(8)
        self.model = AutoModelForCausalLM.from_pretrained(
            path, dtype=torch.bfloat16, local_files_only=True
        ).eval().to(device)

    def ids(self, text):
        ids = self.tokenizer.encode(text, add_special_tokens=False).ids
        if self.tokenizer.decode(ids, skip_special_tokens=False) != text:
            raise ValueError("Tokenizer changed Lean source")
        return ids

    def prompt(self, statement, prefix=""):
        return ("<|im_start|>user\nComplete the following Lean 4 proof. "
                "Start with a short plan as a Lean comment and use intermediate have claims. "
                "Return only the completed Lean code.\n```lean4\nimport Mathlib\n"
                f"{statement}\n  sorry\n```<|im_end|>\n<|im_start|>assistant\n"
                f"<think>\n\n</think>\n\n```lean4\nimport Mathlib\n{statement}\n"
                + (prefix or "  -- Plan:"))

    @torch.inference_mode()
    def batch(self, requests, limit, temperature, seed):
        """One fixed left-padded microbatch. Seed and row order jointly define a draw."""
        prompts = [self.ids(self.prompt(s, p)) for s, p in requests]
        width = max(map(len, prompts))
        config = self.model.generation_config
        pad = config.pad_token_id
        eos = config.eos_token_id
        eos = [eos] if isinstance(eos, int) else eos
        x = torch.tensor([[pad]*(width-len(ids)) + ids for ids in prompts],
                         device=self.model.device)
        mask = torch.tensor([[0]*(width-len(ids)) + [1]*len(ids) for ids in prompts],
                            device=x.device)
        options = dict(do_sample=True, temperature=temperature, top_k=20, top_p=.95) if temperature else dict(do_sample=False)
        torch.manual_seed(seed)
        result = self.model.generate(input_ids=x, attention_mask=mask, max_new_tokens=limit, **options)
        rows = []
        for ids, tokens in zip(prompts, result[:, width:].tolist(), strict=True):
            end = next((i for i,t in enumerate(tokens) if t in eos), None)
            if end is not None:
                tokens = tokens[:end+1]
            rows.append(dict(raw=self.tokenizer.decode(tokens, skip_special_tokens=False),
                             token_ids=tokens, prompt_tokens=len(ids), padded_width=width,
                             generated_tokens=len(tokens), stopped=end is not None))
        return rows

    def generate(self, statement, limit=96, temperature=0.0):
        from parsing import parse
        row, = self.batch([(statement, "")], limit, temperature, 0)
        return dict(statement=statement, **row, **parse(row))
