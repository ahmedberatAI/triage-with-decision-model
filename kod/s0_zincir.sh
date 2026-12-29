#!/bin/bash
# S0 kosulari, onem sirasiyla; her adim kaldigi yerden surer. Kullanim: bash s0_zincir.sh
export KK_YARI=1; cd ~/proje/kod; M=~/proje/model/openchoice-v2-compact-Q4_K_M.gguf; E=~/proje/sonuclar/etiketsiz; G=~/proje/gunluk/s0_zincir.log
k() { echo "== $(date +%H:%M:%S) $*" >> $G; "$@" >> $G 2>&1 || echo "HATA: $*" >> $G; }
bitti() { echo "$1 $(date +%H:%M:%S)" >> $G; }
S="python3 s0_kos.py model --model $M"
SHT="--dataset shanghaitech --ozetler $E/shanghaitech_ozet.jsonl"; AVE="--dataset avenue --ozetler $E/avenue_ozet.jsonl"
# 1) asil S0, canli ritim
k $S $SHT --duzen secim --ritim 1.5 --out $E/shanghaitech_S0_secim.jsonl
k $S $AVE --duzen secim --ritim 1.5 --out $E/avenue_S0_secim.jsonl;                                    bitti ANA_BITTI
# 2) H2: sozlesme degisimi
k python3 sozlesme_degisimi.py --model $M --ozetler $E/shanghaitech_ozet.jsonl --out $E/sozlesme_degisimi.json;  bitti DEGISIM_BITTI
# 3) S0-T: tipik degerler eklenmis kilavuz
k $S $SHT --duzen secim --ritim 1.5 --sozlesme shanghaitech_t --out $E/shanghaitech_S0T_secim.jsonl
k $S $AVE --duzen secim --ritim 1.5 --sozlesme avenue_t --out $E/avenue_S0T_secim.jsonl;               bitti TIPIK_BITTI
# 4) S0-2G: secenekler ters sirada; duz kosuyla birlestirilir
for v in shanghaitech avenue; do
  k $S --dataset $v --ozetler $E/${v}_ozet.jsonl --duzen secim --ritim 1.5 --ters --out $E/${v}_S0_secim_ters.jsonl
  k python3 iki_gorunum.py $E/${v}_S0_secim.jsonl $E/${v}_S0_secim_ters.jsonl $E/${v}_S0-2G_secim.jsonl
done;                                                                                                  bitti IKIGORUNUM_BITTI
# 5) S0-canli: butun videolar kamera hizinda
k bash canli_tam.sh;                                                                                   bitti CANLI_BITTI
# 6) ifade duyarliligi
for p in p1 p2; do k $S $SHT --duzen secim --ritim 1.5 --ornek 300 --sozlesme shanghaitech_$p --out $E/sht300_secim_$p.jsonl; done; bitti DUYARLILIK_BITTI
# 7) ikincil duzen: 11 ayri soru
k $S $SHT --duzen soru11 --ritim 1.5 --out $E/shanghaitech_S0_soru11.jsonl
k $S $AVE --duzen soru11 --ritim 1.5 --out $E/avenue_S0_soru11.jsonl;                                  bitti SORU11_BITTI
# 8) kalan pencereler: 1 s ritmi (S0-ideal)
k $S $SHT --duzen secim --out $E/shanghaitech_S0_secim.jsonl
k $S $AVE --duzen secim --out $E/avenue_S0_secim.jsonl;                                                bitti ZINCIR_BITTI
