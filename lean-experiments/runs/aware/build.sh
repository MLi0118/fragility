set -eu
L=../../runtime/llama
sed -e 's/3328 \* slots/1024 * slots/' -e 's/rounds%100/rounds%32/' -e '/auto \&p = requests\[active\[empty.front()\]\].prompt;/a\                if (next%8==0) std::cerr << "prefill " << next << std::endl;' ../../decode.cpp >decode.cpp
g++ -std=c++17 -Wall -Wno-deprecated-declarations -O3 -I"$L/include" -I"$L/ggml/include" decode.cpp -L"$L/build/bin" -Wl,-rpath,'$ORIGIN/../../runtime/llama/build/bin' -lllama -o decode
