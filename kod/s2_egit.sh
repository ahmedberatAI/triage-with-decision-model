#!/bin/bash
# (WSL) S2 egitimi: duzeltilmis genis benzetim, olcum metninin 2. surumu, sifirdan ek. Her durakta gelistirme kumelerinin test videolarinda kosulur.
# Kaldigi yerden surer. Kullanim: bash s2_egit.sh [cikti adi] [takvim] [durak ...]
exec 9> ~/proje/egitim/s2.kilit; flock -n 9 || { echo "zaten calisiyor"; exit 0; }
cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OZET_SURUM=2
P=~/proje/ortam/venv/bin/python; E=~/proje/egitim; AD=${1:-s2}; N=${2:-1200}; shift 2; D=${*:-200 400 600 800 1000 1200}; O=$E/$AD; mkdir -p $O; L=$E/$AD.log
while pgrep -f "s1_kos.py|karma.py model|sozlesme_testi2.py|jevbench|alfa_tara.py|ek_denetimi.py pc" > /dev/null; do sleep 5; done
for d in $D; do
  for dene in 1 2 3; do grep -q "DOGRULAMA $d:" $O/gunluk.txt 2>/dev/null && break; sleep 8; echo "$(date +%T) egitim -> $d" >> $L
    $P s1_egit.py egit --adimlar $E/genis/adim_g.jsonl --dogrula $E/genis/adim_dog2.jsonl --dog-n 60 --hedef hepsi --lr 2e-4 --duzen eski --out $O --n $N --dur $d --aralik 200 --sakla 50 >> $L 2>&1 || echo "HATA egitim $d, cikis $?" >> $L; done
  grep -q "DOGRULAMA $d:" $O/gunluk.txt || { echo "HATA: $d tamamlanamadi" >> $L; exit 1; }
  [ -s ~/proje/sonuclar/pc/avenue_S2k$d.jsonl ] || $P s1_kos.py kos --kume shanghaitech avenue --ek $O/ek_$d.safetensors --kol S2k$d --duzen eski 2>&1 | grep -E "pencere|Error" >> $L
  echo "$(date +%T) durak $d tamam" >> $L
done; echo "$(date +%T) S2 BITTI" >> $L
