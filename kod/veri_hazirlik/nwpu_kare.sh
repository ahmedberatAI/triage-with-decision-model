#!/bin/bash
# Olaysiz egitim videolarindan saniyede bir kare (1280 genislik); inen her dosya icin bir kez
D=~/proje/veri/nwpu; mkdir -p $D/kare; cd $D
bir() { b=$(basename $1 .avi); [ -f kare/$b.tamam ] || { nice -n 10 ffmpeg -nostdin -loglevel error -y -threads 2 -i $1 -vf "fps=1,scale='min(1280,iw)':-2" -q:v 3 kare/${b}_%04d.jpg && touch kare/$b.tamam; }; }; export -f bir
ls train/*.avi | xargs -P 6 -I{} bash -c 'bir {}'; echo "video $(ls kare/*.tamam | wc -l) kare $(ls kare/*.jpg | wc -l)"
