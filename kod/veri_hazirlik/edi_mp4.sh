#!/bin/bash
# BEHAVE (640x480) ve CAVIAR (384x288) videolarini hattin okudugu bicime cevir: 25 kare/s, 960x720, H.264. Goruntuye bakilmaz, kare atilmaz/eklenmez.
D=~/proje/veri; cd $D
bir() { local k=$1 f=$2 b o n m; b=$(basename "$f"); b=${b%.*}; o=$k/mp4/$b.mp4; [ -s $o ] && exit 0
  nice -n 19 ffmpeg -nostdin -loglevel error -y -i "$f" -an -vsync passthrough -vf "setpts=N/(25*TB),scale=960:720:flags=lanczos,setsar=1,format=yuv420p" -c:v libx264 -preset fast -crf 18 -g 25 -threads 2 $o.yarim.mp4 && mv $o.yarim.mp4 $o || echo "HATA $f"
  n=$(ffprobe -v error -select_streams v -count_frames -show_entries stream=nb_read_frames -of csv=p=0 "$f"); m=$(ffprobe -v error -select_streams v -count_packets -show_entries stream=nb_read_packets,width,height,avg_frame_rate -of csv=p=0 $o)
  echo "$k $b $n $m"; }
export -f bir
for k in "$@"; do mkdir -p $k/mp4; ls $k/ham/* | grep -v part$ | xargs -P 1 -I{} bash -c "bir $k {}" >> $k/mp4.txt; done
for k in "$@"; do sort -u $k/mp4.txt -o $k/mp4.txt; echo "$k $(grep -c . $k/mp4.txt) klip, hata $(grep -c HATA $k/mp4.txt), $(du -sm $k/mp4 | cut -f1) MB"; awk '{split($4,a,","); if ($3!=a[4]) print "kare sayisi farkli:", $0; t+=$3; h[a[3]]++} END {print "toplam kare", t; for (x in h) print "hiz", x, h[x]}' $k/mp4.txt; done
