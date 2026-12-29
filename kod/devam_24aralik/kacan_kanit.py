# -*- coding: utf-8 -*-
"""UCSD'de modelin kacirip kurallarin yakaladigi olaylar: algilayici bisiklet / kaykay kutusu vermis mi, hangi kural maddesi tetiklenmis? (temiz testten sonra, aciklayici)"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common as C  # noqa: E402
import esit_butce as EB  # noqa: E402
import etiketsiz_deger as D  # noqa: E402
import features as F  # noqa: E402
import kurallar_c as KC  # noqa: E402
import temiz_test as TT  # noqa: E402

ds = "ucsd"
fps, tur = C.get_dataset_cfg(ds)["fps"], list(C.get_dataset_cfg(ds)["cats"])
kur = json.load(open(os.path.join(C.SONUC, "..", "kod", "kurallar", "c_ucsd.json"), encoding="utf-8"))
S = EB.yukle(ds, ds, [], ek_kol=["Ce=Ce", "S30e=S30e"])
E = TT.etiket(ds, {v: len(s) for v, s in S["R0"].items()})
o, q = D.pay(fps)
A = {"bisiklet": 1, "motosiklet": 3, "kaykay": 36}
n = {"hiz": 0, "nesne": 0}
hepsi = [0, 0]
for v in sorted(E):
    fr = F.frames_dense(F.load_jsonl(os.path.join(C.SONUC, "dumps", ds, v + ".jsonl")), len(S["R0"][v]), fps)
    X, P = F.compute_features(fr, fps=fps), KC.sinif_guvenleri(fr)
    for b, e in C.runs(np.asarray(E[v]["anom"]) > 0):
        w = slice(max(b - o, 0), e + 1 + q)
        g = {k: float(P[w, c].max()) for k, c in A.items()}
        hepsi[0] += 1
        hepsi[1] += max(g.values()) >= 0.40
        if S["Ce"][v][w].max() >= 0.5 and S["S30e"][v][w].max(1).max() < 0.5:
            M = []
            for t in tur:
                for i, m in enumerate(kur["alerts"][t]["any"]):
                    s = KC.skorla({"alerts": {t: {"any": [m]}}}, [t], X, P, np.array(["v"] * len(X)), fps)[:, 0]
                    if s[w].max() >= 0.39:  # Ce: etiketsiz esik
                        M.append("%s/%d%s" % (t, i, " (nesne)" if any(k[0].startswith("conf") or (k[0] in ("n_bicycle", "n_skateboard", "n_car") and k[1] == ">=") for k in m["all"]) else " (hiz)"))
            tip = "nesne" if any("nesne" in x for x in M) else "hiz"
            n[tip] += 1
            print("%s %3d-%3d guven %s | tetiklenen %s" % (v, b, e, {k: round(x, 2) for k, x in g.items()}, M))
print("modelin kacirdigi, kuralin yakaladigi:", n, "| butun olaylarda bisiklet/motosiklet/kaykay kutusu (guven >= 0,40) olan:", hepsi[1], "/", hepsi[0])
