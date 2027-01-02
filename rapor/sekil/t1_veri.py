# -*- coding: utf-8 -*-
"""T1 raporunun yeni sekilleri icin veri (WSL).  PROJE_ROOT=~/proje_iitb  python t1_veri.py -> sonuclar/pc/t1_sekil.json + aday listesi"""
import sys; sys.argv = ["x", "yok"]
import json, os, numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ""); sys.path.insert(0, D + "deney_kural_bilen/dogrulama")
import puan as PU
from puan import TT, npz, esles, K, FPS, C
import nadirlik as ND, kural_bilen_pc_kos as KB
o = {}
# 1) Avenue olaysiz kayit: hazir ve kalibre
N = {d: KB.r0(d + "_normal") for d in ND.DEV}; tur = ND.tur
TB = {t: ND.tablo([np.concatenate([s[:, tur(d).index(t)] for s in N[d].values()]) for d in ND.DEV if t in tur(d)]) for t in sorted({t for d in ND.DEV for t in tur(d)})}
for d in ND.DEV:
    r = N[d]; q = {v: np.stack([-np.log(TB[t](s[:, j])) for j, t in enumerate(tur(d))], 1) for v, s in r.items()}
    o[d] = dict(hazir=60 * float(np.mean(np.concatenate([s.max(1) >= .5 for s in r.values()]))), kalibre=60 * float(np.mean(np.concatenate([z.max(1) >= 3.007 for z in q.values()]))), turler=tur(d)); print(d, o[d])
    if d == "avenue":
        v = sorted(r)[0]; o["avenue_video"] = {v: dict(hazir=C.runs(r[v].max(1) >= .5), kalibre=C.runs(q[v].max(1) >= 3.007), T=len(r[v]), dans=C.runs(r[v][:, tur(d).index("dancing")] >= .5)) for v in sorted(r)}
        for v in sorted(r)[:20]: print(v, len(r[v]), "hazir %.2f kalibre %.2f dans %.2f" % ((r[v].max(1) >= .5).mean(), (q[v].max(1) >= 3.007).mean(), (r[v][:, tur(d).index("dancing")] >= .5).mean()))
# 2) IITB egrileri
KL = ("R0", "T0", "T1", "Ce", "Msde"); O = {v: a[0] for v, a in esles().items()}; S = {k: npz(k, "iitb") for k in KL}; NN = {k: np.concatenate(list(npz(k, "iitb_normal").values())) for k in KL}; V = sorted(O); Y = {}
for v in V:
    x = np.ravel(np.load(os.path.join(K, O[v] + ".npy"))); T = len(S["R0"][v]); y = np.zeros(T, bool); y[:len(x)] = x[:T] > 0; Y[v] = (y, np.arange(T) >= len(x))
H = [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 20]; o["egri"] = {}
ESK = {}
for k in KL:
    g = np.unique(np.quantile(NN[k], np.linspace(.3, 1, 20001))); d = np.array([60 * np.mean(NN[k] >= x) for x in g]); L = []; son = None
    for b in H:
        i = np.flatnonzero(d <= b)
        if not len(i): continue
        e = g[i[0]]; ESK[k, b] = e
        if son == e: continue
        son = e; c = np.concatenate([TT.bolum_sayim(Y[v][0], Y[v][0], S[k][v] >= e, FPS, Y[v][1]) for v in V]); q = TT.olc(c.sum(0)); L.append([float(d[i[0]]), int(c[:, 1].sum()), float(q[0]), float(q[3])])
    o["egri"][k] = L; print(k, [(round(a, 1), b, round(f, 3)) for a, b, f, _ in L])
# 3) zaman cizgisi adaylari: esit yanlis uyari 5
o["iitb"] = {}
for v in V:
    y = Y[v][0]; o["iitb"][v] = dict(T=len(y), olay=C.runs(y), **{k: C.runs(S[k][v] >= ESK[k, 5]) for k in ("R0", "T0")}, **{k + "_10": C.runs(S[k][v] >= ESK[k, 10]) for k in ("R0", "T0")})
Z = np.load(os.path.join(PU.PC, "iitb_T0.npz")); CATS = list(C.get_dataset_cfg("iitb")["cats"]); o["iitb_cats"] = CATS
for v in V: z = Z[v]; o["iitb"][v]["tur"] = [CATS[int(z[a:b + 1].max(0).argmax())] for a, b in o["iitb"][v]["T0"]]
json.dump(o, open(D + "sonuclar/pc/t1_sekil.json", "w"), default=int)
def orts(R, a, b): return any(x <= b + 50 and w >= a - 12 for x, w in R)
for v in V:
    q = o["iitb"][v]; E = q["olay"]; print(v, "sn %.0f" % (q["T"] / 25), "olay", len(E), "T0", sum(orts(q["T0"], *e) for e in E), "R0", sum(orts(q["R0"], *e) for e in E), "tur", sorted(set(q["tur"])), end=" | ")
