#!/bin/bash
# (WSL) S4'un secilen duragindan sonraki butun gelistirme olcumleri. Kullanim: bash s4_zincir.sh hazirlik | bash s4_zincir.sh egitimsiz | bash s4_zincir.sh DURAK   (biten adim atlanir)
N=${N:-5}; exec 9> ~/proje/egitim/s${N}z$1.kilit; flock -n 9 || { echo "zaten calisiyor"; exit 0; }
cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OZET_SURUM=0 GENIS=2 KARMA_AG=ayarli2/ms
P=~/proje/ortam/venv/bin/python; E=~/proje/egitim; S=~/proje/sonuclar/pc; D=$1; L=$E/s4_zincir.log; EK=$E/s$N/ek_$D.safetensors
log() { echo "$(date +%T) $*" >> $L; }
adim() { local ad="$1"; shift; log "BASLA $ad"; for i in 1 2 3; do "$@" >> $L 2>&1 && { log "TAMAM $ad"; return 0; }; log "TEKRAR $ad ($i)"; sleep 8; done; log "HATA $ad"; exit 1; }
if [ "$D" = hazirlik ]; then export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
  [ -s $E/ayarli2/ms/nwpu_Ms2.json ] || adim "hizli katman, dort yeni sozlesme" nice -n 5 $P s1_kucuk.py egit --kume ucsd behave caviar nwpu --havuz $E/ayarli2/havuz_a.jsonl --out $E/ayarli2/ms
  [ -s $E/karma_avenue_a.jsonl ] || adim "karma ayar klipleri" nice -n 5 $P karma.py klip --n 400 --tohum 48 --ek _a --jobs 10
  [ -s $S/avenue_normal_karma_a.jsonl ] || adim "karma gercek izler" nice -n 5 $P karma.py hazir --ek _a --jobs 10
  log "HAZIRLIK BITTI"; exit 0; fi
KD="$E/karma_shanghaitech_a.jsonl $E/karma_avenue_a.jsonl $S/shanghaitech_karma_a.jsonl $S/avenue_karma_a.jsonl $S/shanghaitech_normal_karma_a.jsonl $S/avenue_normal_karma_a.jsonl"
if [ "$D" = egitimsiz ]; then
  [ -s $S/avenue_normal_S30.jsonl ] || adim "S30: egitilmemis model" $P s1_kos.py kos --kume shanghaitech shanghaitech_normal avenue_normal --kol S30 --duzen eski
  [ -s $S/shanghaitech_SH30.npz ] || { adim "karma: egitilmemis model" $P karma.py model --kol S30 --duzen eski --dosya $KD; adim "karma: birlesim SH30" $P karma.py birlestir --kol S30 --ad SH30 --ek _a; }
  [ -s $S/sozlesme2_S30.json ] || adim "sozlesme testi, egitilmemis" $P sozlesme_testi2.py --ad S30 --duzen eski
  log "EGITIMSIZ BITTI"; exit 0; fi
for k in shanghaitech avenue shanghaitech_normal avenue_normal; do [ -s $S/${k}_S$N.jsonl ] || { [ -s $S/${k}_S${N}k$D.jsonl ] && cp $S/${k}_S${N}k$D.jsonl $S/${k}_S$N.jsonl; }; done; [ -s $S/sozlesme2_S${N}k$D.json ] && cp $S/sozlesme2_S${N}k$D.json $S/sozlesme2_S$N.json
[ -s $S/avenue_normal_S$N.jsonl ] || adim "S$N olaysiz videolar" $P s1_kos.py kos --kume shanghaitech_normal avenue_normal --ek $EK --kol S$N --duzen eski
[ -s $S/shanghaitech_SH$N.npz ] || { adim "karma: S$N yargilari" $P karma.py model --agirlik $EK --kol S$N --duzen eski --dosya $KD; adim "karma: birlesim" $P karma.py birlestir --kol S$N --ad SH$N --ek _a; }
[ -s $S/sozlesme2_S$N.json ] || adim "sozlesme testi S$N" $P sozlesme_testi2.py --ek $EK --ad S$N --duzen eski
[ -s $S/jevbench_s$N.json ] || adim "JevBench" $P pc_kos.py betik --ek $EK jevbench_denetimi.py --model x --cikti $S/jevbench_s$N.json
log "S$N ZINCIRI BITTI"
