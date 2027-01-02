# -*- coding: utf-8 -*-
"""Etiketler acildiktan sonra: tur dokumu, kapsanan turler, esit yanlis uyari, bagimsiz F1"""
import collections, json, os, re, sys
sys.argv = ["x", "yok"]
import puan as PU, numpy as np
from puan import C, TT, np, npz, E, esles, K, KOL, FPS
O = {v: a[0] for v, a in esles().items()}; R0 = npz("R0", "iitb"); V = sorted(O)
ad = {v: E["video"][v] for v in V}; kl = collections.Counter("/".join(re.sub(r"\d+", "#", p) for p in ad[v].split("/")[:-1]) for v in V); print("klasor kaliplari", dict(kl)); print("ornek adlar", [ad[v].split("/", 1)[-1] for v in V[:6]])
Y = {}; deg = collections.Counter()
for v in V:
    x = np.ravel(np.load(os.path.join(K, O[v] + ".npy"))); T = len(R0[v]); y = np.zeros(T, int); n = min(T, len(x)); y[:n] = x[:n]; Y[v] = (y, np.arange(T) >= n); deg.update(np.unique(x).tolist())
print("etiket degerleri (kac videoda)", dict(deg))
json.dump({v: ad[v] for v in V}, open("/tmp/iitb_ad.json", "w"))
S = {k: npz(k, "iitb") for k in KOL}; N = {k: np.concatenate(list(npz(k, "iitb_normal").values())) for k in KOL}
def f1(U, Y=Y):
    a0, a1 = 12, 50; n = y_ = ic = dis = 0
    for v in V:
        g, yok = Y[v][0] > 0, Y[v][1]; u = U[v]; gen = np.zeros(len(g), bool); d = np.flatnonzero(np.diff(np.r_[0, g.astype(int), 0])); 
        for b, s in zip(d[::2], d[1::2]): n += 1; y_ += bool(u[max(b - a0, 0):s + a1].any()); gen[max(b - a0, 0):s + a1] = True
        ic += (u & g).sum(); dis += (u & ~gen & ~yok).sum()
    r, p = y_ / n, ic / (ic + dis); return 2 * r * p / (r + p), y_, n
print("bagimsiz:", {k: "%.3f %d/%d" % f1({v: S[k][v] >= .5 for v in V}) for k in KOL})
print("== egitim kaydinda esit yanlis uyari (esik hedef sahanin egitim kaydindan)")
def kay(k): return {v: S[k][v] for v in V}
for b in (20, 15, 10, 5, 2, 1):
    s = []
    for k in KOL:
        e = np.unique(np.quantile(N[k], np.linspace(.5, 1, 20001))); d = np.array([60 * np.mean(N[k] >= x) for x in e]); i = np.flatnonzero(d <= b); x = e[i[0]] if len(i) else np.inf; r = f1({v: S[k][v] >= x for v in V}); s.append("%s %.3f (%d, %.1f)" % (k, r[0], r[1], d[i[0]] if len(i) else 0))
    print("%2d dk/saat | " % b + " | ".join(s))
