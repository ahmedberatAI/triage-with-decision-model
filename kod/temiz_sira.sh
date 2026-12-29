#!/bin/bash
# Temiz kumeleri, izleri denetlenip isaretlendikce (egitim/iz_tamam_KUME) sirayla isler. bash temiz_sira.sh cpu|gpu
E=~/proje/egitim; cd ~/proje/kod; KIP=$1; exec >> $E/temiz_sira_$KIP.log 2>&1; exec 9> $E/temiz_sira_$KIP.kilit; flock -n 9 || exit 1
[ $KIP = gpu ] && while ! grep -q "SONRASI BITTI" $E/sonrasi.log; do sleep 10; done
for k in ucsd behave caviar nwpu; do
  while [ ! -f $E/iz_tamam_$k ]; do sleep 5; done
  if [ $KIP = cpu ]; then nice -n 10 bash temiz_kos.sh cpu $k; else while ! grep -q "TEMIZ BITTI cpu $k" $E/temiz_cpu.log; do sleep 5; done; bash temiz_kos.sh gpu $E/d2_$(cat $E/secim.txt)/ek_en_iyi.safetensors $(cat $E/secim.txt) $k; fi
  echo "$(date +%T) $KIP $k kod $?"; done; echo "SIRA BITTI $KIP"
