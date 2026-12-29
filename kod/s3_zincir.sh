#!/bin/bash
# (WSL) S3'un secilen duragindan sonraki butun gelistirme olcumleri. Kullanim: bash s3_zincir.sh hazirlik | bash s3_zincir.sh DURAK   (biten adim atlanir)
exec 9> ~/proje/egitim/s3z.kilit; flock -n 9 || { echo "zaten calisiyor"; exit 0; }
cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OZET_SURUM=0 GENIS=1 KARMA_AG=genis/ms_g3
P=~/proje/ortam/venv/bin/python; E=~/proje/egitim; S=~/proje/sonuclar/pc; D=$1; L=$E/s3_zincir.log; EK=$E/s3/ek_$D.safetensors
log() { echo "$(date +%T) $*" >> $L; }
adim() { local ad="$1"; shift; log "BASLA $ad"; for i in 1 2 3; do "$@" >> $L 2>&1 && { log "TAMAM $ad"; return 0; }; log "TEKRAR $ad ($i)"; sleep 8; done; log "HATA $ad"; exit 1; }
if [ "$D" = hazirlik ]; then export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
  [ -s $E/karma_avenue_j.jsonl ] || adim "karma ayar klipleri" nice -n 5 $P karma.py klip --n 400 --tohum 38 --ek _j --jobs 10
  [ -s $S/avenue_normal_karma_j.jsonl ] || adim "karma gercek izler" nice -n 5 $P karma.py hazir --ek _j --jobs 10
  log "HAZIRLIK BITTI"; exit 0; fi
KD="$E/karma_shanghaitech_j.jsonl $E/karma_avenue_j.jsonl $S/shanghaitech_karma_j.jsonl $S/avenue_karma_j.jsonl $S/shanghaitech_normal_karma_j.jsonl $S/avenue_normal_karma_j.jsonl"
if [ "$D" = egitimsiz ]; then
  [ -s $S/avenue_normal_S30.jsonl ] || adim "S30: egitilmemis model" $P s1_kos.py kos --kume shanghaitech shanghaitech_normal avenue_normal --kol S30 --duzen eski
  [ -s $S/shanghaitech_SH30.npz ] || { adim "karma: egitilmemis model" $P karma.py model --kol S30 --duzen eski --dosya $KD; adim "karma: birlesim SH30" $P karma.py birlestir --kol S30 --ad SH30 --ek _j; }
  [ -s $S/sozlesme2_S30.json ] || adim "sozlesme testi, egitilmemis" $P sozlesme_testi2.py --ad S30 --duzen eski
  log "EGITIMSIZ BITTI"; exit 0; fi
for k in shanghaitech avenue; do [ -s $S/${k}_S3.jsonl ] || cp $S/${k}_S3k$D.jsonl $S/${k}_S3.jsonl; done
[ -s $S/avenue_normal_S3.jsonl ] || adim "S3 olaysiz videolar" $P s1_kos.py kos --kume shanghaitech_normal avenue_normal --ek $EK --kol S3 --duzen eski
[ -s $S/shanghaitech_SH3.npz ] || { adim "karma: S3 yargilari" $P karma.py model --agirlik $EK --kol S3 --duzen eski --dosya $KD; adim "karma: birlesim" $P karma.py birlestir --kol S3 --ad SH3 --ek _j; }
[ -s $S/sozlesme2_S3.json ] || adim "sozlesme testi S3" $P sozlesme_testi2.py --ek $EK --ad S3 --duzen eski
[ -s $S/jevbench_s3.json ] || adim "JevBench" $P pc_kos.py betik --ek $EK jevbench_denetimi.py --model x --cikti $S/jevbench_s3.json
log "S3 ZINCIRI BITTI"
