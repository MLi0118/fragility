"""Extend a copy of the team's llama.cpp batch adapter, leaving the original untouched."""

import subprocess
import sys
from pathlib import Path

rt = Path(sys.argv[1]).resolve()
base = (rt / "decode_ds.cpp").read_text()


def edit(old, new):
    global base
    assert base.count(old) == 1, old
    base = base.replace(old, new)


# All 198 prompt lengths were measured before starting. Maximum is 829.
edit("3328 * slots", "2048 * slots")
edit('#include "llama.h"', '#include "llama.h"\n#include "guide.hpp"')
edit("uint32_t seed;", "uint32_t seed; Guide guide;")
edit(
    "std::vector<int> active(slots, -1);",
    "for (auto &r: requests) r.guide.read(r.seed);\n        std::vector<int> active(slots, -1);",
)
edit(
    "int token = llama_sampler_sample(r.sampler, ctx, index);",
    """int token = r.guide.pick(llama_get_logits_ith(ctx,index),
                   llama_vocab_n_tokens(llama_model_get_vocab(model)), r.output);""",
)
edit("token == 100001 ||", "token == 100001 || token == r.guide.fence ||")
edit("llama_sampler_free(r.sampler);", "")
a = base.index("                    auto &r = requests[active[s]];")
b = base.index("\n                }", a)
base = base[:a] + base[b:]
Path("decoder.cpp").write_text(base)
lib = rt / "llama/build/bin"
subprocess.run(
    [
        "g++",
        "-O3",
        "-std=c++17",
        "-I" + str(rt / "llama/include"),
        "-I" + str(rt / "llama/ggml/include"),
        "decoder.cpp",
        "-L" + str(lib),
        "-Wl,-rpath," + str(lib),
        "-lllama",
        "-o",
        "decoder",
    ],
    check=True,
)
