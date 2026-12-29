# fark hangi sahadan geliyor + R0'dan tek kural (dancing) cikinca ne oluyor + ornek anlar
import os, sys, json
sys.path.insert(0, os.path.expanduser("~/proje/kod"))
import numpy as np
import common as C, esit_butce as EB, temiz_test as TT
KOL = {"R0": 0.5, "R0-": 0.5, "R0A": 0.5, "C": 0.39, "S0+": 0.59, "SC0": 0.46}
r = np.random.RandomState(0); BT = {}; NOK = {}
for d in ("shanghaitech", "avenue"):
    cfg = C.get_dataset_cfg(d); fps = cfg["fps"]; cats = cfg["cats"]
    S, N = (EB.yukle(d, o, [], ek_kol=["R0A=R0A", "SC0=SC0"]) for o in (d, d + "_normal"))
    for A in (S, N):  # R0-: en gurultulu tek kural kapali (Avenue: dancing, ShanghaiTech: falling)
        j = cats.index("dancing" if d == "avenue" else "falling")
        A["R0-"] = {v: np.where(np.arange(len(cats)) == j, 0, s) for v, s in A["R0"].items()}
    E = TT.etiket(d, {v: len(s) for v, s in S["R0"].items()})
    G = {k: np.concatenate([TT.bolum_sayim(E[v]["anom"], E[v]["anom"], S[k][v].max(1) >= e, fps) for v in sorted(E)]) for k, e in KOL.items()}
    n = len(G["R0"]); ix = r.randint(0, n, (2000, n))
    print("==", d)
    for k, e in KOL.items():
        o = TT.olc(G[k].sum(0)); BT[k, d] = np.array([TT.olc(G[k][i].sum(0))[0] for i in ix]); NOK[k, d] = o[0]
        y = 60 * np.concatenate([x.max(1) >= e for x in N[k].values()]).mean()
        print("  %-4s F1 %.3f  yakalama %.3f  uyari dogrulugu %.3f  test yanlis dk/saat %.1f  olaysiz %.1f" % (k, o[0], o[1], o[2], o[3], y))
    for a, b in (("SC0", "R0"), ("SC0", "R0-"), ("SC0", "R0A"), ("SC0", "C"), ("S0+", "R0"), ("S0+", "R0-")):
        q = BT[a, d] - BT[b, d]; print("   %s - %s %+.3f [%+.3f, %+.3f]" % (a, b, NOK[a, d] - NOK[b, d], *np.percentile(q, [2.5, 97.5])))
print("== iki sahanin ortalamasi")
for a, b in (("SC0", "R0"), ("SC0", "R0-"), ("SC0", "R0A"), ("SC0", "C"), ("S0+", "R0"), ("S0+", "R0-")):
    f = lambda x: 0.5 * (x[a, "shanghaitech"] + x[a, "avenue"] - x[b, "shanghaitech"] - x[b, "avenue"])
    print("   %s - %s %+.3f [%+.3f, %+.3f]" % (a, b, f(NOK), *np.percentile(f(BT), [2.5, 97.5])))
