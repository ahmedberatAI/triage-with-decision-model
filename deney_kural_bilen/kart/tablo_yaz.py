# -*- coding: utf-8 -*-
"""T1'in donmus nadirlik tablolarini karta uygun kucuk dosyaya yazar (basamak islevi; kayipsiz)."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import nadirlik as ND
from kural_bilen_pc_kos import r0
def basamak(L):
    """sahalar esit agirlikta: q(x) = ort_k P(a >= x). -> (sinirlar, degerler): x <= sinir[i] icin deger[i], hepsinden buyukse taban"""
    u = np.unique(np.concatenate(L)); q = np.mean([1 - np.searchsorted(np.sort(a), u, side="left") / len(a) for a in L], 0); q = np.clip(q, ND.TABAN, 1)
    son = np.r_[q[1:] != q[:-1], True]  # ayni degerli ardisik basamaklarin yalniz sonuncusu
    return u[son].astype(np.float64), q[son]
DEV, tur = ND.DEV, ND.tur; N = {d: r0(d + "_normal") for d in DEV}; o = {}
for t in sorted({t for d in DEV for t in tur(d)}):
    L = [np.concatenate([s[:, tur(d).index(t)] for s in N[d].values()]).astype(np.float64) for d in DEV if t in tur(d)]; o["x_" + t], o["q_" + t] = basamak(L)
    f = ND.tablo(L); x = np.concatenate([np.random.RandomState(0).uniform(0, 1, 5000), o["x_" + t], [0, .49, .5, 1]]); i = np.searchsorted(o["x_" + t], x, side="left"); y = np.where(i < len(o["q_" + t]), np.r_[o["q_" + t], 0][np.minimum(i, len(o["q_" + t]))], ND.TABAN)
    assert np.abs(y - f(x)).max() < 1e-12, t
L = [np.concatenate(list(ND.model_puani("T1", d + "_normal").values())).astype(np.float64) for d in DEV]; o["x_model"], o["q_model"] = basamak(L); o["esik"] = np.array([4.44])
y = os.path.join(os.path.dirname(os.path.abspath(__file__)), "t1_tablo.npz"); np.savez_compressed(y, **o); print(y, os.path.getsize(y), {k: len(v) for k, v in o.items() if k[0] == "x"})
