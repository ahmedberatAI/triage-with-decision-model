#!/bin/bash
# S0-canli: butun videolar kamera hizinda, gercek boru hattiyla; kararlar verildikleri anlarda puanlanir. ~28 dk + ~10 dk
# Yarida kalirsa kaldigi videodan surer: ciktisi eksiksiz olan video (canli_kalan.py) yeniden islenmez.
# TEPE=1: S0-P'nin ozetiyle (cikti S0-P-canli). PARCA=n: model her n videoda bir kapatilip acilir, arada PARCA_ARA s beklenir.
. ~/proje/ds_ortam.sh; cd ~/proje/kod; export KK_YARI=1; E=~/proje/sonuclar/etiketsiz; M=${MODEL:-$HOME/proje/model/openchoice-v2-compact-Q4_K_M.gguf}
kos() { local ds=$1 fps=$2 O=~/proje/sonuclar/canli_tam_$1${TEPE:+_p}; shift 2; mkdir -p $O ~/proje/gunluk/isinma
  local L=($(python3 canli_kalan.py $O $ds "$@")) n=${PARCA:-1000} i; echo "$ds: kalan video ${#L[@]} / $#"
  ( while sleep 1; do echo "$(date +%s.%N) $(cat /sys/devices/gpu.0/load) $(awk '/MemAvailable/{print $2}' /proc/meminfo)"; done >> $O/izleme.txt ) & local I=$!
  for ((i = 0; i < ${#L[@]}; i += n)); do
    # Isinma: ilk video once "00_isinma" adiyla islenir (model bellege yerlesirken hat geride baslar); sonucu atilir.
    local w=~/proje/gunluk/isinma/00_isinma.${1##*.}; ln -sf "${L[i]}" $w
    python3 ds_dump.py --videos $w "${L[@]:i:n}" --out $O --fps $fps --dataset $ds --canli --decision s0 --duzen secim ${TEPE:+--tepe} --model $M >> $O/log.txt 2>&1
    rm -f $w $O/00_isinma.*; sync; sleep ${PARCA_ARA:-0}; done
  kill $I; [ -z "$(python3 canli_kalan.py $O $ds "$@")" ] || { echo "HATA: $ds canli kosusu eksik"; return 1; }
  python3 canli_ozet.py $O $fps; python3 canli_skor.py --klasor $O --dataset $ds --out $E/${ds}_S0${TEPE:+-P}-canli.npz; }
[ "$1" = avenue ] || kos shanghaitech 24 ~/proje/veri/shanghaitech/testing/videos/*.mp4
[ "$1" = shanghaitech ] || kos avenue 25 ~/proje/veri/avenue/testing_videos/*.avi
