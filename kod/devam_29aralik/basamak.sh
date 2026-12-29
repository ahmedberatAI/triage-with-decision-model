#!/bin/bash
# iki yukleme (4 bit, FP16), guc ve yuk izlemesiyle.  bash basamak.sh
. ~/proje/ds_ortam.sh; cd ~/proje/kod_29; export OZET_SURUM=0; O=~/proje/sonuclar/c29_basamak; mkdir -p $O
bash izle.sh >> $O/izleme.txt & I=$!; trap "kill $I 2>/dev/null" EXIT; sleep 12
for y in 0 1; do [ -s $O/yari$y.json ] || python3 basamak.py --yari $y --out $O/yari$y.json 2>&1 | grep -E "onek|Error|error"; sleep 8; done; echo "BASAMAK BITTI"
