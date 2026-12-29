#!/bin/bash
# Etiketli kollarin butun ayarlari, bilesik olay F1'ine gore (islemci; oncelik dusuk). Kullanim: bash etiketli_hepsi.sh
export OPENBLAS_NUM_THREADS=1; cd ~/proje/kod; G=~/proje/gunluk/etiketli_yeni.log; : > $G
for h in vk hepsi; do for k in capraz bolme sahne; do echo "== $(date +%H:%M:%S) $k $h" >> $G; nice -n 10 python3 etiketli_kos.py --dataset shanghaitech --kip $k --hedef $h --jobs 6 2>&1 | grep -v "^\[labels\]" >> $G; done
  echo "== $(date +%H:%M:%S) aktarim $h" >> $G; nice -n 10 python3 etiketli_kos.py --dataset avenue --kip aktarim --hedef $h --jobs 6 2>&1 | grep -v "^\[labels\]" >> $G; done
echo "ETIKETLI_BITTI $(date +%H:%M:%S)" >> $G
