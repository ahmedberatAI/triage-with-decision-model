# -*- coding: utf-8 -*-
"""C1 ve C2 (KAYIT.md). Etiket okur."""
import json, os, numpy as np
import kural_bilen_pc_kos as KB, nadirlik as ND, temiz_test as TT
import etiketsiz_deger as D0
from kural_bilen_pc_kos import r0, kol_oku, C, S1, SON
DEV = ("shanghaitech", "avenue"); tur, fps = ND.tur, ND.fps; E = 4.435; rng = np.random.RandomState(0)
N = {d: r0(d + "_normal") for d in DEV}; TB = {t: ND.tablo([np.concatenate([s[:, tur(d).index(t)] for s in N[d].values()]) for d in DEV if t in tur(d)]) for t in sorted({t for d in DEV for t in tur(d)})}
QM = ND.tablo([np.concatenate(list(ND.model_puani("T1", d + "_normal").values())) for d in DEV])
T = lambda k: {v: len(s) for v, s in r0(k).items()}
qk = lambda k, s, cikar=(): np.max([-np.log(TB[t](s[:, j])) if t in TB and t not in cikar else np.zeros(len(s)) for j, t in enumerate(tur(k))], 0)
TEK = ("bicycle", "car", "motorcycle", "skateboarding", "hand_truck"); out = {"C1": {}, "C2": {}}
for ds in ("shanghaitech", "ucsd"):
    ET = TT.etiket(ds, T(ds)); ct = tur(ds)
    for ad in ("K1", "K1tr"):
        def uy(k):
            M = kol_oku(k, "x=" + ad, T(k), fps(k))[1]; o = {}
            for v, s in r0(k).items():
                m = M[v]; p = qk(k, s, TEK) + -np.log(QM(m.max(1))); o[v] = (p >= E) & (m.argmax(1) == m.shape[1] - 1)
            return o
        U, UN = uy(ds), uy(ds + "_normal")
        B = np.concatenate([TT.bolum_sayim(ET[v]["cats"][:, [ct.index(x) for x in TEK]].max(1) if ds == "shanghaitech" else ET[v]["anom"], ET[v]["anom"], U[v], fps(ds), ET[v].get("belirsiz")) for v in sorted(ET)])
        P = rng.randint(0, len(B), (2000, len(B))); m = TT.olc(B.sum(0)); b = [TT.olc(x)[0] for x in B[P].sum(1)]
        r = {"yakalanan": int(B[:, 1].sum()), "olay": int(B[:, 0].sum()), "f1": [float(m[0])] + [float(x) for x in np.percentile(b, [2.5, 97.5])], "olaysiz": 60 * float(np.concatenate(list(UN.values())).mean())}
        out["C1"]["%s/%s" % (ds, ad)] = r; print("C1", ds, ad, r)
def modelsiz(k, j):
    """S30 kararlarindan j secenegi silinmis model puani"""
    y = os.path.join(SON, "%s_GECICI.jsonl" % k); n = len(tur(k))
    with open(y, "w") as f:
        f.write(json.dumps({"kol": "G", "turler": tur(k)}) + "\n")
        for l in open(os.path.join(S1.PC, k + "_S30.jsonl"), encoding="utf-8"):
            d = json.loads(l)
            if "vid" not in d: continue
            p = np.zeros(n)
            if d["lg"] is not None:
                g = np.array([d["lg"]], float); g[0, j + 1] = -99; p = S1.uyari(S1.olasilik(g))[0]
            f.write(json.dumps({"vid": d["vid"], "f": d["f"], "T": d["T"], "p": [float(x) for x in p], "ms": None, "lg": d["lg"]}) + "\n")
    M = kol_oku(k, "x=GECICI", T(k), fps(k))[1]; os.remove(y); return M
F = {k: [] for k in ("bilinmiyor", "cumleyle", "kuralla")}; BB = []
for ds in DEV:
    ET = TT.etiket(ds, T(ds)); R = r0(ds); M = ND.model_puani("T1", ds)
    for j, t in enumerate(tur(ds)):
        if sum(len(C.runs(ET[v]["cats"][:, j] > 0)) for v in ET) < 5: continue
        G = modelsiz(ds, j)
        X = {"bilinmiyor": lambda v: qk(ds, R[v], (t,)) - np.log(QM(G[v].max(1))), "cumleyle": lambda v: qk(ds, R[v], (t,)) - np.log(QM(M[v])), "kuralla": lambda v: qk(ds, R[v]) - np.log(QM(M[v]))}
        S = {k: np.concatenate([TT.bolum_sayim(ET[v]["anom"], ET[v]["anom"], f(v) >= E, fps(ds), ET[v].get("belirsiz")) for v in sorted(ET)]) for k, f in X.items()}
        P = np.random.RandomState(0).randint(0, len(S["kuralla"]), (2000, len(S["kuralla"]))); BB.append({k: np.array([TT.olc(x)[0] for x in c[P].sum(1)]) for k, c in S.items()})
        r = {k: float(TT.olc(c.sum(0))[0]) for k, c in S.items()}; out["C2"]["%s/%s" % (ds, t)] = r; [F[k].append(r[k]) for k in F]; print("C2", ds, t, {k: round(x, 3) for k, x in r.items()})
f = {k: float(np.mean(x)) for k, x in F.items()}; b = {k: np.mean([x[k] for x in BB], 0) for k in F}
g = lambda x, y: [f[x] - f[y]] + [float(q) for q in np.percentile(b[x] - b[y], [2.5, 97.5])]
out["C2_toplam"] = {"f1": f, "n": len(BB), "cumleyle-bilinmiyor": g("cumleyle", "bilinmiyor"), "cumleyle-kuralla": g("cumleyle", "kuralla")}; print(out["C2_toplam"]); json.dump(out, open(os.path.join(KB.BU, "cumle_t1.json"), "w"), indent=1)
