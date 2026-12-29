#!/bin/bash
# wsp_motoru.cpp -> libwsp.so
set -e
L=~/proje/llama; cd "$(dirname "$0")"
g++ -O2 -std=c++17 -shared -fPIC -pthread -I$L/src/include -I$L/src/ggml/include wsp_motoru.cpp -o libwsp.so \
  -L$L/build/bin -lllama -lggml -lggml-base -Wl,-rpath,$L/build/bin -Wl,--no-undefined
echo "libwsp.so hazir"
