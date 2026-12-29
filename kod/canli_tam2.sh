#!/bin/bash
# Kartta son kosu: egitilmis karar modeli (s1) ya da karma (sh), gercek boru hattiyla ve kamera hizinda. Yarida kalirsa kaldigi videodan surer.
# Kullanim: [PARCA=15] [PARCA_ARA=60] bash canli_tam2.sh KUME FPS s1|sh VIDEO...
# Her PARCA videoda bir model kapatilip acilir, arada PARCA_ARA s beklenir (kart iki kez, uzun kosu sirasinda kapandi).
. ~/proje/ds_ortam.sh; cd ~/proje/kod; ds=$1; fps=$2; kip=$3; shift 3
M=${MODEL:-$HOME/proje/model/openchoice-v2-compact-Q4_K_M.gguf}; EK=${EK:-$HOME/proje/model/s1_ek.gguf}
O=~/proje/sonuclar/canli2_${ds}_$kip; W=~/proje/gunluk/isinma; mkdir -p $O $W
SH=""; [ $kip = sh ] && SH="--ag $HOME/proje/model/${ds}_Ms.json --katsayi $HOME/proje/model/karma_SH.json"
L=($(python3 canli_kalan.py $O $ds "$@")); n=${PARCA:-15}; echo "$ds $kip: kalan video ${#L[@]} / $#"
( while sleep 1; do echo "$(date +%s.%N) $(cat /sys/devices/gpu.0/load) $(awk '/MemAvailable/{print $2}' /proc/meminfo) $(cat /sys/class/thermal/thermal_zone*/temp | sort -n | tail -1)"; done >> $O/izleme2.txt ) & I=$!
trap "kill $I 2>/dev/null" EXIT
for ((i = 0; i < ${#L[@]}; i += n)); do
  # Isinma: ilk video once "00_isinma" adiyla islenir (model bellege yerlesirken hat geride baslar); sonucu atilir.
  w=$W/00_isinma.${1##*.}; ln -sf "${L[i]}" $w
  python3 ds_dump.py --videos $w "${L[@]:i:n}" --out $O --fps $fps --dataset $ds --tracker configs/tracker_nvdcf.yml --canli --decision $kip --model $M --ek $EK $SH >> $O/log.txt 2>&1
  rm -f $w $O/00_isinma.*; sync; echo "$(date +%H:%M:%S) $((i + n < ${#L[@]} ? i + n : ${#L[@]})) / ${#L[@]}"; ((i + n < ${#L[@]})) && sleep ${PARCA_ARA:-60}; done
kill $I; K=$(python3 canli_kalan.py $O $ds "$@"); [ -z "$K" ] || { echo "HATA: eksik video: $K"; exit 1; }
python3 canli_ozet.py $O $fps; python3 canli_skor.py --klasor $O --dataset $ds --out ~/proje/sonuclar/etiketsiz/${ds}_${kip}-canli.npz; echo BITTI
