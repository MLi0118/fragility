#!/bin/bash
set -eu
cd "$(dirname "$0")"
L=runtime/llama
g++ -std=c++17 -Wall -Wno-deprecated-declarations -O3 -I"$L/include" -I"$L/ggml/include" decode.cpp -L"$L/build/bin" -Wl,-rpath,'$ORIGIN/llama/build/bin' -lllama -o runtime/decode
