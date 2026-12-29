# -*- coding: utf-8 -*-
"""Temiz testten SONRA, kesif amacli: yazilan kurallar (C) ile hazir kurallarin (R0) farki calisma noktasindan mi geliyor?
R0A yalniz sikilir, gevsetilmez; yeni bir sahada hazir kurallar cok sessiz kalabilir. Burada iki yontemin esigi de hedef sahanin kendi olaysiz kaydinda ayni sinira (B dk/saat) getirilir ("saha")
ve bir de rapordaki tasinan esikle karsilastirilir. BEHAVE'in olaysiz kaydi yok; "tasinan"da o da verilir.
  python butce_ek.py     -> sonuclar/pc/butce_ek.json"""
import os
import sys

import numpy as np

B_ = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(B_), B_]
import common as C  # noqa: E402
import esit_butce as EB  # noqa: E402
import sc_kol as SC  # noqa: E402
import temiz_test as TT  # noqa: E402

GEL = ("shanghaitech", "avenue")


def oku(ds, onek):
    X = EB.yukle(ds, onek, [], ek_kol=["S30=S30"])
    X["SC30"] = {v: SC.birlestir(X["C"][v], X["S30"][v]) for v in X["C"]}
    return X


def esik(p, B):
    for i in range(10, 1000):
        if 60 * (p >= i / 1000.0).mean() <= B:
            return i / 1000.0


duz = lambda X, k: np.concatenate([s.max(1) for s in X[k].values()])  # noqa: E731
rng, cikti = np.random.RandomState(0), {}
for ad, K in (("gelistirme", GEL), ("yeni", ("ucsd", "caviar"))):
    fps = {d: C.get_dataset_cfg(d)["fps"] for d in K}
    S, N = {d: oku(d, d) for d in K}, {d: oku(d, d + "_normal") for d in K}
    E = {d: TT.etiket(d, {v: len(s) for v, s in S[d]["R0"].items()}) for d in K}
    seg = lambda d, P, t: np.concatenate([TT.bolum_sayim(E[d][v]["anom"], E[d][v]["anom"], P[v].max(1) >= t, fps[d], E[d][v].get("belirsiz")) for v in sorted(E[d])])  # noqa: E731
    pk = {}
    for B in (10.0, 5.0, 2.0):
        T = {k: {d: esik(duz(N[d], k), B) for d in K} for k in ("R0", "C", "S30", "SC30")}
        for k in list(T):
            if None in T[k].values():
                print("    %s: %s %g dk/saate esikle inilemiyor %s" % (ad, k, B, T[k]))
                del T[k]
        G = {k: {d: seg(d, S[d][k], T[k][d]) for d in K} for k in T}
        for d in K:
            if d not in pk:
                pk[d] = rng.randint(0, len(G["C"][d]), (2000, len(G["C"][d])))
        m = {k: {d: float(TT.olc(G[k][d].sum(0))[0]) for d in K} for k in G}
        b = {k: {d: np.array([TT.olc(x)[0] for x in G[k][d][pk[d]].sum(1)]) for d in K} for k in G}
        for x, y in (("C", "R0"), ("SC30", "R0"), ("S30", "R0"), ("SC30", "C")):
            if x not in m or y not in m:
                continue
            f = np.mean([b[x][d] - b[y][d] for d in K], 0)
            r = [np.mean([m[x][d] - m[y][d] for d in K])] + list(np.nanpercentile(f, [2.5, 97.5]))
            t = {d: [m[x][d] - m[y][d]] + [float(q) for q in np.nanpercentile(b[x][d] - b[y][d], [2.5, 97.5])] for d in K}
            cikti.setdefault(ad, {}).setdefault("%g" % B, {})["%s-%s" % (x, y)] = {"ortalama": [float(q) for q in r], "kume": t}
            print("%s %g dk/saat, sahanin kendi kaydiyla: %s - %s %+.3f [%+.3f, %+.3f] | %s" % (ad, B, x, y, r[0], r[1], r[2], "; ".join("%s %+.3f [%+.3f, %+.3f]" % ((d,) + tuple(t[d])) for d in K)), flush=True)
        cikti[ad]["%g" % B]["f1"] = m
        print("    F1:", {k: {d: round(z, 3) for d, z in q.items()} for k, q in m.items()})
C.save_json(os.path.join(C.SONUC, "pc", "butce_ek.json"), cikti)
