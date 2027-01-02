#!/bin/bash
# T1 kartta canli.  bash canli_t1.sh AD KUME FPS SOZLESME VIDEO...   Ortam: MODELSIZ, EKLE, PARCA, PARCA_ARA, EN (genislik), BOY_
. ~/proje/ds_ortam.sh; cd ~/proje/kod_t1; ad=$1; ds=$2; fps=$3; soz=$4; shift 4; export OZET_SURUM=0
M=$HOME/proje/model/openchoice-v2-compact-Q4_K_M.gguf; O=~/proje/sonuclar/t1_$ad; W=~/proje/gunluk/isinma; mkdir -p $O $W
L=(); for v in "$@"; do b=$(basename "${v%.*}"); [ -s $O/$b.jsonl ] && [ -s $O/$b.meta.json ] || L+=("$v"); done; n=${PARCA:-4}; echo "$ad: kalan ${#L[@]} / $#"
bash izle.sh >> $O/izleme.txt & I=$!
trap "kill $I 2>/dev/null" EXIT; sleep 8
for ((i = 0; i < ${#L[@]}; i += n)); do
  w=$W/00_isinma.${1##*.}; ln -sf "${L[i]}" $w
  ISINMA=1 python3 ds_dump_t1.py --videos $w "${L[@]:i:n}" --out $O --fps $fps --dataset $ds --tracker configs/tracker_nvdcf.yml --width ${EN:-1280} --canli --decision s1 --model $M --sozlesme $soz >> $O/log.txt 2>&1
  rm -f $w $O/00_isinma.*; sync; echo "$(date +%T) $((i + n < ${#L[@]} ? i + n : ${#L[@]})) / ${#L[@]} sicaklik $(cat /sys/class/thermal/thermal_zone*/temp | sort -n | tail -1)"; ((i + n < ${#L[@]})) && sleep ${PARCA_ARA:-30}; done
kill $I; echo "BITTI $ad $(ls $O/*.meta.json | wc -l) video"
