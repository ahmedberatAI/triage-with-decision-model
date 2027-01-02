#!/bin/bash
# Kartta: gelen videolarin izleri (yalniz algilayici + takipci, model yok).  bash dokum_iitb.sh KLASOR KUME BEKLENEN
. ~/proje/ds_ortam.sh; cd ~/proje/kod_t1; V=/mnt/sdcard/proje/veri/iitb/$1; O=~/proje/sonuclar/dumps/$2; G=~/proje/gunluk; mkdir -p $O
say() { ls $O 2>/dev/null | grep -c meta.json; }
bos=0
while [ $(say) -lt $3 ] && [ $bos -lt 120 ]; do
  : > $G/$2.txt; for f in $V/*.avi; do b=$(basename ${f%.*}); [ -s $O/$b.meta.json ] || echo $f >> $G/$2.txt; done; head -12 $G/$2.txt > $G/$2_parca.txt
  a=$(say); [ -s $G/$2_parca.txt ] && python3 ds_dump.py --videos $G/$2_parca.txt --out $O --tracker /home/USER/proje/kod/configs/tracker_nvdcf.yml --analytics configs/analytics_avenue.txt --width 1280 --height 720 --fps 25 --skip-existing >> $G/dokum_$2.log 2>&1
  if [ $(say) -gt $a ]; then bos=0; echo "$(date +%T) $2 $(say)/$3 sicaklik $(cat /sys/class/thermal/thermal_zone*/temp | sort -n | tail -1)"; else bos=$((bos + 1)); sleep 15; fi; done
echo "DOKUM BITTI $2 $(say)/$3"
