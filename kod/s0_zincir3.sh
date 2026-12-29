#!/bin/bash
# Kalan butun adimlar, sirayla; ayni anda yalnizca bir agir is calisir. Her adim kaldigi yerden surer: kart yeniden baslarsa ayni komut yeterlidir.
exec 9> ~/proje/gunluk/zincir.kilit; flock -n 9 || { echo "zincir zaten calisiyor"; exit 1; }
export KK_YARI=1 OPENBLAS_NUM_THREADS=2; cd ~/proje/kod; M=~/proje/model/openchoice-v2-compact-Q4_K_M.gguf; E=~/proje/sonuclar/etiketsiz; G=~/proje/gunluk/s0_zincir.log
k() { echo "== $(date +%H:%M:%S) $*" >> $G; "$@" >> $G 2>&1 9>&- || echo "HATA: $*" >> $G; sync; }
bitti() { grep -q "^$1 " $G || echo "$1 $(date +%H:%M:%S)" >> $G; sync; }
var() { grep -q "^$1 " $G; }
( exec 9>&-; while sleep 10; do echo "$(date +%H:%M:%S) gpu $(cat /sys/devices/gpu.0/load) $(for z in /sys/class/thermal/thermal_zone*; do echo -n "$(( $(cat $z/temp) / 1000 )) "; done) bos_MB $(( $(awk '/MemAvailable/{print $2}' /proc/meminfo) / 1024 ))"; done >> ~/proje/gunluk/izle.log ) & I=$!; trap "kill $I" EXIT
echo "== $(date +%H:%M:%S) ZINCIR3 basladi" >> $G
S="python3 s0_kos.py model --model $M"
SHT="--dataset shanghaitech --ozetler $E/shanghaitech_ozet.jsonl"; AVE="--dataset avenue --ozetler $E/avenue_ozet.jsonl"
# 1) S0-P: pencerenin butun karelerini kapsayan ozet
var PENCERE_BITTI || { for v in avenue shanghaitech; do k $S --dataset $v --ozetler $E/${v}_ozetP.jsonl --duzen secim --ritim 1.5 --sozlesme ${v}_p --out $E/${v}_S0-P_secim.jsonl; done; bitti PENCERE_BITTI; }
# 2) normal video testi: dokum -> ozet -> kural/ag skorlari -> S0-P ve S0
var NORMAL_BITTI || {
  k bash dokum_normal.sh avenue; while [ ! -e ~/proje/veri/shanghaitech/training/HAZIR ]; do sleep 5; done; k bash dokum_normal.sh shanghaitech
  for v in avenue shanghaitech; do D=~/proje/sonuclar/dumps/${v}_normal
    [ -s $E/${v}_normal_ozet.jsonl ] || k python3 s0_kos.py ozet --dataset $v --dumps $D --out $E/${v}_normal_ozet.jsonl --adim 1.5
    [ -s $E/${v}_normal_ozetP.jsonl ] || k python3 s0_kos.py ozet --dataset $v --dumps $D --out $E/${v}_normal_ozetP.jsonl --adim 1.5 --tepe; done
  k python3 normal_test.py skor
  for v in avenue shanghaitech; do
    k $S --dataset $v --ozetler $E/${v}_normal_ozetP.jsonl --duzen secim --ritim 1.5 --sozlesme ${v}_p --out $E/${v}_normal_S0-P_secim.jsonl
    k $S --dataset $v --ozetler $E/${v}_normal_ozet.jsonl --duzen secim --ritim 1.5 --out $E/${v}_normal_S0_secim.jsonl; done
  bitti NORMAL_BITTI; }
# 3) S0-canli: butun videolar kamera hizinda (bu sirada kartta baska is yapilmaz)
var CANLI_BITTI || { k bash canli_tam.sh; bitti CANLI_BITTI; }
# 4) S0-T: tipik degerler eklenmis kilavuz
var TIPIK_BITTI || { k $S $SHT --duzen secim --ritim 1.5 --sozlesme shanghaitech_t --out $E/shanghaitech_S0T_secim.jsonl
  k $S $AVE --duzen secim --ritim 1.5 --sozlesme avenue_t --out $E/avenue_S0T_secim.jsonl; bitti TIPIK_BITTI; }
# 5) S0-2G: secenekler ters sirada; duz kosuyla birlestirilir
var IKIGORUNUM_BITTI || { for v in shanghaitech avenue; do
    k $S --dataset $v --ozetler $E/${v}_ozet.jsonl --duzen secim --ritim 1.5 --ters --out $E/${v}_S0_secim_ters.jsonl
    k python3 iki_gorunum.py $E/${v}_S0_secim.jsonl $E/${v}_S0_secim_ters.jsonl $E/${v}_S0-2G_secim.jsonl; done; bitti IKIGORUNUM_BITTI; }
# 6) ifade duyarliligi
var DUYARLILIK_BITTI || { for p in p1 p2; do k $S $SHT --duzen secim --ritim 1.5 --ornek 300 --sozlesme shanghaitech_$p --out $E/sht300_secim_$p.jsonl; done; bitti DUYARLILIK_BITTI; }
# 7) sayisal sinir ek denemesi; 8) motor denetimi: acik karar sinavi
var EK_BITTI || { k python3 sozlesme_ek.py --model $M --ozetler $E/shanghaitech_ozet.jsonl --out $E/sozlesme_ek.json; bitti EK_BITTI; }
var JEVBENCH_BITTI || { k python3 jevbench_denetimi.py --model $M --cikti $E/jevbench.json; bitti JEVBENCH_BITTI; }
# 9) kalan pencereler: 1 s ritmi (S0-ideal)
var IDEAL_BITTI || { k $S $SHT --duzen secim --out $E/shanghaitech_S0_secim.jsonl; k $S $AVE --duzen secim --out $E/avenue_S0_secim.jsonl; bitti IDEAL_BITTI; }
# 10) ikincil duzen: 11 ayri soru
var SORU11_BITTI || { k $S $SHT --duzen soru11 --ritim 1.5 --out $E/shanghaitech_S0_soru11.jsonl; k $S $AVE --duzen soru11 --ritim 1.5 --out $E/avenue_S0_soru11.jsonl; bitti SORU11_BITTI; }
bitti ZINCIR_BITTI
