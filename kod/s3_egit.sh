#!/bin/bash
# (WSL) S3/S4 egitimi: S0'in istemi ve JSON ozeti (OZET_SURUM=0), kisa takvim. HAVUZ: ornek klasoru ve ekleri (S3: genis, _g3/_dog3); KORU: egitimsiz modele bagli kalma agirligi. Her durakta iki gelistirme kumesinin test videolarinda kosulur.
# Kullanim: bash s3_egit.sh [cikti adi] [takvim] [durak ...]
exec 9> ~/proje/egitim/s3.kilit; flock -n 9 || { echo "zaten calisiyor"; exit 0; }
cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OZET_SURUM=0
P=~/proje/ortam/venv/bin/python; E=~/proje/egitim; AD=${1:-s3}; N=${2:-400}; shift 2; D=${*:-100 200 300 400}; O=$E/$AD; mkdir -p $O; L=$E/$AD.log
A=${ADIM:-$E/genis/adim_g3.jsonl}; V=${DOG:-$E/genis/adim_dog3.jsonl}
KOL=$(echo $AD | tr a-z A-Z); while [ ! -s $A ] || pgrep -f "s1_veri.py kur" > /dev/null; do sleep 5; done
while pgrep -f "s1_kos.py|karma.py model|sozlesme_testi2.py|jevbench|alfa_tara.py|ek_denetimi.py pc" > /dev/null; do sleep 5; done
for d in $D; do
  for dene in 1 2 3; do grep -q "DOGRULAMA $d:" $O/gunluk.txt 2>/dev/null && break; sleep 6; echo "$(date +%T) egitim -> $d" >> $L
    $P s1_egit.py egit --adimlar $A --dogrula $V --koru ${KORU:-0} ${BASLA:+--basla $BASLA} --dog-n 60 --hedef hepsi --lr 2e-4 --duzen eski --out $O --n $N --dur $d --aralik 100 --sakla 50 >> $L 2>&1 || echo "HATA egitim $d, cikis $?" >> $L; done
  grep -q "DOGRULAMA $d:" $O/gunluk.txt || { echo "HATA: $d tamamlanamadi" >> $L; exit 1; }
  for i in 1 2 3; do [ -s ~/proje/sonuclar/pc/avenue_${KOL}k$d.jsonl ] && break; sleep 5; $P s1_kos.py kos --kume shanghaitech avenue --ek $O/ek_$d.safetensors --kol ${KOL}k$d --duzen eski 2>&1 | grep -E "pencere|Error" >> $L; done
  echo "$(date +%T) durak $d tamam" >> $L
done; echo "$(date +%T) $KOL BITTI" >> $L
