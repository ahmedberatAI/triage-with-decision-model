#!/bin/bash
# NWPU: inen her videoyu hattin bicimine cevirir (720 satir, en boy orani korunur, 25 kare/s, kare atilmaz). test -> mp4/test. Goruntuye bakilmaz.
exec >> ~/proje/veri/nwpu/nwpu_cevir.log 2>&1
D=~/proje/veri/nwpu; cd $D; mkdir -p mp4/test; exec 9> cevir.kilit; flock -n 9 || exit 1
bir() { local y=$1 k=$2 b w h o W n m; b=$(basename $y .avi); o=mp4/$k/$b.mp4; [ -s $o ] && return
  IFS=, read w h < <(ffprobe -v error -select_streams v -show_entries stream=width,height -of csv=p=0 $y); W=$(( (w * 720 / h + 1) / 2 * 2 ))
  nice -n 10 ffmpeg -nostdin -loglevel error -y -threads 3 -i $y -an -vsync passthrough -vf "setpts=N/(25*TB),scale=$W:720:flags=bicubic,setsar=1,format=yuv420p" -c:v h264_nvenc -preset p6 -tune hq -rc vbr -cq 27 -b:v 0 \
    -g 250 -bf 3 -b_ref_mode middle -spatial-aq 1 -temporal-aq 1 $D/gecici_$k.mp4 || { echo "HATA $y"; return; }
  n=$(ffprobe -v error -select_streams v -count_packets -show_entries stream=nb_read_packets -of csv=p=0 $y | tr -dc 0-9); m=$(ffprobe -v error -select_streams v -count_packets -show_entries stream=nb_read_packets -of csv=p=0 $D/gecici_$k.mp4 | tr -dc 0-9)
  mv $D/gecici_$k.mp4 $o; echo "$k $b ${w}x$h $W $n $m" >> mp4/liste.txt; [ "$n" = "$m" ] || echo "KARE FARKI $b $n $m"; }
for i in $(seq 2000); do
  for k in test; do for y in $k/*.avi; do [ -f "$y" ] && [ -s "$y" ] && bir $y $k; done; done
  [ $(ls mp4/test | wc -l) -ge 242 ] && { touch mp4/cevirme_tamam; echo "CEVIRME BITTI $(date +%T)"; break; }
  sleep 10; done
