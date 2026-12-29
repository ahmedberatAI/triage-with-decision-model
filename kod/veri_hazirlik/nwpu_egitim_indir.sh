#!/bin/bash
# Test videolari bitince her kameradan toplam en az 200 MB (kabaca 2-3 dakika) olaysiz egitim videosu iner, kucukten buyuge. Yalnizca kameranin sozlesmesi icin: orada hangi araclar olagan?
# Ayrica arsivin benioku dosyasi ve etiket okuma betigi (bicim icin). Etiketlerin kendisi (NWPU_Campus_gt.npz) INDIRILMEZ.
exec >> ~/proje/veri/nwpu/nwpu_egitim_indir.log 2>&1
D=~/proje/veri/nwpu; cd $D; P=~/proje/ortam/venv/bin/python
[ -s belge/readme.txt ] || $P betik/indir.py betik/harita.json $D/belge "readme.txt,read_gt_file.py" 1
while [ $(ls test/*.avi 2>/dev/null | wc -l) -lt 242 ]; do sleep 15; done
$P - > egitim_secilen.txt <<'PY'
import collections, json, os
F = json.load(open("betik/harita.json"))["dosya"]; s = lambda d: os.path.basename(d["ad"]).split("_")[0]
A = {s(d) for d in F if "videos/Test/" in d["ad"]}; g = collections.defaultdict(list)
for d in F:
    if "videos/Train/" in d["ad"] and s(d) in A: g[s(d)].append(d)
for k in sorted(g):
    t = 0
    for d in sorted(g[k], key=lambda d: d["acik"]):
        if t >= 200e6: break
        t += d["acik"]; print("/".join(d["ad"].split("/")[-2:]))
PY
$P betik/indir.py betik/harita.json $D/train "$(paste -sd, egitim_secilen.txt)" 3 >> indir_egitim.log 2>&1
[ $(ls train/*.avi | wc -l) -ge $(wc -l < egitim_secilen.txt) ] && touch egitim_tamam; echo "egitim videolari $(ls train/*.avi | wc -l) / $(wc -l < egitim_secilen.txt) $(date +%T)"
