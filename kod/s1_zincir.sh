#!/bin/bash
# S1 zinciri: istem duzeni denemesi -> kayitli kuralla secim -> tam egitim -> puanlama. Kaldigi yerden surer; gunluk: ~/proje/egitim/zincir.log
P=~/proje/ortam/venv/bin/python; cd ~/proje/kod; E=~/proje/egitim; S=~/proje/sonuclar/pc; ES=~/proje/sonuclar/etiketsiz
export PYTHONWARNINGS=ignore PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
exec >> $E/zincir.log 2>&1
exec 9> $E/zincir.kilit; flock -n 9 || { echo "$(date +%H:%M:%S) zaten calisiyor"; exit 1; }
log() { echo "$(date +%H:%M:%S) == $*"; }
adim() { log "$1"; shift; "$@" || log "HATA (kod $?): $*"; }
log "ZINCIR BASLADI"
while pgrep -f duman.sh > /dev/null; do sleep 3; done
AYAR="--adimlar $E/adim_a.jsonl --dogrula $E/adim_dog.jsonl --n 2400 --hedef hepsi --lr 2e-4"
for d in yeni eski; do
  grep -q "DOGRULAMA 160:" $E/d2_$d/gunluk.txt 2>/dev/null || adim "duzen denemesi: $d" $P s1_egit.py egit $AYAR --dog-n 40 --out $E/d2_$d --duzen $d --dur 160 --aralik 80
done
[ -s $E/secim.txt ] || adim "duzen secimi" $P - <<'PY'
import os, re, time
E = os.path.expanduser("~/proje/egitim/")
def oku(d, n):
    m = re.findall(r"(?:DOGRULAMA %d|egitimden once): (kayip ([0-9.]+).*)" % n if n == 0 else r"DOGRULAMA %d: (kayip ([0-9.]+).*)" % n, open(E + "d2_%s/gunluk.txt" % d).read()); return m[-1]
def once(d): return re.findall(r"egitimden once: (kayip ([0-9.]+).*)", open(E + "d2_%s/gunluk.txt" % d).read())[-1]
y, e = oku("yeni", 160), oku("eski", 160); sec = "eski" if float(e[1]) < float(y[1]) - 0.02 else "yeni"
open("ON_KAYIT.md", "a", encoding="utf-8", newline="\n").write("""- %s: **İstem düzeni seçildi (kayıtlı kural, yalnızca sentetik doğrulama).** 160 özdeş adım sonunda doğrulama kaybı (640 örnek): yeni düzen %s (eğitimden önce %s), eski düzen %s (eğitimden önce %s). Seçilen: **%s düzen**. Ayrıntı: yeni: %s; eski: %s. Tam eğitim (2.400 adım) bu düzenle, aynı ayarlarla kaldığı yerden sürüyor.
""" % (time.strftime("%d Aralık, %H.%M"), y[1], once("yeni")[1], e[1], once("eski")[1], sec, y[0], e[0]))
open(E + "secim.txt", "w").write(sec); print("secilen duzen:", sec, y, e)
PY
D=$(cat $E/secim.txt); [ -n "$D" ] || { log "secim yok, duruyor"; exit 1; }
grep -q "DOGRULAMA 2400:" $E/d2_$D/gunluk.txt || adim "tam egitim ($D)" $P s1_egit.py egit $AYAR --dog-n 60 --out $E/d2_$D --duzen $D --aralik 200 --sakla 50
grep -q "DOGRULAMA 2400:" $E/d2_$D/gunluk.txt || { log "egitim bitmedi, puanlama yapilmiyor"; exit 1; }
EK=$E/d2_$D/ek_en_iyi.safetensors
[ -s $S/shanghaitech_S1.jsonl ] || adim "S1 karar" $P s1_kos.py kos --ek $EK --kol S1 --duzen $D
[ -s $S/shanghaitech_S1T.jsonl ] || adim "S1-T karar" $P s1_kos.py kos --ek $EK --kol S1T --duzen $D --tipik
[ -s $S/shanghaitech_S1h.jsonl ] || adim "S1, 1 s ritim" $P s1_kos.py kos --ek $EK --kol S1h --duzen $D --adim-s 1
KD="$E/karma_shanghaitech.jsonl $E/karma_avenue.jsonl $S/shanghaitech_karma.jsonl $S/shanghaitech_normal_karma.jsonl $S/avenue_karma.jsonl $S/avenue_normal_karma.jsonl"
[ -s $S/shanghaitech_SH.npz ] || { adim "karma: S1 yargilari" $P karma.py model --agirlik $EK --kol S1 --duzen $D --dosya $KD; adim "karma: birlesim" $P karma.py birlestir --kol S1 --ad SH; }
[ -s $S/shanghaitech_SH0.npz ] || { adim "karma: egitilmemis model" $P karma.py model --kol S0y --duzen $D --dosya $KD; adim "karma0: birlesim" $P karma.py birlestir --kol S0y --ad SH0; }
[ -s $S/sozlesme2_S1.json ] || adim "sozlesme testi S1" $P sozlesme_testi2.py --ek $EK --ad S1 --duzen $D
[ -s $S/sozlesme2_S0y.json ] || adim "sozlesme testi, egitilmemis" $P sozlesme_testi2.py --ad S0y --duzen $D
[ -s $S/jevbench_s1.json ] || adim "JevBench" $P pc_kos.py betik --ek $EK jevbench_denetimi.py --model x --cikti $S/jevbench_s1.json
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
KOL="S1=S1 S1T=S1T S1h=S1h@1 SH=SH SH0=SH0 Ms=Ms Msy=Msy Ms2=Ms2 Ms2a=Ms2a"
adim "olaysiz videolar" $P yanlis_uyari.py --kol $KOL --json $S/yanlis_uyari_s1.json
log "ZINCIR BITTI"
