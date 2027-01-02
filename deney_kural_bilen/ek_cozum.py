# -*- coding: utf-8 -*-
"""T1 icin sonradan eklenen denetimler. Etiket okur."""
import sys, numpy as np
import kural_bilen_pc_kos as KB, nadirlik as ND, temiz_test as TT, etiketsiz_deger as D0
from kural_bilen_pc_kos import r0, kol_oku
DEV, YENI = ("shanghaitech", "avenue"), ("ucsd", "behave", "caviar"); tur, fps = ND.tur, ND.fps
N = {d: r0(d + "_normal") for d in DEV}; TB = {t: ND.tablo([np.concatenate([s[:, tur(d).index(t)] for s in N[d].values()]) for d in DEV if t in tur(d)]) for t in sorted({t for d in DEV for t in tur(d)})}
QM = ND.tablo([np.concatenate(list(ND.model_puani("T1", d + "_normal").values())) for d in DEV])
kay = lambda s: np.roll(s, len(s) // 2)
def puan(k, kol):
    M = ND.model_puani("T1", k); o = {}
    for v, s in r0(k).items():
        q = np.max([-np.log(TB[t](s[:, j])) if t in TB else np.zeros(len(s)) for j, t in enumerate(tur(k))], 0)
        m = -np.log(QM(M[v])); o[v] = {"T0": q, "T1": q + m, "T1k": q + kay(m), "Tm": m}[kol]
    return o
for d in YENI: assert True
def refer(k, kol):
    return {v: s.max(1) for v, s in kol_oku(k, "x=" + kol, {v: len(s) for v, s in r0(k).items()}, fps(k))[1].items()}
def esik(f, b):
    A = [np.sort(np.concatenate(list(f(d + "_normal").values()))) for d in DEV]
    for e in np.unique(np.concatenate([np.quantile(a, np.linspace(.7, 1, 1501)) for a in A])):
        if np.mean([60 * np.mean(a >= e) for a in A]) <= b: return e
    return np.inf
ET = {d: TT.etiket(d, {v: len(s) for v, s in r0(d).items()}) for d in DEV + YENI}
def kendi_f1(d, U):
    """temiz_test'ten bagimsiz, ayni tanim: 0,5 s once - 2 s sonra; yanlis uyari o genisletilmis araligin disinda"""
    f = fps(d); a0, a1 = int(round(.5 * f)), int(round(2 * f)); n = y = ic = dis = 0
    for v, e in ET[d].items():
        g = np.asarray(e["anom"]) > 0; u = U[v]; yok = np.asarray(e.get("belirsiz", np.zeros(len(g), bool))); gen = np.zeros(len(g), bool); i = 0
        while i < len(g):
            if g[i]:
                j = i
                while j < len(g) and g[j]: j += 1
                n += 1; y += bool(u[max(i - a0, 0):j + a1].any()); gen[max(i - a0, 0):j + a1] = True; i = j
            else: i += 1
        ic += (u & g).sum(); dis += (u & ~gen & ~yok).sum()
    r, p = y / n, ic / max(ic + dis, 1); return 2 * r * p / max(r + p, 1e-9), y, n
def sayim(d, U): return np.concatenate([TT.bolum_sayim(ET[d][v]["anom"], ET[d][v]["anom"], U[v], fps(d), ET[d][v].get("belirsiz")) for v in sorted(ET[d])])
K = {"T1": lambda k: puan(k, "T1"), "T0": lambda k: puan(k, "T0"), "T1k": lambda k: puan(k, "T1k"), "S30": lambda k: refer(k, "S30"), "C": lambda k: refer(k, "Ce"), "R0A": lambda k: refer(k, "R0A")}
B = {}
for b in (10, 5, 2, 1):
    print("== sinir %d dk/saat" % b)
    for a, f in K.items():
        e = esik(f, b); R = {}
        for d in DEV + YENI:
            U = {v: s >= e for v, s in f(d).items()}; R[d] = kendi_f1(d, U)
            if b == 10: B[(a, d)] = sayim(d, U)
        print("%-4s esik %.3f  gelistirme %.3f  uc saha %.3f | " % (a, e, np.mean([R[d][0] for d in DEV]), np.mean([R[d][0] for d in YENI])) + "  ".join("%s %.3f %d/%d" % (d[:4], *R[d]) for d in R) + " | uc sahada yakalanan %d" % sum(R[d][1] for d in YENI))
rng = np.random.RandomState(0)
for G, ad in ((DEV, "gelistirme"), (YENI, "uc saha")):
    for x, y in (("T1", "T0"), ("T1", "T1k"), ("T0", "C"), ("T0", "R0A")):
        f = []
        pk = {d: rng.randint(0, len(B[(x, d)]), (2000, len(B[(x, d)]))) for d in G}
        for i in range(2000): f.append(np.mean([TT.olc(B[(x, d)][pk[d][i]].sum(0))[0] - TT.olc(B[(y, d)][pk[d][i]].sum(0))[0] for d in G]))
        n = np.mean([TT.olc(B[(x, d)].sum(0))[0] - TT.olc(B[(y, d)].sum(0))[0] for d in G]); print("%s %s-%s %+.3f [%+.3f; %+.3f]" % ((ad, x, y, n) + tuple(np.nanpercentile(f, [2.5, 97.5]))))
