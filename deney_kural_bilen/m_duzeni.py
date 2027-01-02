# -*- coding: utf-8 -*-
"""M: T0 (bilinen turler) VEYA karar modeli (yalniz kurali olmayan turler, 0,60). Etiket okur.  python m_duzeni.py [iitb]"""
import json, os, sys
IITB = len(sys.argv) > 1
if IITB: sys.path[:0] = [os.path.expanduser("~/proje_iitb/kod"), os.path.expanduser("~/proje_iitb/deney"), "$HOME/triage-with-decision-model/deney_kural_bilen/dogrulama"]
import numpy as np
import nadirlik as ND, temiz_test as TT, rules as R
from kural_bilen_pc_kos import r0, kol_oku, C
DEV = ("shanghaitech", "avenue"); tur, fps = ND.tur, ND.fps; BU = "$HOME/triage-with-decision-model/deney_kural_bilen"
N = {d: r0(d + "_normal") for d in DEV}; TB = {t: ND.tablo([np.concatenate([s[:, tur(d).index(t)] for s in N[d].values()]) for d in DEV if t in tur(d)]) for t in sorted({t for d in DEV for t in tur(d)})}
var = lambda t: t in TB and R.default_params([t])["cats"][t].get("enabled", False)
def t0(k, cikar=()): return {v: np.max([-np.log(TB[t](s[:, j])) if var(t) and t not in cikar else np.zeros(len(s)) for j, t in enumerate(tur(k))], 0) >= 3.007 for v, s in r0(k).items()}
def mdl(k, dosya="S30", kuralsiz=None):
    M = kol_oku(k, "x=" + dosya, {v: len(s) for v, s in r0(k).items()}, fps(k))[1]; ks = [j for j, t in enumerate(tur(k)) if not var(t)] if kuralsiz is None else kuralsiz
    return {v: np.isin(m.argmax(1), ks) & (m.max(1) >= .60) for v, m in M.items()}
if IITB:
    sys.argv = ["x", "yok"]; import puan as PU
    O = {v: a[0] for v, a in PU.esles().items()}; U0, UM = t0("iitb"), mdl("iitb"); Y = {}
    for v in O:
        x = np.ravel(np.load(os.path.join(PU.K, O[v] + ".npy"))); T = len(U0[v]); y = np.zeros(T, bool); y[:len(x)] = x[:T] > 0; Y[v] = (y, np.arange(T) >= len(x))
    say = lambda U: np.concatenate([TT.bolum_sayim(Y[v][0], Y[v][0], U[v], 25.0, Y[v][1]) for v in sorted(O)]); a, b = say(U0), say({v: U0[v] | UM[v] for v in U0}); P = np.random.RandomState(0).randint(0, len(a), (2000, len(a)))
    d = [TT.olc(y)[0] - TT.olc(x)[0] for x, y in zip(a[P].sum(1), b[P].sum(1))]; n0, nm = t0("iitb_normal"), mdl("iitb_normal"); dk = lambda U: 60 * float(np.mean(np.concatenate(list(U.values()))))
    o = {"T0": [float(x) for x in TT.olc(a.sum(0))], "M": [float(x) for x in TT.olc(b.sum(0))], "M-T0": [float(TT.olc(b.sum(0))[0] - TT.olc(a.sum(0))[0])] + [float(x) for x in np.percentile(d, [2.5, 97.5])], "yak": [int(a[:, 1].sum()), int(b[:, 1].sum())], "olaysiz": [dk(n0), dk({v: n0[v] | nm[v] for v in n0})], "model_uyari": dk(UM)}
    print("iitb", o); json.dump(o, open(BU + "/m_iitb.json", "w"), indent=1); sys.exit()
out = {}
for G in (("shanghaitech", "avenue"), ("ucsd", "behave", "caviar")):
    BT = []
    for d in G:
        E = TT.etiket(d, {v: len(s) for v, s in r0(d).items()}); U, M = t0(d), mdl(d); say = lambda U: np.concatenate([TT.bolum_sayim(E[v]["anom"], E[v]["anom"], U[v], fps(d), E[v].get("belirsiz")) for v in sorted(E)]); a, b = say(U), say({v: U[v] | M[v] for v in U})
        P = np.random.RandomState(0).randint(0, len(a), (2000, len(a))); BT.append([TT.olc(y)[0] - TT.olc(x)[0] for x, y in zip(a[P].sum(1), b[P].sum(1))]); out[d] = {"T0": float(TT.olc(a.sum(0))[0]), "M": float(TT.olc(b.sum(0))[0]), "yak": [int(a[:, 1].sum()), int(b[:, 1].sum()), int(a[:, 0].sum())], "kuralsiz": [t for t in tur(d) if not var(t)]}; print(d, out[d])
    k = "gelistirme" if G[0] == "shanghaitech" else "uc_saha"; out[k] = {x: float(np.mean([out[d][x] for d in G])) for x in ("T0", "M")}; out[k]["M-T0"] = [out[k]["M"] - out[k]["T0"]] + [float(x) for x in np.percentile(np.mean(BT, 0), [2.5, 97.5])]; print(k, out[k])
TEK = ("bicycle", "car", "motorcycle", "skateboarding", "hand_truck")  # cumle eklenmis butun sistem: tekerlekli turlerin kurali yok
for ad in ("K1", "K1tr"):
    d = "shanghaitech"; E = TT.etiket(d, {v: len(s) for v, s in r0(d).items()}); U = t0(d, TEK); M = kol_oku(d, "x=" + ad, {v: len(s) for v, s in r0(d).items()}, fps(d))[1]; n = next(iter(M.values())).shape[1]; W = mdl(d, ad, [n - 1]); ct = tur(d)
    say = lambda U, tk: np.concatenate([TT.bolum_sayim(E[v]["cats"][:, [ct.index(x) for x in TEK]].max(1) if tk else E[v]["anom"], E[v]["anom"], U[v], fps(d), E[v].get("belirsiz")) for v in sorted(E)]); w = say(W, True).sum(0); t = {"cumlesiz": U, "cumleyle": {v: U[v] | W[v] for v in U}, "butun kurallar": t0(d)}
    f = {k: float(TT.olc(say(x, False).sum(0))[0]) for k, x in t.items()}; a, b = say(t["cumlesiz"], False), say(t["cumleyle"], False); P = np.random.RandomState(0).randint(0, len(a), (2000, len(a))); f["katki"] = [f["cumleyle"] - f["cumlesiz"]] + [float(x) for x in np.percentile([TT.olc(y)[0] - TT.olc(x)[0] for x, y in zip(a[P].sum(1), b[P].sum(1))], [2.5, 97.5])]; out[ad] = {"tekerlekli": [int(w[1]), int(w[0])], "butun_olaylar": f}; print(ad, out[ad])
json.dump(out, open(BU + "/m_duzeni.json", "w"), indent=1)
