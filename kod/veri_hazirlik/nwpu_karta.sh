#!/bin/bash
# (Git Bash) cevrilen NWPU kliplerini genisligine gore karta yollar; kartin diski 700 MB'in altina inerse bekler. Karttaki dongu: nwpu_dongu.sh
G=/tmp/nwpu_gonder; mkdir -p $G; K=$HOME/triage-with-decision-model/kod; B="ssh -o BatchMode=yes -o ConnectTimeout=8 jetson"
export MSYS_NO_PATHCONV=1; W() { wsl.exe -d Ubuntu-24.04 -- bash -c "$1" | tr -d '\000\r'; }; touch $G/giden.txt
while :; do
  W "cat /home/USER/proje/veri/nwpu/mp4/liste.txt 2>/dev/null" | awk '$1=="test"{print $2, $4}' | sort -u > $G/liste.txt
  yeni=0
  while read -r v w <&3; do
    grep -qx "$v" $G/giden.txt && continue; yeni=1
    while bos=$($B "df -m ~ | tail -1" 2>/dev/null < /dev/null | awk '{print $4}'); [ -z "$bos" ] || [ "$bos" -lt 700 ]; do sleep 20; done
    wsl.exe -d Ubuntu-24.04 -- bash -c "cat /home/USER/proje/veri/nwpu/mp4/test/$v.mp4" < /dev/null > $G/$v.mp4
    bash $K/karta_kopya.sh $G/$v.mp4 proje/veri/nwpu/gelen/$v.part < /dev/null | grep -q ayni && $B "mkdir -p proje/veri/nwpu/mp4_$w && mv proje/veri/nwpu/gelen/$v.part proje/veri/nwpu/mp4_$w/$v.mp4" 2>/dev/null < /dev/null && echo $v >> $G/giden.txt
    rm -f $G/$v.mp4
  done 3< $G/liste.txt
  [ $(wc -l < $G/giden.txt) -ge 242 ] && break; [ $yeni = 0 ] && sleep 15
done
$B "touch proje/veri/nwpu/gonderim_tamam" 2>/dev/null; echo "GONDERIM BITTI $(date +%T) $(wc -l < $G/giden.txt)"
