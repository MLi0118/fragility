#!/bin/bash
set -eu
L=runtime/llama
sed -e 's/token == 151645 || token == 151643/token == 100001/' decode.cpp >runtime/decode_ds.cpp
g++ -std=c++17 -Wall -Wno-deprecated-declarations -O3 -I"$L/include" -I"$L/ggml/include" runtime/decode_ds.cpp -L"$L/build/bin" -Wl,-rpath,'$ORIGIN/llama/build/bin' -lllama -o runtime/decode_ds
