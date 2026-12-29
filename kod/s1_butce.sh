#!/bin/bash
# Esit yanlis uyari butcesi: S1 kollariyla (esik yalnizca olaysiz videolardan)
cd ~/proje/kod; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONWARNINGS=ignore
P=~/proje/ortam/venv/bin/python; E=~/proje/sonuclar/etiketsiz; S=~/proje/sonuclar/pc
for d in shanghaitech avenue; do
  $P esit_butce.py $d --boot ${1:-500} --jobs 10 --etiket $E/${d}_etiket.npz --ek-kol S1=S1 Ms=Ms Msy=Msy Ms2a=Ms2a SH=SH SH0=SH0 --cikti-ek _s1 \
    --cift S1:C S1:S0 S1:Ms SH:C SH:Ms SH:Msy SH:S1 KD1:C KD1:KD S1-N:C-N S1-N:Ms-N SH-N:C-N SH-N:Ms-N SH-N:Msy-N SH-N:R0-N KD1-N:KD-N > $S/butce_${d}_s1.txt 2>&1
  echo "=== $d"; cat $S/butce_${d}_s1.txt
done
