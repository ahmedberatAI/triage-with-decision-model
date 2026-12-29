#!/bin/bash
# Zincir bitince, karar gerektirmeyen adimlar: gelistirme karsilastirmasi, esit butce, kart motoru denetiminin PC tarafi, son ekin GGUF'u. Gunluk: ~/proje/egitim/sonrasi.log
P=~/proje/ortam/venv/bin/python; cd ~/proje/kod; E=~/proje/egitim; S=~/proje/sonuclar/pc; export PYTHONWARNINGS=ignore PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
exec >> $E/sonrasi.log 2>&1
exec 9> $E/sonrasi.kilit; flock -n 9 || exit 1
log() { echo "$(date +%H:%M:%S) == $*"; }
while ! grep -q "ZINCIR BITTI" $E/zincir.log; do sleep 10; done
D=$(cat $E/secim.txt); EK=$E/d2_$D/ek_en_iyi.safetensors
log "ek ozeti $(sha256sum $EK | cut -c1-16)"
log "karsilastirma"; bash s1_deger.sh 1000 > $S/s1_deger_ozet.txt 2>&1 || log "HATA deger"
log "motor denetimi, PC tarafi"
$P ek_denetimi.py pc --pencere $S/ek_pencere.json --ek $E/ara/ek_1800.safetensors --out $S/ek_pc_1800.json || log "HATA pc 1800"
$P ek_denetimi.py pc --pencere $S/ek_pencere.json --ek $EK --out $S/ek_pc_son.json || log "HATA pc son"
$P ek_gguf.py $EK $E/s1_ek.gguf --model ~/proje/model/openchoice-v2-compact-Q4_K_M.gguf || log "HATA gguf"
log "esit butce"; bash s1_butce.sh 300 > $S/s1_butce_ozet.txt 2>&1 || log "HATA butce"
log "SONRASI BITTI"
