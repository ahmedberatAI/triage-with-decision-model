# -*- coding: utf-8 -*-
"""S0'in pencere duzeyinde hata dokumu. Yalnizca gelistirme bolmesinde (egitim+dogrulama) calisir; test videosu okunmaz.

python3 hata_dokumu.py --kosu shanghaitech_S0_secim.jsonl [--ornek 6]
"""
import argparse
import json
import os

import numpy as np

import common as C

KOK = os.path.join(C.SONUC, "etiketsiz")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kosu", required=True)
    ap.add_argument("--ornek", type=int, default=0, help="yanlis uyari basina gosterilecek ozet sayisi")
    a = ap.parse_args()
    import labels as LB
    b = C.load_json(os.path.join(KOK, "shanghaitech_bolme.json"))
    gel = set(b["train"] + b["val"])
    assert not gel & set(b["test"])
    oz = {}
    for s in open(os.path.join(KOK, "shanghaitech_ozet.jsonl"), encoding="utf-8"):
        d = json.loads(s)
        if d.get("vid") in gel:
            oz[(d["vid"], d["f"])] = d
    L, satir = {}, []
    with open(os.path.expanduser(a.kosu), encoding="utf-8") as f:
        T = json.loads(f.readline())["turler"]
        for s in f:
            d = json.loads(s)
            if d["vid"] not in gel:
                continue
            if d["vid"] not in L:
                L[d["vid"]] = LB.load_labels("shanghaitech", d["vid"])
            y, i, w = L[d["vid"]], d["f"], 24
            ad = y["cat_names"]
            c = y["cats"][max(i - w + 1, 0):i + 1].max(0)
            an = int(y["anom"][max(i - w + 1, 0):i + 1].max() > 0)
            tur = [ad[k] for k in range(len(ad)) if c[k] > 0]
            satir.append((d, tur, an))
    D = [t for t in T]
    print("gelistirme penceresi:", len(satir), "normal:", sum(not an for _, _, an in satir))
    print("\ngercek tur      pencere | S0'in P>=0.5 dedigi turler")
    for g in D + ["(turu bilinmeyen olay)", "(normal)"]:
        r = [d for d, t, an in satir if (g in t) or (g == "(normal)" and not an) or (g == "(turu bilinmeyen olay)" and an and not t)]
        if not r:
            continue
        P = np.array([d["p"] for d in r])
        n = {T[k]: int((P[:, k] >= 0.5).sum()) for k in range(len(T))}
        yok = int((P.max(1) < 0.5).sum())
        print("%-22s %4d | uyari yok %d%% | %s | ort. P(dogru) %s" % (g, len(r), round(100.0 * yok / len(r)), ", ".join("%s %d" % (k, v) for k, v in sorted(n.items(), key=lambda x: -x[1]) if v),
              "%.2f" % P[:, T.index(g)].mean() if g in T else "-"))
    if a.ornek:
        rng = np.random.RandomState(0)
        for g in D:
            r = [d for d, t, an in satir if not an and d["p"][T.index(g)] >= 0.5]
            if not r:
                continue
            print("\nYANLIS UYARI %s (%d pencere)" % (g, len(r)))
            for k in rng.permutation(len(r))[:a.ornek]:
                print("  P=%.2f %s" % (r[k]["p"][T.index(g)], oz[(r[k]["vid"], r[k]["f"])].get("ozet", "")))


if __name__ == "__main__":
    main()
