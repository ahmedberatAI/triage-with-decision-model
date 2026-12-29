#!/bin/bash
# Canli deneme (H4): kamera hizinda video -> YOLO11s + NvDCF -> iz ozeti -> karar modeli, hepsi ayni GPU'da.
# EK="--ayri-surec" ile model ayri surecte calisir. Kullanim: bash canli_dene.sh CIKTI_KLASORU [secim|soru11] [yari 0|1] [sahne basina 1 video, en cok N sahne]
. ~/proje/ds_ortam.sh; cd ~/proje/kod
O=${1:?}; D=${2:-secim}; export KK_YARI=${3:-1}; N=${4:-13}; mkdir -p $O
V=$(ls ~/proje/veri/shanghaitech/testing/videos/*.mp4 | awk -F/ '{split($NF,a,"_"); if(!(a[1] in s)){s[a[1]]=1; print}}' | head -n $N)
( for i in $(seq 1 400); do echo "$(date +%s.%N) $(cat /sys/devices/gpu.0/load) $(awk '/MemAvailable/{print $2}' /proc/meminfo)"; sleep 1; done > $O/izleme.txt ) & I=$!
python3 ds_dump.py --videos $V --out $O --fps 24 --canli --decision s0 --duzen $D $EK --model ${MODEL:-$HOME/proje/model/openchoice-v2-compact-Q4_K_M.gguf} > $O/log.txt 2>&1
kill $I; python3 canli_ozet.py $O
