#!/bin/bash
# (WSL) Son test: karar modellerinin temiz kumelerdeki kararlari. Etiket OKUNMAZ. Biten dosya atlanir; her kume arasinda soguma molasi.
#   bash temiz_gpu_son.sh S30|S0|S4k400|S1 ...
P=~/proje/ortam/venv/bin/python; cd ~/proje/kod; E=~/proje/egitim; S=~/proje/sonuclar/pc; ES=~/proje/sonuclar/etiketsiz
export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True GENIS=2
bash isi_bekci.sh ${ISI:-70} & B=$!; trap "kill $B 2>/dev/null" EXIT
for m in "$@"; do for h in ucsd ucsd_normal behave caviar caviar_normal; do k=${h%_normal}
  case $m in
    S0) y=$ES/${h}_S0_secim.jsonl; c="pc_kos.py kos --dataset $k --ozetler $ES/${h}_ozet.jsonl --out $y"; v=0;;
    S30) y=$S/${h}_S30.jsonl; c="s1_kos.py kos --kume $h --kol S30 --duzen eski"; v=0;;
    S4k400) y=$S/${h}_S4k400.jsonl; c="s1_kos.py kos --kume $h --ek $E/s4/ek_400.safetensors --kol S4k400 --duzen eski"; v=0;;
    S1) y=$S/${h}_S1.jsonl; c="s1_kos.py kos --kume $h --ek $E/d2_eski/ek_en_iyi.safetensors --kol S1 --duzen eski"; v=1;;
  esac
  [ -s $y ] && { echo "var: $(basename $y)"; continue; }
  for i in 1 2 3; do OZET_SURUM=$v $P $c 2>&1 | tail -2; [ -s $y ] && break; echo "tekrar $i"; sleep 10; done
  [ -s $y ] || { echo "HATA: $m $h"; exit 1; }
  echo "$(date +%T) $m $h bitti, $(nvidia-smi --query-gpu=temperature.gpu,power.draw --format=csv,noheader)"; sleep ${MOLA:-15}
done; done; echo "TEMIZ GPU TAMAM: $*"
