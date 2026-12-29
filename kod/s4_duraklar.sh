#!/bin/bash
# (WSL) Egitim bitince S4/S5'in duraklari (N=4|5, DUR="100 200 ..."): olaysiz videolar + sozlesme testi; sonra egitimsiz modelin sozlesme testi (S30) ve secim tablosu.
N=${N:-5}; DUR=${DUR:-100 200 300}; exec 9> ~/proje/egitim/s${N}d.kilit; flock -n 9 || exit 0
cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OZET_SURUM=0; P=~/proje/ortam/venv/bin/python; E=~/proje/egitim; S=~/proje/sonuclar/pc; L=$E/s${N}_duraklar.log
while ! grep -qE "S$N BITTI|^HATA" $E/s$N.log; do sleep 5; done
for d in $DUR; do [ -s $E/s$N/ek_$d.safetensors ] || continue
  for i in 1 2 3; do [ -s $S/avenue_normal_S${N}k$d.jsonl ] && break; sleep 6; $P s1_kos.py kos --kume shanghaitech_normal avenue_normal --ek $E/s$N/ek_$d.safetensors --kol S${N}k$d --duzen eski 2>&1 | grep -E "pencere|Error" >> $L; done
  for i in 1 2 3; do [ -s $S/sozlesme2_S${N}k$d.json ] && break; sleep 6; $P sozlesme_testi2.py --ek $E/s$N/ek_$d.safetensors --ad S${N}k$d --duzen eski 2>&1 | grep -E "toplam|Error" >> $L; done
  echo "$(date +%T) durak $d olculdu" >> $L
done
for i in 1 2 3; do [ -s $S/sozlesme2_S30.json ] && break; sleep 6; $P sozlesme_testi2.py --ad S30 --duzen eski 2>&1 | grep -E "toplam|Error" >> $L; done
$P s4_sec.py $(for d in $DUR; do [ -s $S/avenue_normal_S${N}k$d.jsonl ] && echo S${N}k$d; done) 2>&1 | grep -v "^\[labels" >> $L; echo "$(date +%T) DURAKLAR BITTI" >> $L
