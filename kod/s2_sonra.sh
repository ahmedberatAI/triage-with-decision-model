#!/bin/bash
# S2 egitimi bitince: durak secimi -> butun gelistirme olcumleri -> toplu tablo -> son ekin GGUF'u. Gunluk: ~/proje/egitim/s2_sonra.log
P=~/proje/ortam/venv/bin/python; cd ~/proje/kod; E=~/proje/egitim; S=~/proje/sonuclar/pc; export PYTHONWARNINGS=ignore
exec >> $E/s2_sonra.log 2>&1
exec 9> $E/s2_sonra.kilit; flock -n 9 || exit 1
log() { echo "$(date +%H:%M:%S) == $*"; }
while ! grep -q "S2 BITTI" $E/s2.log; do grep -q "^HATA: " $E/s2.log && { log "egitim hatasi"; exit 1; }; sleep 10; done
[ -s $E/s2_secim.txt ] || OMP_NUM_THREADS=2 $P s2_sec.py 2>&1 | grep -v "^\[labels\]"
D=$(cat $E/s2_secim.txt); [ -n "$D" ] || { log "secim yok"; exit 1; }
log "secilen durak $D, ek ozeti $(sha256sum $E/s2/ek_$D.safetensors | cut -c1-16)"
$P ek_gguf.py $E/s2/ek_$D.safetensors $E/s2_ek.gguf --model ~/proje/model/openchoice-v2-compact-Q4_K_M.gguf | tail -2 || log "HATA gguf"
bash s2_zincir.sh $D
grep -q "S2 ZINCIRI BITTI" $E/s2_zincir.log || { log "zincir tamamlanmadi"; exit 1; }
log "tablo"; bash s2_deger.sh 1000 gelistirme_s2 > $S/s2_deger_ozet.txt 2>&1
log "SONRASI BITTI"
