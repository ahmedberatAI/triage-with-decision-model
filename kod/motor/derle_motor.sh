#!/bin/bash
# karar_motoru.cpp -> libkarar.so (llama.cpp paylasimli kutuphanelerine baglanir)
set -e
L=${LLAMA:-~/proje/llama}; cd "$(dirname "$0")"
g++ -O3 -std=c++17 -shared -fPIC -I$L/src/include -I$L/src/ggml/include karar_motoru.cpp -o libkarar.so \
  -L$L/build/bin -lllama -lggml -lggml-base -Wl,-rpath,$L/build/bin
echo "libkarar.so hazir"
