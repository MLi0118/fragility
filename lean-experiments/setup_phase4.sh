#!/bin/bash
set -euo pipefail
rev=a8d9e14432b2e8dd9df2a4d4e70f1ba9bc8d9b7b
dest=runtime/deepseek-prover
mkdir -p "$dest"
cp -L "$HOME/.cache/huggingface/hub/models--deepseek-ai--DeepSeek-Prover-V2-7B/snapshots/$rev/"*.json "$dest/"
for i in 1 2; do
 f=model-0000$i-of-000002.safetensors
 curl -fLsS --retry 3 --connect-timeout 30 -C - "https://huggingface.co/deepseek-ai/DeepSeek-Prover-V2-7B/resolve/$rev/$f" -o "$dest/$f"
done
echo 'f7eebe5f578ccfa90eea70b00c164adff6df2bdec511b9939c101234c3e3ae65  runtime/deepseek-prover/model-00001-of-000002.safetensors
7dd518c7ca44e82a7bda20f1959bd131b89f721c70fb3bc2e9ac0b53ad2c4ce9  runtime/deepseek-prover/model-00002-of-000002.safetensors' | sha256sum -c -
