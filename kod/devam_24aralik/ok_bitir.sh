# Kare tahmini kolu egitildikten sonra: etiketsiz esik -> son_esikler.json -> kaydirilmis kollar -> gelistirme tablosu. Yeni kumelerin etiketi okunmaz.
cd ~/proje/kod; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2; P=~/proje/ortam/venv/bin/python
for d in shanghaitech avenue ucsd; do for n in "" _normal; do [ -s ~/proje/sonuclar/pc/${d}${n}_OK.npz ] || { echo "eksik ${d}${n}_OK"; exit 1; }; done; done
$P esik_etiketsiz.py bul OK || exit 1
$P - "$(cat ~/proje/egitim/esik_OK.txt)" <<'E'
import json, sys
y = "kurallar/son_esikler.json"; d = json.load(open(y, encoding="utf-8")); d["OK"] = float(sys.argv[1])
open(y, "w", encoding="utf-8", newline="\n").write(json.dumps(d)); print(d)
E
bash devam_24aralik/kollar.sh shanghaitech avenue ucsd 2>&1 | grep -v "^$\|user\|sys"
bash devam_24aralik/gelistirme.sh; echo OK BITTI
