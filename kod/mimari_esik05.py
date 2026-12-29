# saha kaydi hic yokken (sabit esik 0.5) SC0 ve S0+ ne aliyor
import os, sys
sys.path.insert(0, os.path.expanduser("~/proje/kod"))
import numpy as np
import common as C, esit_butce as EB, temiz_test as TT
r = np.random.RandomState(0); B = {}; F = {}
for d in ("shanghaitech", "avenue"):
    fps = C.get_dataset_cfg(d)["fps"]
    S, N = (EB.yukle(d, o, [], ek_kol=["SC0=SC0"]) for o in (d, d + "_normal"))
    E = TT.etiket(d, {v: len(s) for v, s in S["R0"].items()})
    G = {k: np.concatenate([TT.bolum_sayim(E[v]["anom"], E[v]["anom"], S[k][v].max(1) >= .5, fps) for v in sorted(E)]) for k in ("R0", "C", "S0+", "SC0")}
    ix = r.randint(0, len(G["R0"]), (1000, len(G["R0"])))
    for k in G:
        o = TT.olc(G[k].sum(0)); F[k, d] = o[0]; B[k, d] = np.array([TT.olc(G[k][i].sum(0))[0] for i in ix])
        print(d, "%-4s esik 0.50 F1 %.3f yakalama %.3f dogruluk %.3f olaysiz yanlis %.1f dk/saat" % (k, o[0], o[1], o[2], 60 * np.concatenate([x.max(1) >= .5 for x in N[k].values()]).mean()))
for k in ("C", "S0+", "SC0"):
    f = lambda x: .5 * sum(x[k, d] - x["R0", d] for d in ("shanghaitech", "avenue"))
    print(k, "ort F1 %.3f, - R0 %+.3f [%+.3f, %+.3f]" % (.5 * (F[k, "shanghaitech"] + F[k, "avenue"]), f(F), *np.percentile(f(B), [2.5, 97.5])))
