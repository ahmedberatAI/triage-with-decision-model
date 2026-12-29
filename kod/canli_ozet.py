# -*- coding: utf-8 -*-
"""Canli denemenin ozeti: kareden karara sure (H4), karar araligi, hattin kameraya gore gecikmesi, GPU yuku. Etiket okunmaz.
Sureler karenin kamerada olustugu andan baslar; hat geride kalirsa bu surelere yansir."""
import glob
import json
import os
import sys

import numpy as np


def o(v, ad, birim="ms"):
    v = np.asarray(v, float)
    if not v.size:
        return "%s: yok" % ad
    return "%s: ortanca %.0f, p95 %.0f, en cok %.0f %s (n=%d)" % (ad, np.median(v), np.percentile(v, 95), v.max(), birim, v.size)


d, FPS = os.path.expanduser(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 24.0
K, bos, pl, kare, ara, son, hata = [], 0, [], 0, [], [], []
bozuk = []
for p in sorted(glob.glob(d + "/*.karar.json")):
    try:  # kart kapandiginda diske yazilamamis kayitlar bos kalir: atlanir ve sayisi yazilir
        r = json.load(open(p))
    except ValueError:
        bozuk.append(os.path.basename(p))
        continue
    K += r["karar"]
    ara += (np.diff([k["f"] for k in r["karar"]]) / FPS).tolist()
    hata += [r["hata"]] if r.get("hata") else []
    bos += r["bos_pencere"]
    L = [json.loads(l) for l in open(p.replace(".karar.json", ".jsonl"))]
    kare += len(L)
    pl += [x["pl_ms"] for x in L[24:]]
    son.append((float(np.median([x["pl_ms"] for x in L[24:72]])), float(np.median([x["pl_ms"] for x in L[-48:]]))))
R = {"video": len(son), "bozuk_kayit": bozuk, "kare": kare, "karar": len(K), "bos": bos, "hata": hata,
     "karar_araligi_s": [round(float(np.percentile(ara, q)), 2) for q in (50, 95, 100)],
     "hat_ms": [round(float(np.percentile(pl, q)), 1) for q in (50, 95, 100)],
     "hat_bas_son_ms": [round(float(np.median([a for a, _ in son])), 1), round(float(np.median([b for _, b in son])), 1)],
     "kareden_karara_ms": [round(float(np.percentile([k["kareden_karara_ms"] for k in K], q)), 1) for q in (50, 95, 100)],
     "model_ms": [round(float(np.percentile([k["model_ms"] for k in K], q)), 1) for q in (50, 95, 100)]}
print("video %d, kare %d, karar %d, bos pencere %d, hata %s, okunamayan kayit %s" % (R["video"], kare, len(K), bos, hata or "yok", bozuk or "yok"))
print(o([k["kareden_karara_ms"] for k in K], "kareden karara"))
print(o([k["model_ms"] for k in K], "yalniz model"))
print(o(np.array(ara) * 1000, "iki karar arasi"))
print(o(pl, "goruntu hatti (kameradan iz cikisina)"))
print("hattin gecikmesi videonun basinda %.0f ms, sonunda %.0f ms (buyuyorsa hat kameraya yetisemiyor)" % tuple(R["hat_bas_son_ms"]))
y = [q for q in (os.path.join(d, "izleme2.txt"), os.path.join(d, "izleme.txt")) if os.path.exists(q)]
if y:  # zaman, GPU yuku (binde), bos bellek (kB) ve izleme2'de en yuksek sicaklik (binde bir derece)
    I = [[float(v) for v in l.split()] for l in open(y[0]) if len(l.split()) in (3, 4)]
    I = np.array([r for r in I if len(r) == len(I[0])])
    R["gpu_yuk"], R["bellek_en_cok_mb"] = round(float(np.median(I[:, 1])) / 10, 1), round((I[0, 2] - I[:, 2].min()) / 1024)
    if I.shape[1] == 4:
        R["en_yuksek_sicaklik"] = round(float(I[:, 3].max()) / 1000, 1)
    print("GPU yuku ortanca %%%.0f; bellek artisi en cok %d MB%s" % (R["gpu_yuk"], R["bellek_en_cok_mb"], "; en yuksek sicaklik %.1f C" % R["en_yuksek_sicaklik"] if "en_yuksek_sicaklik" in R else ""))
R["s2_asan"] = int(sum(k["kareden_karara_ms"] > 2000 for k in K))
print("2 s'yi asan karar: %d / %d" % (R["s2_asan"], len(K)))
json.dump(R, open(os.path.join(d, "ozet.json"), "w"), indent=1)
