# -*- coding: utf-8 -*-
"""kavram_metin.json -> dil ve kosul basina sayimlar (esik 0,60 ve 0,50)"""
import json, os, sys
import numpy as np
R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "sonuclar", "pc", "kavram_metin.json"), encoding="utf-8"))
out = {}
for e in (0.60, 0.50):
    for dil in ("en", "tr"):
        t = {}
        for k, d in R["kosul"].items():
            ad, l, kos = k.split("/")
            if l != dil: continue
            p = np.array(d["p"]); u = 1 - p[:, 0] >= e; y = u & (p[:, 1:].argmax(1) == d["sira"])
            t.setdefault(kos, {})[ad] = [int(y.sum()) if kos == "uye" else int((~y).sum()), int((~u).sum()), len(p)]
        print("esik %.2f %s" % (e, dil), {k: "%d/%d" % (sum(x[0] for x in v.values()), sum(x[2] for x in v.values())) for k, v in t.items()}, "| tam susma: ilgisiz %d, yok %d" % (sum(x[1] for x in t["ilgisiz"].values()), sum(x[1] for x in t["yok"].values())))
        if e == 0.60:
            print("     ", {ad: (t["uye"][ad][0], t["ilgisiz"][ad][0], t["yok"][ad][0]) for ad in t["uye"]})
        out["%s/%.2f" % (dil, e)] = t
print("\nuye kosulunda sinif basina dogru (esik 0,60):")
for dil in ("en", "tr"):
    S = {}
    for k, d in R["kosul"].items():
        ad, l, kos = k.split("/")
        if l == dil and kos == "uye":
            p = np.array(d["p"]); y = (1 - p[:, 0] >= .6) & (p[:, 1:].argmax(1) == d["sira"])
            for c, v in zip(d["sinif"], y): S.setdefault(ad + ":" + c, []).append(int(v))
    print(dil, {c: "%d/%d" % (sum(v), len(v)) for c, v in S.items() if sum(v) < len(v)})
