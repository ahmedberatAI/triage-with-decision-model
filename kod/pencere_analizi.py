# -*- coding: utf-8 -*-
"""Gelistirme kumelerinde zamanlamadan bagimsiz karar niteligi: her karar aninda (1,5 s) pencerenin dogrusu ile kollarin uyari skoru karsilastirilir.
Pencere olayli: son 1,5 s'nin en az yarisinda olay var; olaysiz: penceredeki ve 1 s cevresindeki karelerde olay yok; digerleri atilir.
  python pencere_analizi.py [--kol S1=S1 ...]"""
import argparse
import json
import os

import numpy as np

import common as C
import labels as LB

PC, ES = os.path.join(C.SONUC, "pc"), os.path.join(C.SONUC, "etiketsiz")


def auc(p, n):
    s = np.concatenate([p, n])
    r = np.empty(len(s))
    o = np.argsort(s, kind="mergesort")
    r[o] = np.arange(1, len(s) + 1)
    _, inv, c = np.unique(s, return_inverse=True, return_counts=True)
    r = (np.bincount(inv, r) / c)[inv]
    return (r[:len(p)].sum() - len(p) * (len(p) + 1) / 2) / (len(p) * len(n))


def jl(y):
    out = {}
    with open(y, encoding="utf-8") as f:
        ad = json.loads(next(f))
        for l in f:
            d = json.loads(l)
            lg = d.get("lg")
            p = np.array(d["p"], float)
            if lg is not None:
                e = np.exp(np.array(lg) - max(lg))
                e /= e.sum()
                p = np.r_[1 - e[0], e[1:]]
            else:
                p = np.r_[p.max() if len(p) else 0, p]
            out[d["vid"], d["f"]] = p
    return ad, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kol", nargs="*", default=["S0=etiketsiz/%s_S0_secim.jsonl", "S1=pc/%s_S1.jsonl", "Ms2=pc/%s_Ms2.jsonl", "Ms2a=pc/%s_Ms2a.jsonl"])
    ap.add_argument("--kare", nargs="*", default=["Ms=pc/%s_Ms.npz", "C=etiketsiz/%s_C.npz", "R0=etiketsiz/%s_R0.npz", "M=etiketsiz/%s_M_capraz.npz"])
    a = ap.parse_args()
    for ds in ("shanghaitech", "avenue"):
        fps, cats = C.get_dataset_cfg(ds)["fps"], C.get_dataset_cfg(ds)["cats"]
        n = int(round(1.5 * fps))
        A = {k.split("=")[0]: (jl(os.path.join(C.SONUC, k.split("=")[1] % ds))[1], jl(os.path.join(C.SONUC, k.split("=")[1] % (ds + "_normal")))[1]) for k in a.kol}
        B = {}
        for k in a.kare:
            ad, y = k.split("=")
            if not os.path.exists(os.path.join(C.SONUC, y % ds)):
                y = y.replace("_capraz", "_aktarim")
            z = dict(np.load(os.path.join(C.SONUC, y % ds)))
            yn = os.path.join(C.SONUC, (y % (ds + "_normal")).replace("_capraz", "").replace("_aktarim", ""))
            B[ad] = (z, dict(np.load(yn)) if os.path.exists(yn) else {})
        ilk = list(A.values())[0]
        P, N, Z, tur = [], [], [], []
        lab = {}
        for (v, f) in sorted(ilk[0]):
            if v not in lab:
                lab[v] = LB.load_labels(ds, v)
            an = np.asarray(lab[v]["anom"]) > 0
            w = an[max(f - n + 1, 0):f + 1]
            if w.mean() >= 0.5:
                P.append((v, f))
                c = np.asarray(lab[v]["cats"])[max(f - n + 1, 0):f + 1].mean(0)
                tur.append(cats[int(c.argmax())] if c.max() >= 0.3 else "?")
            elif not an[max(f - n - int(fps), 0):f + int(fps) + 1].any():
                N.append((v, f))
        Z = sorted(ilk[1])
        print("\n%s: olayli %d, olaysiz (test videosu) %d, olaysiz video %d pencere" % (ds, len(P), len(N), len(Z)))
        tur = np.array(tur)
        U = sorted(set(tur), key=lambda t: -(tur == t).sum())
        print("%-10s AUC(test) AUC(+olaysiz video) yakalama@%%2 @%%5 | esik 0,5: yakalama yanlis(test) yanlis(olaysiz) | tur basina yakalama@%%5: " % "kol" + ", ".join("%s %d" % (t, (tur == t).sum()) for t in U))
        al = {}
        for ad, (x, y) in A.items():
            al[ad] = tuple(np.array([q.get(k, np.zeros(1))[0] for k in K]) for q, K in ((x, P), (x, N), (y, Z)))
        for ad, (x, y) in B.items():
            mx = lambda q, k: q[k[0]][max(k[1] - n + 1, 0):k[1] + 1].max(1)  # noqa: E731
            al[ad + " son"] = tuple(np.array([q[k[0]][k[1]].max() if k[0] in q else 0 for k in K]) for q, K in ((x, P), (x, N), (y, Z)))
            al[ad + " ort"] = tuple(np.array([mx(q, k).mean() if k[0] in q else 0 for k in K]) for q, K in ((x, P), (x, N), (y, Z)))
        for ad, (p, q, z) in al.items():
            tn = np.concatenate([q, z])
            e2, e5 = np.quantile(tn, 0.98), np.quantile(tn, 0.95)
            print("%-10s %.3f %.3f  %.2f %.2f | %.2f %.3f %.3f | " % (ad, auc(p, q), auc(p, tn), (p > e2).mean(), (p > e5).mean(), (p >= 0.5).mean(), (q >= 0.5).mean(), (z >= 0.5).mean()) + " ".join("%.2f" % (p[tur == t] > e5).mean() for t in U))


if __name__ == "__main__":
    main()
