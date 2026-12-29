# -*- coding: utf-8 -*-
"""Canli kosularda olayin baslangicindan ilk uyariya gecen sure (12 ShanghaiTech videosu; yakalanan olaylar; uyari olay baslarken zaten varsa 0).  -> sonuclar/pc/c29_gecikme.json"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import common as C  # noqa: E402
import temiz_test as TT  # noqa: E402
from devam_29aralik import c29_f1 as F1  # noqa: E402

ds, fps, out = "shanghaitech", 24.0, {}
S = {k: F1.yukle(ds, F1.KOL[ds][k]) for k in ("hazir", "yazilan", "is_bolumu")}
V = sorted(S["hazir"])
E = TT.etiket(ds, {v: len(S["hazir"][v][0]) for v in V})
ct = list(C.get_dataset_cfg(ds)["cats"])
ix = [ct.index(x) for x in ("bicycle", "car", "motorcycle", "skateboarding", "hand_truck")]


def gec(u, m):
    L = []
    for b, e in C.runs(m):
        w = np.nonzero(u[b:e + 1 + 48])[0]
        if u[max(b - 12, 0):e + 1 + 48].any():
            L.append((w[0] if len(w) else 0) / fps)
    return L


for k in S:
    L = [x for v in V for x in gec(S[k][v][0].max(1) >= 0.5, E[v]["anom"] > 0)]
    out[k] = {"n": len(L), "ortanca_s": round(float(np.median(L)), 2), "p95_s": round(float(np.percentile(L, 95)), 2)}
L = []
for v in V:
    s, t = S["is_bolumu"][v]
    if "wheels" in t and s.shape[1] > t.index("wheels"):
        L += gec(s[:, t.index("wheels")] >= 0.5, E[v]["cats"][:, ix].max(1) > 0)
out["tek_cumle"] = {"n": len(L), "ortanca_s": round(float(np.median(L)), 2), "en_uzun_s": round(max(L), 2), "hepsi": [round(x, 2) for x in sorted(L)]}
print(json.dumps(out, ensure_ascii=False))
C.save_json(os.path.join(C.SONUC, "pc", "c29_gecikme.json"), out)
