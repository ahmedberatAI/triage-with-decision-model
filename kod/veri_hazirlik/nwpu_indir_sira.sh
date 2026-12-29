#!/bin/bash
# Kota dolu: indirme sirasi. 1) test videosu inmis kameralarin olaysiz egitim videolari (kamera basina en az 100 MB), 2) kalan test videolari, 3) kalan kameralarin egitim videolari.
# Kota dolunca 20 dakika beklenir ve yeniden denenir. Etiket dosyasi indirilmez.
exec >> ~/proje/veri/nwpu/nwpu_indir_sira.log 2>&1
D=~/proje/veri/nwpu; cd $D; P=~/proje/ortam/venv/bin/python; exec 9> indir_sira.kilit; flock -n 9 || exit 1
sec() { $P - "$1" <<'PY'
import collections, json, os, sys
F = json.load(open("betik/harita.json"))["dosya"]; b = lambda d: os.path.basename(d["ad"]); s = lambda d: b(d).split("_")[0]
var = lambda d, k: os.path.exists(k + "/" + b(d)) and os.path.getsize(k + "/" + b(d)) == d["acik"]
te = [d for d in F if "videos/Test/" in d["ad"]]; g = collections.defaultdict(list)
for d in F:
    if "videos/Train/" in d["ad"]: g[s(d)].append(d)
K = {s(d) for d in te if sys.argv[1] == "hepsi" or var(d, "test")}; L = []
for k in sorted(K):
    t = 0
    for d in sorted(g.get(k, []), key=lambda d: d["acik"]):
        if t >= 100e6: break
        t += d["acik"]; L.append(d)
print(",".join("/".join(d["ad"].split("/")[-2:]) for d in L))
PY
}
E=$(sec inen); echo "$(date +%T) 1. adim: $(echo $E | tr ',' '\n' | wc -l) egitim videosu"; $P betik/indir.py betik/harita.json $D/train "$E" 3 >> indir_egitim.log 2>&1
echo "$(date +%T) 2. adim: test"; $P betik/indir.py betik/harita.json $D/test videos/Test/ 3 >> indir.log 2>&1
E=$(sec hepsi); echo "$(date +%T) 3. adim: egitim, butun kameralar"; $P betik/indir.py betik/harita.json $D/train "$E" 3 >> indir_egitim.log 2>&1
touch egitim_tamam; echo "$(date +%T) INDIRME BITTI test $(ls test/*.avi | wc -l) egitim $(ls train/*.avi | wc -l)"
