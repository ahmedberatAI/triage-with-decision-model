#!/bin/bash
# Kartta son canli kosu: iki mimari, ayni videolar, kamera hizinda.  bash canli_son.sh kural|sc KUME FPS VIDEO...
# kural: hazir kurallar (rakip). sc: LLM'in yazdigi C kurallari + egitimsiz karar modeli (urun). PARCA videoda bir model kapatilir, PARCA_ARA s beklenir
# (kart iki kez uzun kosu sirasinda kapanmisti). Yarida kalirsa kaldigi videodan surer.
. ~/proje/ds_ortam.sh; cd ~/proje/kod_son; kol=$1; ds=$2; fps=$3; shift 3; export OZET_SURUM=0
M=${MODEL:-$HOME/proje/model/openchoice-v2-compact-Q4_K_M.gguf}; O=~/proje/sonuclar/canli_son_${ds}_$kol; W=~/proje/gunluk/isinma; mkdir -p $O $W
K="--decision rules"; [ $kol = sc ] && K="--decision sc --model $M --kural kurallar/c_$ds.json --esik kurallar/canli_esik.json"
L=(); for v in "$@"; do b=$(basename "${v%.*}"); [ -s $O/$b.jsonl ] && [ -s $O/$b.meta.json ] || L+=("$v"); done; n=${PARCA:-6}; echo "$ds $kol: kalan ${#L[@]} / $#"
( while sleep 1; do echo "$(date +%s.%N) $(cat /sys/devices/gpu.0/load) $(awk '/MemAvailable/{print $2}' /proc/meminfo) $(cat /sys/class/thermal/thermal_zone*/temp | sort -n | tail -1) $(awk '/^cpu /{print $2+$3+$4+$6+$7+$8, $5}' /proc/stat)"; done >> $O/izleme.txt ) & I=$!
trap "kill $I 2>/dev/null" EXIT; sleep 8  # bostaki bellek ve yuk
for ((i = 0; i < ${#L[@]}; i += n)); do
  w=$W/00_isinma.${1##*.}; ln -sf "${L[i]}" $w   # isinma videosu: sonucu atilir
  python3 ds_dump.py --videos $w "${L[@]:i:n}" --out $O --fps $fps --dataset $ds --tracker configs/tracker_nvdcf.yml --canli $K >> $O/log.txt 2>&1
  rm -f $w $O/00_isinma.*; sync; echo "$(date +%T) $((i + n < ${#L[@]} ? i + n : ${#L[@]})) / ${#L[@]} sicaklik $(cat /sys/class/thermal/thermal_zone*/temp | sort -n | tail -1)"; ((i + n < ${#L[@]})) && sleep ${PARCA_ARA:-45}; done
kill $I; python3 canli_son_ozet.py $O $fps; echo "CANLI BITTI $kol $ds"
