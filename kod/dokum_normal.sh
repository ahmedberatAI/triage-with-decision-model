#!/bin/bash
# Normal (egitim) videolarinin DeepStream dokumleri; test videolariyla ayni ayar. Kullanim: bash dokum_normal.sh avenue|shanghaitech
. ~/proje/ds_ortam.sh; cd ~/proje/kod; G=~/proje/gunluk; D=~/proje/sonuclar/dumps
case $1 in
 avenue) ls ~/proje/veri/avenue/training_videos/*.avi > $G/ave_n.txt; mkdir -p $D/avenue_normal
   python3 ds_dump.py --videos $G/ave_n.txt --out $D/avenue_normal --analytics configs/analytics_avenue.txt --fps 25 --skip-existing > $G/dokum_ave_n.log 2>&1;;
 shanghaitech) ls ~/proje/veri/shanghaitech/training/videos/*.mp4 > $G/sht_n.txt; mkdir -p $D/shanghaitech_normal
   python3 ds_dump.py --videos $G/sht_n.txt --out $D/shanghaitech_normal --analytics configs/analytics_shanghaitech.txt --fps 24 --skip-existing > $G/dokum_sht_n.log 2>&1;;
esac
echo "NORMAL_DOKUM_BITTI $1 $(ls $D/$1_normal/*.meta.json | wc -l) $(date +%H:%M:%S)" >> $G/dokum.log
