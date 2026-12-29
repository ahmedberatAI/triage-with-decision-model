#!/bin/bash
# Yalnizca videolar iner (resmi sunucu, sirayla). Etiket dosyalari (.xml, .xgtf, markup.txt) indirilmez.
B=http://homepages.inf.ed.ac.uk/rbf; D=~/proje/veri; mkdir -p $D/behave/ham $D/caviar/ham $D/caviar_normal/ham
al() { [ -s "$2" ] || { curl -sfL --retry 4 --retry-delay 5 -m 900 -A "Mozilla/5.0" -o "$2.part" "$1" && mv "$2.part" "$2" || echo "ALINAMADI $1"; }; }
(for f in 1-11200 11500-17450 18000-23700 24300-35200 35450-47160 47300-58400 59800-66750 67210-76800; do al $B/BEHAVEDATA/INTERACTIONS/$f.avi $D/behave/ham/$f.avi; done; echo "behave bitti $(ls $D/behave/ham/*.avi | wc -l)") &
~/proje/ortam/venv/bin/python - "$1" <<'PY' > /tmp/caviar_liste.txt
import json, sys
for x in json.load(open(sys.argv[1])): print(x)
PY
while read x; do n=$(basename $x); case $x in ../*) al $B/${x#../} $D/caviar_normal/ham/$n;; *) al $B/CAVIARDATA1/$x $D/caviar/ham/$n;; esac; done < /tmp/caviar_liste.txt
wait; for k in behave caviar caviar_normal; do echo "$k $(ls $D/$k/ham | grep -vc part) dosya $(du -sm $D/$k/ham | cut -f1) MB"; done
cd $D; for k in behave caviar caviar_normal; do for f in $k/ham/*; do echo "$k $(basename $f) $(ffprobe -v error -select_streams v -count_packets -show_entries stream=codec_name,width,height,avg_frame_rate,nb_read_packets -of csv=p=0 $f)"; done; done > edi_probe.txt
awk '{split($3,a,","); s=$1" "a[1]" "a[2]"x"a[3]" "a[4]; n[s]++; k[s]+=a[5]} END {for (x in n) print x, n[x], "dosya", k[x], "kare"}' edi_probe.txt
