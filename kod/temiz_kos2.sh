#!/bin/bash
# Temiz test kumelerinde S4 kolunun kararlari (PC). Varsayilan S4: MODEL=S4 SUR=0 KEK=_a KRM=SH4, ayarli benzetim (GENIS=2, aglar ayarli2/ms, ek harfi d). S2 icin: MODEL=S2 SUR=2 KEK=_g KRM=SH2 GEN=1 AGK=genis/ms_g3 AH=g. Etiket OKUNMAZ. Kaldigi yerden surer.
#   bash temiz_kos2.sh cpu KUME...        -> genis benzetimle egitilen kucuk aglar (Msg, Ms2g, Ms2ag), karma girdileri
#   bash temiz_kos2.sh gpu EK KUME...     -> S2 ve SH2 kararlari
P=~/proje/ortam/venv/bin/python; cd ~/proje/kod; E=~/proje/egitim; S=~/proje/sonuclar/pc; D=~/proje/sonuclar/dumps; J=${JOBS:-5}
export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True GENIS=${GEN:-2} KARMA_AG=${AGK:-ayarli2/ms}
MODEL=${MODEL:-S4}; export OZET_SURUM=${SUR:-0}; KEK=${KEK:-_a}; KRM=${KRM:-SH4}; AH=${AH:-d}
KIP=$1; shift; [ $KIP = gpu ] && { EK=$1; shift; }; if [ "$EK" = yok ]; then E1=""; E2=""; else E1="--ek $EK"; E2="--agirlik $EK"; fi  # yok: egitimsiz model (S30)
exec >> $E/temiz2_$KIP.log 2>&1
exec 9> $E/temiz2_$KIP.kilit; flock -n 9 || { echo "zaten calisiyor"; exit 1; }
log() { echo "$(date +%H:%M:%S) == $*"; }
adim() { local ad="$1"; shift; log "$ad"; for i in 1 2 3; do "$@" && return 0; log "TEKRAR ($i): $*"; sleep 8; done; log "HATA: $*"; exit 1; }
log "TEMIZ2 BASLADI $KIP $*"
for k in "$@"; do
  H=$k; [ -d $D/${k}_normal ] && H="$k ${k}_normal"
  if [ $KIP = cpu ]; then
    mkdir -p $S/ag${AH}_$k
    [ -s $S/${k}_Ms2a$AH.jsonl ] || { adim "$k: kucuk aglar (genis benzetim)" $P s1_kucuk.py skor --kume $k --ag $E/$KARMA_AG --out $S/ag${AH}_$k --jobs $J
      for h in $H; do for a in Ms.npz Ms2.jsonl Ms2a.jsonl; do [ -f $S/ag${AH}_$k/${h}_$a ] && cp $S/ag${AH}_$k/${h}_$a $S/${h}_${a%.*}$AH.${a##*.}; done; done; }
    [ -s $E/karma_${k}$KEK.jsonl ] || adim "$k: karma, sentetik klipler" $P karma.py klip --kume $k --n 400 --tohum ${KT:-48} --ek $KEK --jobs $J
    for h in $H; do [ -s $S/${h}_karma$KEK.jsonl ] || adim "$h: karma, gercek izler" $P karma.py hazir --kume $h --ek $KEK --jobs $J; done
  else
    F=$E/karma_${k}$KEK.jsonl
    for h in $H; do [ -s $S/${h}_$MODEL.jsonl ] || adim "$h: $MODEL" $P s1_kos.py kos --kume $h $E1 --kol $MODEL --duzen eski; F="$F $S/${h}_karma$KEK.jsonl"; done
    [ -s $S/${k}_$KRM.npz ] || { adim "$k: karma, $MODEL yargilari" $P karma.py model $E2 --kol $MODEL --duzen eski --dosya $F; adim "$k: karma, birlesim" $P karma.py birlestir --kume $k --kol $MODEL --ad $KRM --ek $KEK; }
  fi
done
log "TEMIZ2 BITTI $KIP $*"
