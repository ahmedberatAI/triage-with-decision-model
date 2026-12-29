#!/bin/bash
# Temiz test kumelerinin izleri (kartta, cevrimdisi hizda). Kullanim: bash dokum_temiz.sh ucsd|behave|caviar|caviar_normal ...
# Kare olcusu videonun en boy oranina uyar (ucsd 1080x720, digerleri 960x720); boylece kisi kutulari yatayda gerilmez. Goruntuye bakilmadan secildi.
. ~/proje/ds_ortam.sh; cd ~/proje/kod; D=~/proje/sonuclar/dumps; G=~/proje/gunluk; mkdir -p $G
dok() { local ad=$1 w=$2 fps=$3 desen=$4; mkdir -p $D/$ad; ls -d $desen > $G/$ad.txt
  python3 ds_dump.py --videos $G/$ad.txt --out $D/$ad --analytics configs/analytics_avenue.txt --width $w --height 720 --fps $fps --skip-existing > $G/dokum_$ad.log 2>&1
  echo "DOKUM_BITTI $ad $(ls $D/$ad/*.meta.json | wc -l)/$(grep -c . $G/$ad.txt) $(date +%H:%M:%S)" | tee -a $G/dokum.log; }
V=~/proje/veri
for k in "$@"; do case $k in
  ucsd) dok ucsd 1080 10 "$V/ucsd/mp4/ped*_Test*.mp4"; dok ucsd_normal 1080 10 "$V/ucsd/mp4/ped*_Train*.mp4";;
  *) dok $k 960 25 "$V/$k/mp4/*.mp4";;
esac; done
