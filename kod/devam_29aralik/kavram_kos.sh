#!/bin/bash
# D2 ve D1'in karar modeli kosulari (bilgisayar; model S30: egitimsiz, eski duzen).  bash devam_29aralik/kavram_kos.sh
cd ~/proje/kod; export OZET_SURUM=0 PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1; P=~/proje/ortam/venv/bin/python; S=~/proje/sonuclar/pc
sha256sum ~/proje/model/openchoice-v2-compact-Q4_K_M.gguf | cut -c1-16
[ -s $S/kavram_metin.json ] || $P devam_29aralik/kavram_metin.py || exit 1
for d in shanghaitech ucsd; do for x in "K1 tekerlek" "K1tr tekerlek_tr"; do set -- $x
  [ -s $S/${d}_normal_$1.jsonl ] || $P s1_kos.py kos --kume $d ${d}_normal --kol $1 --sozlesme ${d}_$2 --duzen eski || exit 1; done; done
$P devam_29aralik/gomme_rakibi.py
nvidia-smi --query-gpu=temperature.gpu,power.draw --format=csv,noheader; echo "KAVRAM KOSU BITTI"
