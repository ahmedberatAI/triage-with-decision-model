# -*- coding: utf-8 -*-
"""T1 raporu icin: T0 ve T1k kollarinin araliklari, ornek nadirlikler. Etiket okur."""
import json, os, sys, numpy as np
import kural_bilen_pc_kos as KB, nadirlik as ND, temiz_test as TT
from kural_bilen_pc_kos import r0, kol_oku, SON
DEV = ("shanghaitech", "avenue"); tur, fps = ND.tur, ND.fps
N = {d: r0(d + "_normal") for d in DEV}; TB = {t: ND.tablo([np.concatenate([s[:, tur(d).index(t)] for s in N[d].values()]) for d in DEV if t in tur(d)]) for t in sorted({t for d in DEV for t in tur(d)})}
MN = {d: ND.model_puani("T1", d + "_normal") for d in DEV}; QM = ND.tablo([np.concatenate(list(MN[d].values())) for d in DEV])
if sys.argv[1] == "ornek":
    o = {"kural_0.5": {t: float(TB[t](np.array([.5]))[0]) for t in TB}, "kural_1.0": {t: float(TB[t](np.array([1.0]))[0]) for t in TB}, "model": {str(p): float(QM(np.array([p]))[0]) for p in (.1, .3, .5, .6, .8, .9, .95, .99)}}
    json.dump(o, open(os.path.join(KB.BU, "ornek.json"), "w"), indent=1); print(json.dumps(o, indent=1)); sys.exit()
for kol, e in (("T0", 3.007), ("T1k", 4.261)):
    for k in ND.KUME:
        M = ND.model_puani("T1", k) if kol == "T1k" else None; o = {}
        for v, s in r0(k).items():
            q = np.stack([-np.log(TB[t](s[:, j])) if t in TB else np.zeros(len(s)) for j, t in enumerate(tur(k))], 1); m = np.roll(-np.log(QM(M[v])), len(s) // 2) if M else 0
            p = q.max(1) + m; z = np.zeros(q.shape, np.float32); z[np.arange(len(q)), q.argmax(1)] = 1 / (1 + np.exp(-(p - e))) * (1 + 1e-7); o[v] = z
        np.savez_compressed(os.path.join(SON, "%s_%s.npz" % (k, kol)), **o)
KL = ["T0", "T1", "T1k", "T2", "U0", "U1", "U2", "R0A", "Ce", "S30e", "SC30e", "Msde"]
for cik, K in (("t1_gelistirme", list(DEV)), ("t1_yeni", ["ucsd", "behave", "caviar"])):
    sys.argv = ["x", "--kume"] + K + ["--boot", "2000", "--cikti", "../../deney_kural_bilen/" + cik, "--kol"] + ["%s=%s" % (k, k) for k in KL] + ["--cift", "T1:T0", "T1:T1k", "T1:R0A", "T1:S30e", "T1:Ce", "T1:Msde", "T0:R0A", "T0:Ce", "T1:SC30e"]; TT.main()
