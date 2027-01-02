# -*- coding: utf-8 -*-
"""Sonradan: T0 - R0 farki esit yanlis uyarida (aralikla); butun sahalar birlikte T1 - T0"""
import sys; sys.argv = ["x", "yok"]
import json, os, numpy as np
import puan as PU
from puan import TT, npz, esles, K, KOL, FPS
O = {v: a[0] for v, a in esles().items()}; S = {k: npz(k, "iitb") for k in KOL}; N = {k: np.concatenate(list(npz(k, "iitb_normal").values())) for k in KOL}; V = sorted(O); Y = {}
for v in V:
    x = np.ravel(np.load(os.path.join(K, O[v] + ".npy"))); T = len(S["R0"][v]); y = np.zeros(T, bool); y[:len(x)] = x[:T] > 0; Y[v] = (y, np.arange(T) >= len(x))
say = lambda k, e: np.concatenate([TT.bolum_sayim(Y[v][0], Y[v][0], S[k][v] >= e, FPS, Y[v][1]) for v in V]); o = {}
for b in (10, 5):
    B = {}
    for k in ("R0", "T0", "T1", "Ce"):
        e = np.unique(np.quantile(N[k], np.linspace(.5, 1, 20001))); d = np.array([60 * np.mean(N[k] >= x) for x in e]); B[k] = say(k, e[np.flatnonzero(d <= b)[0]])
    n = len(B["T0"]); P = np.random.RandomState(0).randint(0, n, (2000, n)); BT = {k: np.array([TT.olc(x)[0] for x in c[P].sum(1)]) for k, c in B.items()}; F = {k: TT.olc(c.sum(0))[0] for k, c in B.items()}
    for x, y in (("T0", "R0"), ("T1", "R0"), ("T0", "T1"), ("T0", "Ce")): o["%d %s-%s" % (b, x, y)] = [float(F[x] - F[y])] + [float(q) for q in np.percentile(BT[x] - BT[y], [2.5, 97.5])]; print(b, "dk/saat", x, "-", y, "%+.3f [%+.3f; %+.3f]" % tuple(o["%d %s-%s" % (b, x, y)]))
    o["%d f1" % b] = {k: float(f) for k, f in F.items()}
json.dump(o, open(os.path.join(PU.BU, "ek2.json"), "w"), indent=1)
