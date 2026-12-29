#!/bin/bash
# Yalnizca goruntu kareleri cikarilir (dogruluk klasorleri *_gt ve .m dosyalari arsivde kalir), klip basina bir mp4 yapilir. 10 kare/s; ped1 4 kat, ped2 3 kat buyutulur.
D=~/proje/veri/ucsd; cd $D; mkdir -p kare mp4
nice -n 19 tar xzf UCSD_Anomaly_Dataset.tar.gz -C kare --wildcards --exclude='*/._*' '*/Test/Test[0-9][0-9][0-9]/*.tif' '*/Train/Train[0-9][0-9][0-9]/*.tif'
find kare -type d -name '*_gt' | wc -l; find kare -name '*.m*' | wc -l
bir() { local k=$1 p s o n; p=$(echo $k | grep -oE 'ped[12]'); s=4; [ $p = ped2 ] && s=3; o=mp4/${p}_$(basename $k).mp4
  nice -n 19 ffmpeg -nostdin -loglevel error -y -framerate 10 -start_number 1 -i $k/%03d.tif -vf "scale=iw*$s:ih*$s:flags=lanczos,format=yuv420p" -c:v libx264 -preset medium -crf 12 -g 10 -threads 2 $o || echo "HATA $k"
  n=$(ls $k/*.tif | wc -l); m=$(ffprobe -v error -select_streams v -count_packets -show_entries stream=nb_read_packets,width,height -of csv=p=0 $o); echo "$(basename $o .mp4) $n $m"; }
export -f bir; find kare -type d \( -path '*/Test/Test*' -o -path '*/Train/Train*' \) | sort | xargs -P 4 -I{} bash -c 'bir {}' > mp4.txt
grep -c . mp4.txt; grep HATA mp4.txt; awk '{split($3,a,","); if ($2!=a[3]) print "kare sayisi farkli", $0; k=substr($1,1,6); c[k]++; t[k]+=$2; b[k]=a[1]"x"a[2]} END {for (x in c) print x, "klip", c[x], "kare", t[x], b[x]}' mp4.txt | sort; du -sh mp4 kare
