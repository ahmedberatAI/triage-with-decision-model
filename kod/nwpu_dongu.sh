#!/bin/bash
# (Kart) gelen NWPU kliplerinin izlerini cikarir, izi tamamlanan klibi siler (kopyasi PC'de). Diger temiz kumeler oncelikli.
. ~/proje/ds_ortam.sh; cd ~/proje/kod; V=~/proje/veri/nwpu; D=~/proje/sonuclar/dumps/nwpu; G=~/proje/gunluk; mkdir -p $V/gelen $D
while :; do
  while pgrep -f "[d]okum_temiz.sh" > /dev/null; do sleep 10; done; is=0
  for w in 1280 960 880; do ls $V/mp4_$w/*.mp4 2>/dev/null | head -12 > $G/nwpu_$w.txt; [ -s $G/nwpu_$w.txt ] || continue; is=1
    python3 ds_dump.py --videos $G/nwpu_$w.txt --out $D --analytics configs/analytics_avenue.txt --width $w --height 720 --fps 25 --skip-existing > $G/dokum_nwpu_$w.log 2>&1
    while read y; do b=$(basename $y .mp4); [ -s $D/$b.meta.json ] && [ -s $D/$b.jsonl ] && rm $y; done < $G/nwpu_$w.txt
    echo "$(date +%T) $w: toplam iz $(ls $D/*.meta.json | wc -l)" >> $G/nwpu.log; done
  [ $is = 0 ] && { [ -f $V/gonderim_tamam ] && break; sleep 10; }
done; echo "NWPU IZLERI BITTI $(date +%T) $(ls $D/*.meta.json | wc -l)" >> $G/nwpu.log
