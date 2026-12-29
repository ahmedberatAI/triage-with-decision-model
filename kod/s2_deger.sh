#!/bin/bash
# S2 kollariyla gelistirme kumelerinin toplu tablosu (birincil olcut: iki kumenin F1 ortalamasi). Var olan dosyalar girer. bash s2_deger.sh [bootstrap] [cikti adi]
cd ~/proje/kod; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONWARNINGS=ignore
P=~/proje/ortam/venv/bin/python; S=~/proje/sonuclar/pc; K=""
for q in S1:S1 S1T:S1T S20:S20 S2:S2 S2T:S2T Ms2:Ms2 Ms2a:Ms2a Ms2g:Ms2g Ms2ag:Ms2ag; do f=${q#*:}; [ -s $S/avenue_normal_$f.jsonl ] && [ -s $S/shanghaitech_normal_$f.jsonl ] && K="$K ${q%%:*}=$f"; done
for q in Ms Msy Msg Msyg SH SH0 SH2 SH20; do [ -s $S/avenue_normal_$q.npz ] && K="$K $q=$q"; done
$P temiz_test.py --kume shanghaitech avenue --kol $K --boot ${1:-1000} --cikti ${2:-gelistirme_s2} \
  --cift S2:S0 S2:S1 S2:S20 S2:C S2:R0 S2:Msg S2:Ms2g S2:Ms2ag KD2:KD KD2:C KD2:S2 SH2:C SH2:R0 SH2:R SH2:Rortak SH2:Ms SH2:Msg SH2:Msyg SH2:S2 SH2:KD2 SH2:S0 SH2:S0+ SH2:SH SH2:M Msg:C Msyg:Msg 2>&1 | grep -v "^\[labels\]"
