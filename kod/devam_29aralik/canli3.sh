#!/bin/bash
# Kartta canli kosu, onerilen duzen ya da yalniz yazilan kurallar.  bash canli3.sh AD KUME FPS SOZLESME VIDEO...
# Ortam: MODELSIZ, EKLE, DEGISIM (canli3.py). Yarida kalirsa kaldigi videodan surer. Izleme: saat, GPU yuku, bos bellek, sicaklik, islemci, guc (okunabilirse; mW)
. ~/proje/ds_ortam.sh; cd ~/proje/kod_29; ad=$1; ds=$2; fps=$3; soz=$4; shift 4; export OZET_SURUM=0
M=$HOME/proje/model/openchoice-v2-compact-Q4_K_M.gguf; O=~/proje/sonuclar/c29_$ad; W=~/proje/gunluk/isinma; mkdir -p $O $W
K="--decision sc --model $M --kural kurallar/c_$ds.json --sozlesme $soz"
L=(); for v in "$@"; do b=$(basename "${v%.*}"); [ -s $O/$b.jsonl ] && [ -s $O/$b.meta.json ] || L+=("$v"); done; n=${PARCA:-4}; echo "$ad: kalan ${#L[@]} / $#"
bash izle.sh >> $O/izleme.txt & I=$!
trap "kill $I 2>/dev/null" EXIT; sleep 8
for ((i = 0; i < ${#L[@]}; i += n)); do
  w=$W/00_isinma.${1##*.}; ln -sf "${L[i]}" $w
  ISINMA=1 python3 ds_dump3.py --videos $w "${L[@]:i:n}" --out $O --fps $fps --dataset $ds --tracker configs/tracker_nvdcf.yml --canli $K >> $O/log.txt 2>&1
  rm -f $w $O/00_isinma.*; sync; echo "$(date +%T) $((i + n < ${#L[@]} ? i + n : ${#L[@]})) / ${#L[@]} sicaklik $(cat /sys/class/thermal/thermal_zone*/temp | sort -n | tail -1)"; ((i + n < ${#L[@]})) && sleep ${PARCA_ARA:-30}; done
kill $I; echo "BITTI $ad $(ls $O/*.meta.json | wc -l) video"
