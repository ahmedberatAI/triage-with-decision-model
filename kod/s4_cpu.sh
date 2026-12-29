#!/bin/bash
# (WSL) S4'un islemci isleri: hizli katman, karma girdileri (gelistirme + temiz kumeler). Etiket okunmaz.
cd ~/proje/kod; nice -n 6 bash s4_zincir.sh hazirlik; JOBS=9 nice -n 6 bash temiz_kos2.sh cpu ucsd behave caviar; echo "$(date +%T) S4 CPU BITTI" >> ~/proje/egitim/s4_zincir.log
