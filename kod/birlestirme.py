# -*- coding: utf-8 -*-
"""S0 kararlarindan turetilen, ek model cagrisi istemeyen kollar (1. asamadan sonra, gelistirme verisinde tasarlandi).

  S0-ard : P(tur) >= 0.5 ya da art arda iki pencerede 1 - P(hicbiri) >= 0.5 (tur: iki pencerenin ortalamasinda en olasi tur)
  S0uC   : S0 ya da C uyari veriyorsa uyari (tur basina en yuksek skor)
python3 birlestirme.py yaz KOSU.jsonl CIKTI.jsonl     -> S0-ard kosusu (etiketsiz_kos.py --s0 ile okunur)
python3 birlestirme.py dene                           -> yalnizca gelistirme bolmesinde karsilastirma
"""
import contextlib
import io
import json
import os
import sys

import numpy as np

import common as C
import etiketsiz_deger as D
import s0_kos as S0

K = os.path.join(C.SONUC, "etiketsiz")


def ardisik(satirlar, adim, esik=0.5, n=2):
    """satirlar: bir videonun ayni ritimdeki kararlari (f sirali). Uyari kosulu saglanan turun skoru en az esik olur."""
    P = [np.array(d["p"], float) for d in satirlar]
    out = []
    for i, d in enumerate(satirlar):
        p = P[i].copy()
        if p.max() < 0.5 and i >= n - 1 and d["f"] - satirlar[i - n + 1]["f"] == (n - 1) * adim:
            son = P[i - n + 1:i + 1]
            if min(q.sum() for q in son) >= esik:
                k = int(np.argmax(np.mean(son, 0)))
                p[k] = max(p[k], min(float(np.mean([q.sum() for q in son])), 0.999))
        out.append(p)
    return out


def yaz(kos, cikti, adim, esik=0.5, n=2):
    L = open(os.path.expanduser(kos), encoding="utf-8").read().splitlines()
    b, V = json.loads(L[0]), {}
    for l in L[1:]:
        d = json.loads(l)
        if d["f"] % adim == adim - 1:
            V.setdefault(d["vid"], []).append(d)
    with open(os.path.expanduser(cikti), "w", encoding="utf-8") as f:
        f.write(json.dumps(dict(b, duzen="turetilmis", kaynak=os.path.basename(kos), esik=esik, ardisik=n)) + "\n")
        for v, S in V.items():
            S.sort(key=lambda d: d["f"])
            for d, p in zip(S, ardisik(S, adim, esik, n)):
                f.write(json.dumps({"vid": v, "f": d["f"], "T": d["T"], "p": np.round(p, 5).tolist(), "ms": d.get("ms")}) + "\n")


def dene():
    import labels as LB
    b = C.load_json(os.path.join(K, "shanghaitech_bolme.json"))
    V = sorted(set(b["train"]) | set(b["val"]))
    assert not set(V) & set(b["test"])
    with contextlib.redirect_stdout(io.StringIO()):
        E_ = {v: LB.load_labels("shanghaitech", v) for v in V}
    z = {k: np.load(os.path.join(K, "shanghaitech_%s.npz" % k)) for k in ("R0", "C")}
    T = {v: len(E_[v]["anom"]) for v in V}
    kos = os.path.join(K, "shanghaitech_S0_secim.jsonl")
    kol = {"R0": {v: z["R0"][v] for v in V}, "C": {v: z["C"][v] for v in V}, "S0": S0.s0_skor(kos, T, 26, 36)[0]}
    for e, n in ((0.5, 2), (0.6, 2), (0.5, 3)):
        y = "/tmp/ard_%d.jsonl" % os.getpid()
        yaz(kos, y, 36, e, n)
        kol["S0-ard %.1f/%d" % (e, n)] = S0.s0_skor(y, T, 26, 36)[0]
        os.remove(y)
    kol["S0uC"] = {v: np.maximum(kol["S0"][v], kol["C"][v]) for v in V}
    kol["S0-ard u C"] = {v: np.maximum(kol["S0-ard 0.5/2"][v], kol["C"][v]) for v in V}
    R = {k: D.degerlendir(S, E_, "shanghaitech", 24, n_boot=200) for k, S in kol.items()}
    for k, r in R.items():
        h, g = r["grup"]["hepsi"], r["grup"]["varlik+kinematik"]
        f, ci = D.fark_araligi(r, R["S0"], "hepsi", 24, n_boot=500)
        g_, cg = D.fark_araligi(r, R["S0"], "varlik+kinematik", 24, n_boot=500)
        print("%-13s hepsi F1 %.3f (yakalama %.2f kesinlik %.2f yanlis %.1f dk/saat) | v+k F1 %.3f | S0'a gore hepsi %+.3f [%+.3f, %+.3f], v+k %+.3f [%+.3f, %+.3f]" % (
            k, h["f1"], h["yakalama"], h["kesinlik"], h["ya_dk"], g["f1"], f, ci[0], ci[1], g_, cg[0], cg[1]))


if __name__ == "__main__":
    if sys.argv[1] == "dene":
        dene()
    else:
        yaz(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 36)
