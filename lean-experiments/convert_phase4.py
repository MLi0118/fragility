"""Q8 conversion for the token-ID-only decoder, not a standalone tokenizer."""
import hashlib
import sys
from pathlib import Path

model = Path("runtime/deepseek-prover")
if hashlib.sha256((model/"tokenizer.json").read_bytes()).hexdigest()!="091b9dadb9845f0e8386c38bdb87e98db8adc7b0aacf36cb9257c00d0a668714":
    raise ValueError("Unexpected DeepSeek tokenizer")
sys.path.insert(0,"runtime/llama")
from convert_hf_to_gguf import main
from conversion.base import TextModel
# llama.cpp has no exact pretokenizer tag for the individual-digit variant.
# This tag is metadata only. Both encode and decode use the original HF
# tokenizer.json externally, and the C++ executable handles integer IDs only.
TextModel.get_vocab_base_pre = lambda self,tokenizer:"deepseek-llm"
sys.argv = ["convert",str(model),"--outtype","q8_0","--outfile","runtime/deepseek-q8.gguf"]
main()
