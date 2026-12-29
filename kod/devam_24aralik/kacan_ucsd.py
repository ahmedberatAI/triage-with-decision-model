# -*- coding: utf-8 -*-
"""Temiz testten sonra, aciklayici: UCSD ve CAVIAR'da yazilan kurallarin yakalayip karar modelinin kacirdigi olaylar. Hangi kural tetiklendi, model hangi metni okudu, uyari olasiligi neydi?"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common as C  # noqa: E402
import esit_butce as EB  # noqa: E402
import etiketsiz_deger as D  # noqa: E402
import temiz_test as TT  # noqa: E402

for ds in sys.argv[1:] or ("ucsd", "caviar"):
    fps, tur = C.get_dataset_cfg(ds)["fps"], C.get_dataset_cfg(ds)["cats"]
    S = EB.yukle(ds, ds, [], ek_kol=["Ce=Ce", "S30e=S30e", "SC30e=SC30e", "S30=S30"])
    E = TT.etiket(ds, {v: len(s) for v, s in S["R0"].items()})
    o, q = D.pay(fps)
    say = {}
    H = {}
    for l in open(os.path.join(C.SONUC, "pc", ds + "_S30.jsonl"), encoding="utf-8"):
        d = json.loads(l)
        if "vid" in d:
            H.setdefault(d["vid"], []).append(d)
    for v in sorted(E):
        for b, e in C.runs(np.asarray(E[v]["anom"]) > 0):
            w = slice(max(b - o, 0), e + 1 + q)
            c, m = S["Ce"][v][w], S["S30e"][v][w]
            if c.max() >= 0.5 and m.max(1).max() < 0.5:
                t = tur[int(c.max(0).argmax())]
                say[t] = say.get(t, 0) + 1
                tr = [tur[j] for j in np.flatnonzero(np.asarray(E[v]["cats"][b:e + 1]).max(0))] if ds != "ucsd" else ""
                p = max(float(s) for s in S["S30"][v][w].max(1))
                k = [d for d in H.get(v, []) if b - o <= d["f"] <= e + q]
                k = max(k, key=lambda d: -d["lg"][0] + max(d["lg"]) if d.get("lg") else -99) if k else None
                print("%-22s %4d-%4d (%.1f s) %s | kural: %s | modelin en yuksek uyari olasiligi %.2f | alanlar %s" % (v, b, e, (e - b + 1) / fps, tr, t, p, sorted(k)[:12] if k else None))
                if k and "o" in k:
                    print("      ", str(k["o"])[:420])
    print(ds, "kuralin yakalayip modelin kacirdigi:", say)
