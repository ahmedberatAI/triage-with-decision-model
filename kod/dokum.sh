#!/bin/bash
# Butun videolarin DeepStream dokumleri. Kaldigi yerden surer (--skip-existing). Kullanim: bash dokum.sh
. ~/proje/ds_ortam.sh; cd ~/proje/kod
SV=~/proje/veri/shanghaitech/testing/videos; AV=~/proje/veri/avenue/testing_videos
SO=~/proje/sonuclar/dumps/shanghaitech; AO=~/proje/sonuclar/dumps/avenue; G=~/proje/gunluk
mkdir -p $SO $AO $G
ls $SV/*.mp4 | awk 'NR%2==1' > $G/sht_a.txt; ls $SV/*.mp4 | awk 'NR%2==0' > $G/sht_b.txt; ls $AV/*.avi > $G/ave.txt
A="--skip-existing"
python3 ds_dump.py --videos $G/sht_a.txt --out $SO --analytics configs/analytics_shanghaitech.txt --fps 24 $A > $G/dokum_sht_a.log 2>&1 &
python3 ds_dump.py --videos $G/sht_b.txt --out $SO --analytics configs/analytics_shanghaitech.txt --fps 24 $A > $G/dokum_sht_b.log 2>&1 &
wait
python3 ds_dump.py --videos $G/ave.txt --out $AO --analytics configs/analytics_avenue.txt --fps 25 $A > $G/dokum_ave.log 2>&1
echo "DOKUM_BITTI $(date)" >> $G/dokum.log
