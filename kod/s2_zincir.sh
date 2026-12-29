#!/bin/bash
# (WSL) S2'nin secilen duragindan sonraki butun gelistirme olcumleri. Kullanim: bash s2_zincir.sh DURAK   (biten adim atlanir)
exec 9> ~/proje/egitim/s2z.kilit; flock -n 9 || { echo "zaten calisiyor"; exit 0; }
cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OZET_SURUM=2 GENIS=1 KARMA_AG=genis/ms_g3
P=~/proje/ortam/venv/bin/python; E=~/proje/egitim; S=~/proje/sonuclar/pc; D=$1; L=$E/s2_zincir.log; EK=$E/s2/ek_$D.safetensors; EG=${2:-}
log() { echo "$(date +%T) $*" >> $L; }
adim() { local ad="$1"; shift; log "BASLA $ad"; for i in 1 2 3; do "$@" >> $L 2>&1 && { log "TAMAM $ad"; return 0; }; log "TEKRAR $ad ($i)"; sleep 8; done; log "HATA $ad"; exit 1; }
# once GPU istemeyen hazirlik: karmanin ayar klipleri ve gercek izlerin hizli skorlari
if [ "$D" = hazirlik ]; then export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
  [ -s $E/karma_avenue_g.jsonl ] || adim "karma ayar klipleri" nice -n 5 $P karma.py klip --n 400 --tohum 38 --ek _g --jobs 10
  [ -s $S/avenue_normal_karma_g.jsonl ] || adim "karma gercek izler" nice -n 5 $P karma.py hazir --ek _g --jobs 10
  log "HAZIRLIK BITTI"; exit 0; fi
for k in shanghaitech avenue; do [ -s $S/${k}_S2.jsonl ] || cp $S/${k}_S2k$D.jsonl $S/${k}_S2.jsonl; done
[ -s $S/avenue_normal_S2.jsonl ] || adim "S2 olaysiz videolar" $P s1_kos.py kos --kume shanghaitech_normal avenue_normal --ek $EK --kol S2 --duzen eski
KD="$E/karma_shanghaitech_g.jsonl $E/karma_avenue_g.jsonl $S/shanghaitech_karma_g.jsonl $S/avenue_karma_g.jsonl $S/shanghaitech_normal_karma_g.jsonl $S/avenue_normal_karma_g.jsonl"
[ -s $S/shanghaitech_SH2.npz ] || { adim "karma: S2 yargilari" $P karma.py model --agirlik $EK --kol S2 --duzen eski --dosya $KD; adim "karma: birlesim" $P karma.py birlestir --kol S2 --ad SH2 --ek _g; }
[ -s $S/sozlesme2_S2.json ] || adim "sozlesme testi S2" $P sozlesme_testi2.py --ek $EK --ad S2 --duzen eski
[ -s $S/jevbench_s2.json ] || adim "JevBench" $P pc_kos.py betik --ek $EK jevbench_denetimi.py --model x --cikti $S/jevbench_s2.json
[ -s $S/avenue_normal_S20.jsonl ] || adim "S20: egitilmemis model, 2. surum metin" $P s1_kos.py kos --kume shanghaitech avenue shanghaitech_normal avenue_normal --kol S20 --duzen eski
[ -s $S/sozlesme2_S0z.json ] || adim "sozlesme testi, egitilmemis (2. surum)" $P sozlesme_testi2.py --ad S0z --duzen eski
[ -s $S/shanghaitech_SH20.npz ] || { adim "karma: egitilmemis model" $P karma.py model --kol S20 --duzen eski --dosya $KD; adim "karma: birlesim SH20" $P karma.py birlestir --kol S20 --ad SH20 --ek _g; }
log "S2 ZINCIRI BITTI"
