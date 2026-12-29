#!/bin/bash
# Kart, sirayla: gosterim akisi (Ingilizce ve Turkce cumle, 11,1. saniyede eklenir) -> D4b: onerilen duzen canli, onceki kosunun 12 ShanghaiTech videosu
# -> D4c: calisirken sozlesme degistirme (6 s'de bir; ayni 12 video)
while pgrep -f "[k]uyruk1.sh" > /dev/null; do sleep 3; done; sleep 15
cd ~/proje/kod_29; S=~/proje/sonuclar; G=~/proje/veri/gosterim/gosterim01.mp4
A=$(for f in $S/canli_son_shanghaitech_sc/*.meta.json; do python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['source'])" $f; done)
EKLE=shanghaitech_tekerlek@11.1 bash canli3.sh gosterim_en shanghaitech 24 shanghaitech_davranis $G; sleep 30
EKLE=shanghaitech_tekerlek_tr@11.1 bash canli3.sh gosterim_tr shanghaitech 24 shanghaitech_davranis $G; sleep 45
PARCA=4 PARCA_ARA=60 bash canli3.sh od_shanghaitech shanghaitech 24 shanghaitech_tekerlek $A; sleep 60
DEGISIM=6 PARCA=6 PARCA_ARA=60 bash canli3.sh degisim shanghaitech 24 shanghaitech $A
echo "KUYRUK2 BITTI"
