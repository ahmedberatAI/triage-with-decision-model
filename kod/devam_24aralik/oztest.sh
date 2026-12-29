#!/bin/bash
# Oz-testler (model ve ekran karti gerekmez): olcumler, kurallar, olcutler, ozet, istem, birlesim, canli dongu
cd ~/proje/kod || exit 1
P=~/proje/ortam/venv/bin/python
for t in selftest.py selftest_s0.py; do echo "== $t"; CUDA_VISIBLE_DEVICES= timeout 250 $P $t 2>&1 | tail -${1:-6}; echo "cikis ${PIPESTATUS[0]}"; done
