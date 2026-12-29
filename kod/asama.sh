#!/bin/bash
# Skorlarin asamali acilmasi (ON_KAYIT.md, 21.05). Kullanim: bash asama.sh 1|2|hepsi GECIKME_MS [ek S0 kollari: ad=dosya ...]
# 1: ShanghaiTech gelistirme bolmesi (74 video); 2: ShanghaiTech test bolmesi (33) + Avenue (21); hepsi: 107 videoluk birincil tablo
cd ~/proje/kod; export OPENBLAS_NUM_THREADS=1; E=~/proje/sonuclar/etiketsiz; A=${1:?}; G=${2:?}; shift 2
kol() { for k in $1; do echo -n "$k=$E/$2_${k}_$3.npz "; done; }
# etiketsiz S0 kollari: dosyasi hazir olan her kosu eklenir; @aralik,gecikme verilmeyenler canli ritim ve olculen gecikmeyle puanlanir
s0() { local e s="S0=$E/$1_S0_secim.jsonl"; for e in S0-P:S0-P_secim S0-T:S0T_secim S0-2G:S0-2G_secim; do [ -s $E/$1_${e#*:}.jsonl ] && s="$s ${e%%:*}=$E/$1_${e#*:}.jsonl"; done
  grep -q "^IDEAL_BITTI" ~/proje/gunluk/s0_zincir.log && s="$s S0-ideal=$E/$1_S0_secim.jsonl@1.0,0"
  grep -q "^SORU11_BITTI" ~/proje/gunluk/s0_zincir.log && s="$s S0-11=$E/$1_S0_soru11.jsonl@1.5,0 S0-secim0=$E/$1_S0_secim.jsonl@1.5,0"; echo "$s"; }
d() { local ds=$1 c=""; shift; [ -s $E/${ds}_S0-canli.npz ] && c="--ek-kol S0-canlı=$E/${ds}_S0-canli.npz"; python3 etiketsiz_kos.py deger --dataset $ds --kd S0 S0-P --cift S0-P:S0 S0-P+:S0+ KD-P:KD KD:S0 KD-P:S0-P S0-canlı:S0 S0-2G:S0 S0-ideal:S0 S0-11:S0-secim0 --gecikme-ms $G $c "$@"; }
case $A in
 1) O="--videolar $E/shanghaitech_bolme.json --bolme train+val"
    d shanghaitech --s0 $(s0 shanghaitech) "$@" --kol $(kol "D R M M10" shanghaitech capraz) $O --ek _asama1
    d shanghaitech --s0 $(s0 shanghaitech) "$@" --kol $(kol "D R M M10" shanghaitech capraz) $O --ayni-ritim --ek _asama1_ritim > $E/asama1_ritim.txt; sed -n 1,16p $E/asama1_ritim.txt;;
 2) O="--videolar $E/shanghaitech_bolme.json --bolme test"
    d shanghaitech --s0 $(s0 shanghaitech) "$@" --kol $(kol "D R M M10" shanghaitech bolme) $O --esit-yakalama 0.8 --ek _test
    d avenue --s0 $(s0 avenue) --kol $(kol "D R Rortak M" avenue aktarim) --ek _aktarim
    d avenue --s0 $(s0 avenue) --kol $(kol "D R Rortak M" avenue aktarim) --ayni-ritim --ek _aktarim_ritim > $E/asama2_ritim.txt; sed -n 1,16p $E/asama2_ritim.txt;;
 hepsi) for k in capraz sahne; do d shanghaitech --s0 $(s0 shanghaitech) "$@" --kol $(kol "D R M M10" shanghaitech $k) --ek _$k; done;;
esac
