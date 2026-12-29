#!/bin/bash
# (WSL) S5'in (N=5) duragi secildikten sonra butun GPU isleri, sirayla ve gozetimsiz. Etiket okunmaz (temiz kumelerin etiketleri bu makinede yoktur). Biten adim atlanir.
export N=${N:-5}; exec 9> ~/proje/egitim/gpu_sira.kilit; flock -n 9 || exit 0
cd ~/proje/kod; E=~/proje/egitim; L=$E/gpu_sira.log; T="ucsd behave caviar"
while ! grep -q "DURAKLAR BITTI" $E/s${N}_duraklar.log; do sleep 5; done; sleep 6
D=$(cat $E/s${N}_secim.txt); echo "$(date +%T) secilen durak $D" >> $L; [ -s $E/s$N/ek_$D.safetensors ] || exit 1
k() { echo "$(date +%T) BASLA $*" >> $L; "$@"; echo "$(date +%T) kod $? $*" >> $L; sleep 6; }
k bash s4_zincir.sh $D
k bash s4_zincir.sh egitimsiz
MODEL=S$N KRM=SH$N k bash temiz_kos2.sh gpu $E/s$N/ek_$D.safetensors $T
k bash temiz_kos.sh gpu $E/d2_eski/ek_en_iyi.safetensors eski $T
MODEL=S30 KRM=SH30 k bash temiz_kos2.sh gpu yok $T
k bash s1_zincir.sh
echo "$(date +%T) GPU SIRASI BITTI" >> $L
