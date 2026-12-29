#!/bin/bash
# Temiz test kumelerinde butun kollarin kararlari (PC). Etiket OKUNMAZ; puanlama ayri adimdir (temiz_test.py). Kaldigi yerden surer; kume kume ilerler.
#   bash temiz_kos.sh cpu KUME...              -> kurallar, aktarilan etiketli kollar, kucuk aglar, ozetler, karma girdileri
#   bash temiz_kos.sh gpu EK DUZEN KUME...     -> S0, S1 ve SH kararlari
P=~/proje/ortam/venv/bin/python; cd ~/proje/kod; E=~/proje/egitim; S=~/proje/sonuclar/pc; ES=~/proje/sonuclar/etiketsiz; D=~/proje/sonuclar/dumps; J=${JOBS:-5}
export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
KIP=$1; shift; [ $KIP = gpu ] && { EK=$1; DZ=$2; shift 2; }
exec >> $E/temiz_$KIP.log 2>&1
exec 9> $E/temiz_$KIP.kilit; flock -n 9 || { echo "zaten calisiyor"; exit 1; }
log() { echo "$(date +%H:%M:%S) == $*"; }
adim() { log "$1"; shift; "$@" || { log "HATA (kod $?): $*"; exit 1; }; }
log "TEMIZ BASLADI $KIP $*"
for k in "$@"; do
  H=$k; [ -d $D/${k}_normal ] && H="$k ${k}_normal"
  for h in $H; do ls $D/$h/*.jsonl > /dev/null 2>&1 || { log "HATA: iz yok $h"; exit 1; }; done
  if [ $KIP = cpu ]; then
    [ -s $ES/${k}_C.npz ] || adim "$k: R0, C" $P etiketsiz_kos.py skor --dataset $k --jobs $J
    [ -s $ES/${k}_M_aktarim.npz ] || adim "$k: aktarilan D, R, Rortak, M" $P etiketli_kos.py --dataset $k --kip aktarim --jobs $J
    [ -d $D/${k}_normal ] && [ ! -s $ES/${k}_normal_M.npz ] && adim "$k olaysiz: kurallar ve etiketli kollar" $P normal_test.py skor --temiz $k --jobs $J
    for h in $H; do [ -s $ES/${h}_ozet.jsonl ] || adim "$h: S0 ozeti" $P s0_kos.py ozet --dataset $k --dumps $D/$h --out $ES/${h}_ozet.jsonl --adim 1.5 --jobs $J; done
    for h in $H; do [ -s $S/${h}_ozet2_1.5.jsonl ] || adim "$h: S1 ozeti" $P s1_kos.py ozet --kume $h --adim-s 1.5 --jobs $J; done
    [ -s $E/ms/${k}_Ms2.json ] || adim "$k: kucuk aglar, egitim" $P s1_kucuk.py egit --kume $k --havuz $E/havuz_ms.jsonl --out $E/ms
    [ -s $S/${k}_Ms2a.jsonl ] || adim "$k: kucuk aglar, skor" $P s1_kucuk.py skor --kume $k --ag $E/ms --out $S --jobs $J
    [ -s $E/karma_$k.jsonl ] || adim "$k: karma, sentetik klipler" $P karma.py klip --kume $k --n 400 --tohum 24 --jobs $J
    for h in $H; do [ -s $S/${h}_karma.jsonl ] || adim "$h: karma, gercek izler" $P karma.py hazir --kume $h --jobs $J; done
  else
    F=$E/karma_$k.jsonl
    for h in $H; do
      [ -s $ES/${h}_S0_secim.jsonl ] || adim "$h: S0" $P pc_kos.py kos --dataset $k --ozetler $ES/${h}_ozet.jsonl --out $ES/${h}_S0_secim.jsonl
      [ -s $S/${h}_S1.jsonl ] || adim "$h: S1" $P s1_kos.py kos --kume $h --ek $EK --kol S1 --duzen $DZ
      F="$F $S/${h}_karma.jsonl"; done
    [ -s $S/${k}_SH.npz ] || { adim "$k: karma, S1 yargilari" $P karma.py model --agirlik $EK --kol S1 --duzen $DZ --dosya $F; adim "$k: karma, birlesim" $P karma.py birlestir --kume $k --kol S1 --ad SH; }
  fi
done
log "TEMIZ BITTI $KIP $*"
