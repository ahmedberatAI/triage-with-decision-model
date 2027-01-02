# -*- coding: utf-8 -*-
"""Sonradan: esit yanlis uyarida yakalama, olay payi, testteki yanlis uyari ve hic susmayan tabana fark.  ek2.py ile ayni esik secimi ve ornekleme."""
import sys; sys.argv = ["x", "yok"]
import json, os, numpy as np
import puan as PU
from puan import TT, npz, esles, K, FPS
KL = ("R0", "T0", "T1", "Ce"); O = {v: a[0] for v, a in esles().items()}; S = {k: npz(k, "iitb") for k in KL}; N = {k: np.concatenate(list(npz(k, "iitb_normal").values())) for k in KL}; V = sorted(O); Y = {}
for v in V:
    x = np.ravel(np.load(os.path.join(K, O[v] + ".npy"))); T = len(S["R0"][v]); y = np.zeros(T, bool); y[:len(x)] = x[:T] > 0; Y[v] = (y, np.arange(T) >= len(x))
S["HEP"] = {v: np.ones(len(S["R0"][v])) for v in V}
say = lambda k, e: np.concatenate([TT.bolum_sayim(Y[v][0], Y[v][0], S[k][v] >= e, FPS, Y[v][1]) for v in V])
H = say("HEP", .5); n = len(H); P = np.random.RandomState(0).randint(0, n, (2000, n)); bt = lambda c: np.array([TT.olc(x)[0] for x in c[P].sum(1)]); HB = bt(H); hf = TT.olc(H.sum(0)); o = {"HEP": dict(f1=float(hf[0]), yakalama=float(hf[1]), pay=float(hf[2]), yanlis=float(hf[3]))}
for b in ("tasinan", 10, 5):
    for k in KL:
        if b == "tasinan": e = .5
        else: g = np.unique(np.quantile(N[k], np.linspace(.5, 1, 20001))); d = np.array([60 * np.mean(N[k] >= x) for x in g]); e = g[np.flatnonzero(d <= b)[0]]
        c = say(k, e); q = TT.olc(c.sum(0)); f = [float(q[0] - hf[0])] + [float(z) for z in np.percentile(bt(c) - HB, [2.5, 97.5])]
        o["%s %s" % (b, k)] = dict(f1=float(q[0]), yakalanan=int(c[:, 1].sum()), yakalama=float(q[1]), pay=float(q[2]), yanlis=float(q[3]), olaysiz=60 * float(np.mean(N[k] >= e)), taban=f)
        print(b, k, "F1 %.3f yak %d pay %.3f testte yanlis %.1f olaysiz %.1f | taban farki %+.3f [%+.3f; %+.3f]" % (q[0], c[:, 1].sum(), q[2], q[3], o["%s %s" % (b, k)]["olaysiz"], *f))
print("HEP", o["HEP"]); json.dump(o, open(os.path.join(PU.BU, "ek3.json"), "w"), indent=1)
