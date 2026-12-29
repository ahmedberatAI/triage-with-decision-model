# -*- coding: utf-8 -*-
"""Rapordaki zaman seridi icin: karttaki canli kosuda (Avenue) iki mimarinin uyarida gectigi araliklar ve gercek olaylar. Video, F1 farki ortanca olandir (secim kurali cizimden once yazildi).
  python devam_24aralik/zaman_seridi.py        -> sonuclar/pc/zaman_seridi.json"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import canli_f1 as CF  # noqa: E402
import common as C  # noqa: E402
import temiz_test as TT  # noqa: E402

ds = "avenue"
fps = C.get_dataset_cfg(ds)["fps"]
S = {"R0": CF.yukle(ds, "kural"), "SC30": CF.yukle(ds, "sc")}
V = sorted(set(S["R0"]) & set(S["SC30"]))
E = TT.etiket(ds, {v: len(S["R0"][v]) for v in V})
F = {v: {k: float(TT.olc(TT.bolum_sayim(E[v]["anom"], E[v]["anom"], S[k][v].max(1) >= 0.5, fps).sum(0))[0]) for k in S} for v in V}
L = sorted(V, key=lambda v: F[v]["SC30"] - F[v]["R0"])
for v in L:
    print(v, "%.1f s" % (len(E[v]["anom"]) / fps), {k: round(x, 3) for k, x in F[v].items()}, "fark %+.3f" % (F[v]["SC30"] - F[v]["R0"]), "olay", len(C.runs(np.asarray(E[v]["anom"]) > 0)))
v = L[len(L) // 2]
ar = lambda m: [[round(b / fps, 2), round((e + 1) / fps, 2)] for b, e in C.runs(m)]  # noqa: E731
out = {"video": v, "sure": len(E[v]["anom"]) / fps, "f1": F[v], "olay": ar(np.asarray(E[v]["anom"]) > 0), "kol": {k: ar(S[k][v].max(1) >= 0.5) for k in S}, "farklar": {x: round(F[x]["SC30"] - F[x]["R0"], 3) for x in L}}
C.save_json(os.path.join(C.SONUC, "pc", "zaman_seridi.json"), out)
print("secilen", v, {k: len(x) for k, x in out["kol"].items()}, "uyarida gecen sure (s)", {k: round(sum(b - a for a, b in x), 1) for k, x in out["kol"].items()})
