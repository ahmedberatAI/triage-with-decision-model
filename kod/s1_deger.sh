#!/bin/bash
# S1 kollarinin gelistirme kumelerindeki karsilastirmasi (etiketler burada okunur). Kullanim: bash s1_deger.sh [bootstrap] [dosya eki]
cd ~/proje/kod; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONWARNINGS=ignore
P=~/proje/ortam/venv/bin/python; E=~/proje/sonuclar/etiketsiz; S=~/proje/sonuclar/pc; B=${1:-1000}; X=${2:-_s1}
$P - <<PY
import json, numpy as np
V = sorted(np.load("$E/shanghaitech_R0.npz").files)
json.dump({"tek": [v for v in V if int(v[:2]) % 2], "cift": [v for v in V if int(v[:2]) % 2 == 0]}, open("$E/shanghaitech_kamera.json", "w"))
PY
d() { # kume, etiketli dosya eki, etiketli kollar, cikti eki, diger secenekler
  local ds=$1 t=$2 k=$3 e=$4 K="" A="" N=""; shift 4
  for q in $k; do K="$K $q=$E/${ds}_${q}_$t.npz"; done
  for q in S0:S0_secim S1:S1 S1-T:S1T S1-1s:S1h@1 Ms2:Ms2 Ms2a:Ms2a; do f=${q#*:}; [ -s $S/${ds}_${f%@*}.jsonl ] && A="$A ${q%%:*}=$S/${ds}_${f%@*}.jsonl$([[ $f == *@* ]] && echo @${f#*@})"; done
  for q in Ms Msy SH SH0; do [ -s $S/${ds}_$q.npz ] && N="$N $q=$S/${ds}_$q.npz"; done
  $P etiketsiz_kos.py deger --dataset $ds --s0 $A --kd S0 S1 --ek-kol $N --kol $K --gecikme-ms 1098 --boot $B --ek $e "$@" \
    --cift S1:S0 S1:KD KD1:KD KD1:S1 S1-T:S1 S1-1s:S1 Ms:S1 SH:S1 SH:Ms SH:Msy SH:SH0 SH:KD1 Msy:Ms S1:Ms2 S1:Ms2a SH0:Msy > $S/deger_${ds}$e.txt 2>&1; }
d shanghaitech capraz "D R M M10" $X &
d shanghaitech capraz "D R M M10" ${X}_tek --videolar $E/shanghaitech_kamera.json --bolme tek &
d shanghaitech capraz "D R M M10" ${X}_cift --videolar $E/shanghaitech_kamera.json --bolme cift &
d shanghaitech bolme "D R M M10" ${X}_test --videolar $E/shanghaitech_bolme.json --bolme test &
d avenue aktarim "D R Rortak M" $X &
wait
for f in shanghaitech$X shanghaitech${X}_tek shanghaitech${X}_cift shanghaitech${X}_test avenue$X; do echo "=== $f"; grep -E "^Veri|^\| (Kol|R0|C|C-T|S0|S1|S1-T|S1-1s|KD|KD1|Ms|Msy|Ms2|Ms2a|SH|SH0|D|R|Rortak|M|M10) \|" $S/deger_$f.txt | awk -F'|' '/F1 \(hepsi\)/{n++} n<=1' | cut -c1-250; done
