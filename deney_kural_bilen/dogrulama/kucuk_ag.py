# -*- coding: utf-8 -*-
"""Sonradan (etiketler acikken): benzetimle egitilen kucuk ag (Msde) IITB-Corridor'da. Tarif 24 Aralik'takiyle ayni: ayarli2/havuz_a.jsonl, s1_kucuk.egit, esik 0,50.
  python kucuk_ag.py egit | puan"""
import sys; kip = sys.argv[1]; sys.argv = ["x", "yok"]
import glob, json, multiprocessing as mp, os
import numpy as np
import puan as PU
from puan import TT, npz, esles, K, FPS
import common as C, features as F, mlp_np as M, s1_kucuk as KU
E = os.path.expanduser("~/proje/egitim/ayarli2"); AG = os.path.expanduser("~/proje_iitb/egitim/ms")
def bir(p):
    fr = F.load_jsonl(p); fr = F.frames_dense(fr, max(int(d["f"]) for d in fr) + 1, FPS)
    return os.path.splitext(os.path.basename(p))[0], KU.uyari_skoru(M.MLP.load(AG + "/iitb_Ms.json").forward(F.compute_features(fr, fps=FPS)))
if kip == "egit":
    class A: out = AG; havuz = [E + "/havuz_a.jsonl"]; kume = ["ucsd", "iitb"]
    KU.egit(A)
    a, b = (json.load(open(x)) for x in (AG + "/ucsd_Ms.json", E + "/ms/ucsd_Ms.json")); print("UCSD agi kayitli agla ayni mi:", a == b); X = np.random.RandomState(0).normal(size=(500, len(F.FEATURE_NAMES))); print("en buyuk cikti farki", float(np.abs(M.MLP.load(AG + "/ucsd_Ms.json").forward(X) - M.MLP.load(E + "/ms/ucsd_Ms.json").forward(X)).max()))
else:
    for h in ("iitb", "iitb_normal"):
        with mp.Pool(12) as q: R = dict(q.map(bir, sorted(glob.glob(os.path.join(C.SONUC, "dumps", h, "*.jsonl"))), chunksize=2))
        np.savez_compressed(os.path.join(PU.PC, h + "_Msde.npz"), **R)
    KL = ("Msde", "T0", "R0"); O = {v: a[0] for v, a in esles().items()}; S = {k: npz(k, "iitb") for k in KL}; N = {k: np.concatenate(list(npz(k, "iitb_normal").values())) for k in KL}; V = sorted(O); Y = {}
    for v in V:
        x = np.ravel(np.load(os.path.join(K, O[v] + ".npy"))); T = len(S["R0"][v]); y = np.zeros(T, bool); y[:len(x)] = x[:T] > 0; Y[v] = (y, np.arange(T) >= len(x))
        assert len(S["Msde"][v]) == T
    say = lambda k, e: np.concatenate([TT.bolum_sayim(Y[v][0], Y[v][0], S[k][v] >= e, FPS, Y[v][1]) for v in V]); o = {}
    from kare_auc import auc, yum
    m = np.concatenate([~Y[v][1] for v in V]); yy = np.concatenate([Y[v][0] for v in V])[m]; o["auc"] = 100 * float(auc(yy, np.concatenate([yum(S["Msde"][v].astype(float), .5 * FPS) for v in V])[m]))
    for b in ("tasinan", 10, 5):
        B = {}
        for k in KL:
            if b == "tasinan": e = .5
            else: g = np.unique(np.quantile(N[k], np.linspace(.5, 1, 20001))); d = np.array([60 * np.mean(N[k] >= x) for x in g]); e = g[np.flatnonzero(d <= b)[0]]
            B[k] = (say(k, e), 60 * float(np.mean(N[k] >= e)))
        n = len(B["T0"][0]); P = np.random.RandomState(0).randint(0, n, (2000, n)); bt = {k: np.array([TT.olc(x)[0] for x in B[k][0][P].sum(1)]) for k in KL}; q = {k: TT.olc(B[k][0].sum(0)) for k in KL}
        o[str(b)] = {k: dict(f1=[float(q[k][0])] + [float(z) for z in np.percentile(bt[k], [2.5, 97.5])], yakalanan=int(B[k][0][:, 1].sum()), pay=float(q[k][2]), yanlis=float(q[k][3]), olaysiz=B[k][1]) for k in KL}
        o["%s T0-Msde" % b] = [float(q["T0"][0] - q["Msde"][0])] + [float(z) for z in np.percentile(bt["T0"] - bt["Msde"], [2.5, 97.5])]
        print(b, {k: (round(x["f1"][0], 3), x["yakalanan"], round(x["yanlis"], 1), round(x["olaysiz"], 1)) for k, x in o[str(b)].items()}, "T0-Msde %+.3f [%+.3f; %+.3f]" % tuple(o["%s T0-Msde" % b]))
    print("Msde tasinan", o["tasinan"]["Msde"], "AUC %.1f" % o["auc"]); json.dump(o, open(os.path.join(PU.BU, "kucuk_ag.json"), "w"), indent=1)
