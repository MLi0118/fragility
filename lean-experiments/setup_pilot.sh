#!/bin/bash
# Rebuild the Q8_0 CPU runner using the already installed Goedel snapshot.
set -euo pipefail
cd "$(dirname "$0")"
rev=5dc06f60e3f02e04ff3a571343f91a11529229d3
mkdir -p runtime/llama
if [[ ! -f runtime/llama.tar.gz ]]; then
    curl -fsSL "https://codeload.github.com/ggml-org/llama.cpp/tar.gz/$rev" -o runtime/llama.tar.gz
fi
commit=$(gzip -dc runtime/llama.tar.gz | { git get-tar-commit-id; cat >/dev/null; })
[[ "$commit" == "$rev" ]] || { echo 'Unexpected llama.cpp revision' >&2; exit 1; }
tar -xzf runtime/llama.tar.gz --strip-components=1 -C runtime/llama
cmake -S runtime/llama -B runtime/llama/build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_OPENSSL=OFF
cmake --build runtime/llama/build --target llama -j8
bash build_decoder.sh
if [[ ! -f runtime/goedel-q8.gguf ]]; then
    snapshot=$(python3 -c 'from generate import DEFAULT;print(DEFAULT)')
    OMP_NUM_THREADS=3 python3 runtime/llama/convert_hf_to_gguf.py "$snapshot" \
        --outtype q8_0 --outfile runtime/goedel-q8.gguf
fi
echo "3114b306a54c1162098727eb4544ed675c9b8ec619f471008fa8128bf5eabc07  runtime/goedel-q8.gguf" | tee runtime/weights.sha256 | sha256sum --check
