# -*- coding: utf-8 -*-
"""S4 durak secimi (ON_KAYIT.md, 24 Aralik 14.2x kurali). python s4_sec.py KOL...  -> her kol icin etiketsiz esik, F1 (0,5 ve kendi esigi), sozlesme oranlari; secilen durak ~/proje/egitim/s4_secim.txt"""
import json
import os
import sys

import numpy as np

import common as C
import esik_etiketsiz as EE
import esit_butce as EB
import temiz_test as TT


def f1(kol, ds, e):
    fps = C.get_dataset_cfg(ds)["fps"]
    S = EB.yukle(ds, ds, [], ek_kol=["%s=%s" % (kol, kol)])
    E = TT.etiket(ds, {v: len(s) for v, s in S["R0"].items()})
    return TT.olc(np.concatenate([TT.bolum_sayim(E[v]["anom"], E[v]["anom"], S[kol][v].max(1) >= e, fps, E[v].get("belirsiz")) for v in sorted(E)]).sum(0))


def sozlesme(kol, e):
    y = os.path.join(C.SONUC, "pc", "sozlesme2_%s.json" % kol)
    if not os.path.exists(y):
        return None
    R = json.load(open(y, encoding="utf-8"))
    d = lambda k, uyari: (np.array(R[k]["p_uyari"]) >= e) == uyari  # noqa: E731
    o = lambda L: float(np.concatenate(L).mean())  # noqa: E731
    izin = [d("serbest/%s/once" % t, True) & d("serbest/%s/sonra" % t, False) for t in ("bicycle", "car", "motorcycle", "running", "loitering") if "serbest/%s/once" % t in R]
    N = sorted({k.split("/")[1] for k in R if k.startswith("yeni/")})
    return {"sayi": o([d("%s/tek/%s" % (s, u), u == "asan") for s in ("hiz", "bekleme", "kisi") for u in ("asan", "asmayan")]), "sayi (program)": o([d("%s/olgu/%s" % (s, u), u == "asan") for s in ("hiz", "bekleme", "kisi") for u in ("asan", "asmayan")]),
            "izin": o(izin), "canta": o([d("yasak/once", False) & d("yasak/cantali", True), d("yasak/cantasiz", False)]), "yeni tur": o([d("yeni/%s/nesne+uyari" % t, True) for t in N]), "yeni yokken": o([d("yeni/%s/nesne yok" % t, False) for t in N] + [d("yeni/%s/uyari yok" % t, False) for t in N])}


if __name__ == "__main__":
    T = []
    for kol in sys.argv[1:]:
        e = EE.bul(kol)
        a, b = f1(kol, "shanghaitech", e), f1(kol, "avenue", e)
        a5, b5 = f1(kol, "shanghaitech", 0.5), f1(kol, "avenue", 0.5)
        s = sozlesme(kol, e)
        T.append((kol, e, (a[0] + b[0]) / 2, s))
        print("%-8s F1 (kendi esigi) %.3f / %.3f ort %.3f | 0,5'te %.3f / %.3f ort %.3f | sozlesme: %s" % (kol, a[0], b[0], (a[0] + b[0]) / 2, a5[0], b5[0], (a5[0] + b5[0]) / 2, " ".join("%s %%%.0f," % (k, 100 * v) for k, v in s.items()) if s else "yok"), flush=True)
    A = [t for t in T if t[0][2:3] == "k" and t[3]]
    G = [t for t in A if min(t[3][k] for k in ("sayi", "izin", "canta")) >= 0.80]
    if G:
        en = max(t[2] for t in G)
        sec = [t for t in G if t[2] > en - 0.01][0]
    elif A:
        sec = max(A, key=lambda t: np.mean([t[3][k] for k in ("sayi", "izin", "canta")]))
    if A:
        print("secilen: %s (sozlesmeyi gecen: %s)" % (sec[0], [t[0] for t in G]))
        open(os.path.expanduser("~/proje/egitim/s%s_secim.txt" % sec[0][1]), "w").write(sec[0][3:] + "\n")
