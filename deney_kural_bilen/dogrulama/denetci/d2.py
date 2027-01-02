# -*- coding: utf-8 -*-
"""Adim 2: q tablolari, T0, T1, R0; F1, aralik, esit yanlis uyari, duyarlilik. Kendi kodu; proje fonksiyonu kullanilmaz."""
import glob, json, os, collections
import numpy as np
H = os.path.expanduser("~/proje_iitb/sonuclar/"); ON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "onbellek", ""); ET = os.path.expanduser("~/proje/veri/iitb/kapali_test/")
BU = os.path.dirname(os.path.abspath(__file__)); RAP = json.load(open(BU + "/../sonuc.json")); RAP2 = json.load(open(BU + "/../ek2.json"))
TUR = {"shanghaitech": ["bicycle", "car", "motorcycle", "skateboarding", "hand_truck", "running", "loitering", "falling", "fighting", "throwing", "jumping"],
       "avenue": ["bicycle", "dancing", "running", "throwing", "too_close"], "iitb": ["bicycle", "running", "loitering", "fighting", "throwing", "left_bag"]}
FPS = {"shanghaitech": 24., "avenue": 25., "iitb": 25.}
kural = {k: {os.path.basename(p)[:-4].split("__")[1]: np.load(p) for p in sorted(glob.glob(ON + k + "__*.npy"))} for k in ("shanghaitech_normal", "avenue_normal", "iitb", "iitb_normal")}
def model(k):
    f = FPS[k.replace("_normal", "")]; ad, gec = int(round(1.5 * f)), int(round(1.098 * f)); o = {v: np.zeros(len(s)) for v, s in kural[k].items()}; L = collections.defaultdict(list)
    for i, l in enumerate(open(H + "pc/%s_S30.jsonl" % k)):
        d = json.loads(l)
        if i == 0: assert d["turler"] == TUR[k.replace("_normal", "")], d; continue
        if d["f"] % ad != ad - 1: continue
        if d["lg"] is None: u = 0.
        else: x = np.array(d["lg"]); x = np.exp(x - x.max()); u = 1 - x[0] / x.sum()
        L[d["vid"]].append((d["f"], u))
    assert set(L) <= set(o)
    for v, w in L.items():
        for a, u in sorted(w): o[v][a + gec:] = u
    return o
MOD = {k: model(k) for k in kural}
DEV = ("shanghaitech", "avenue")
def q(diziler):  # olaysiz kayitta en az bu kadar yuksek puan payi, sahalar esit agirlikta, taban 0,001
    A = [np.sort(np.asarray(a, float)) for a in diziler]
    return lambda x: np.maximum(sum((len(a) - np.searchsorted(a, x, "left")) / len(a) for a in A) / len(A), 1e-3)
QK = {t: q([np.concatenate([s[:, TUR[d].index(t)] for s in kural[d + "_normal"].values()]) for d in DEV if t in TUR[d]]) for t in set(TUR["shanghaitech"] + TUR["avenue"])}
QM = q([np.concatenate(list(MOD[d + "_normal"].values())) for d in DEV])
def nad(k):
    T = TUR[k.replace("_normal", "")]; a, b = {}, {}
    for v, s in kural[k].items():
        a[v] = np.max([-np.log(QK[t](s[:, j].astype(float))) for j, t in enumerate(T) if t in QK], 0); b[v] = a[v] - np.log(QM(MOD[k][v]))
    return a, b
N0, N1 = {}, {}
for k in kural: N0[k], N1[k] = nad(k)
dk = lambda d, e: 60 * np.mean(np.concatenate(list(d.values())) >= e)
print("esik denetimi, gelistirme olaysiz dk/saat (sht, ave): T0@3.007 %.2f %.2f | T1@4.44 %.2f %.2f | R0@.5 %.2f %.2f" % tuple(dk(x[d + "_normal"], e) for x, e in ((N0, 3.007), (N1, 4.44)) for d in DEV) .__add__(tuple(60 * np.mean(np.concatenate([s.max(1) for s in kural[d + "_normal"].values()]) >= .5) for d in DEV)) if False else "")
print("gelistirme olaysiz dk/saat  T0@3.007", [round(dk(N0[d + "_normal"], 3.007), 2) for d in DEV], "T1@4.44", [round(dk(N1[d + "_normal"], 4.44), 2) for d in DEV])
for ad, X, top in (("T0", N0, 0), ("T1", N1, 0)):
    A = [np.sort(np.concatenate(list(X[d + "_normal"].values()))) for d in DEV]; iz = np.arange(0, 14, .001); r = np.array([np.mean([60 * (len(a) - np.searchsorted(a, e)) / len(a) for a in A]) for e in iz]); print(" ", ad, "kendi hesabim: en kucuk esik (0,001 adim) %.3f" % iz[np.flatnonzero(r <= 10)[0]])
R0 = {k: {v: s.max(1).astype(float) for v, s in kural[k].items()} for k in kural}
ce = lambda k: {v: x for v, x in ((v, z[v].max(1).astype(float)) for z in [np.load(H + "pc/%s_Ce.npz" % k)] for v in z.files)}
s30 = lambda k: {v: x for v, x in ((v, z[v].max(1).astype(float)) for z in [np.load(H + "pc/%s_S30e.npz" % k)] for v in z.files)}
P = {"R0": {k: R0[k] for k in ("iitb", "iitb_normal")}, "T0": {k: N0[k] for k in ("iitb", "iitb_normal")}, "T1": {k: N1[k] for k in ("iitb", "iitb_normal")}, "Ce": {k: ce(k) for k in ("iitb", "iitb_normal")}, "S30e": {k: s30(k) for k in ("iitb", "iitb_normal")}}
E0 = {"R0": .5, "T0": 3.007, "T1": 4.44, "Ce": .5, "S30e": .5}
# kayitli npz ile kare kare karsilastirma
for a in ("R0", "T0", "T1"):
    for k in ("iitb", "iitb_normal"):
        z = np.load(H + ("etiketsiz" if a == "R0" else "pc") + "/%s_%s.npz" % (k, a)); print("kayitli karar ile farkli kare", a, k, sum(int(((z[v].max(1) >= .5) != (P[a][k][v] >= E0[a])).sum()) for v in z.files), "/", sum(len(z[v]) for v in z.files), "video", len(z.files), len(P[a][k]))
z1, z2 = np.load(H + "pc/iitb_R0A.npz"), np.load(H + "etiketsiz/iitb_R0.npz"); print("R0A == R0:", all(np.array_equal(z1[v], z2[v]) for v in z2.files))
# etiketler
es = json.load(open(ET + "esleme.json")); kok = lambda p: os.path.splitext(os.path.basename(p))[0]; TE = {kok(n): k for k, n in es["etiket"].items()}; assert len(TE) == 150
Y = {v: np.load(ET + TE[kok(n)] + ".npy").ravel() for v, n in es["video"].items()}; V = sorted(Y)
print("etiket degerleri", set(np.unique(np.concatenate(list(Y.values())))), "uzunluk farki", collections.Counter(len(Y[v]) - len(R0["iitb"][v]) for v in V), "video", len(V))
def kos(m): d = np.flatnonzero(np.diff(np.r_[0, np.asarray(m, int), 0])); return list(zip(d[::2], d[1::2]))  # [bas, son)
def say(U, kay=0, parca="dk", son="at"):
    """-> parca x [olay, yakalanan, ic s, dis s, normal s]"""
    out = []
    for v in V:
        u = U[v]; T = len(u); g = np.zeros(T, bool); y = Y[v] > 0; n = min(T, len(y))
        if kay == 0: g[:n] = y[:n]
        else: g[1:1 + n] = y[:T - 1]
        yok = np.zeros(T, bool)
        if kay == 0: yok[n:] = True
        else: yok[0] = True
        if son == "uzat" and kay == 0: g[n:] = g[n - 1]; yok[:] = False
        gen = np.zeros(T, bool); m = max(int(round(T / 1500.)), 1) if parca == "dk" else 1; b = np.minimum(np.arange(T) * m // T, m - 1); c = np.zeros((m, 5))
        for i, j in kos(g): a0, a1 = max(i - 12, 0), j + 50; gen[a0:a1] = True; c[b[i], 0] += 1; c[b[i], 1] += u[a0:a1].any()
        for k, x in ((2, u & g), (3, u & ~gen & ~yok), (4, ~gen & ~yok)): c[:, k] = np.bincount(b, x, m) / 25.
        out.append(c)
    return np.concatenate(out)
def olc(c):
    c = np.asarray(c, float); r = c[..., 1] / c[..., 0]; p = c[..., 2] / (c[..., 2] + c[..., 3]); return 2 * r * p / (r + p), r, p, 60 * c[..., 3] / c[..., 4]
U = {a: {v: P[a]["iitb"][v] >= E0[a] for v in V} for a in P}; U["HEP"] = {v: np.ones(len(R0["iitb"][v]), bool) for v in V}
B = {a: say(U[a]) for a in U}; n = len(B["T1"]); rs = np.random.default_rng(7); IX = rs.integers(0, n, (10000, n)); BT = {a: olc(B[a][IX].sum(1))[0] for a in B}
OUT = {"kol": {}, "fark": {}, "esit": {}}
print("bolum", n, "olay suresi ortanca %.1f s" % np.median([(j - i) / 25 for v in V for i, j in kos(Y[v] > 0)]))
for a in B:
    f, r, p, y = olc(B[a].sum(0)); nr = 60 * np.mean(np.concatenate([P[a]["iitb_normal"][v] for v in P[a]["iitb_normal"]]) >= E0[a]) if a in P else float("nan"); ci = np.percentile(BT[a], [2.5, 97.5]); k = RAP["kol"][a]
    OUT["kol"][a] = [f, *ci, int(B[a][:, 1].sum()), p, y, nr]; print("%-4s F1 %.4f [%.3f; %.3f] %d/%d zaman %.3f yanlis %.1f olaysiz %.2f | rapor %.4f [%.3f; %.3f] %d yanlis %.1f" % (a, f, *ci, B[a][:, 1].sum(), B[a][:, 0].sum(), p, y, nr, *k["f1"], k["yakalanan"], k["yanlis"]))
BV = {a: say(U[a], parca="video") for a in B}; IV = rs.integers(0, 150, (10000, 150)); BVT = {a: olc(BV[a][IV].sum(1))[0] for a in B}
for a, b in (("T1", "R0"), ("T1", "T0"), ("T0", "R0"), ("T1", "Ce"), ("Ce", "R0"), ("T1", "HEP"), ("T0", "HEP"), ("R0", "HEP"), ("S30e", "HEP")):
    d = olc(B[a].sum(0))[0] - olc(B[b].sum(0))[0]; c1, c2 = np.percentile(BT[a] - BT[b], [2.5, 97.5]), np.percentile(BVT[a] - BVT[b], [2.5, 97.5]); OUT["fark"][a + "-" + b] = [d, *c1]; print("%s-%s %+.4f [%+.3f; %+.3f] video basina [%+.3f; %+.3f] rapor %s" % (a, b, d, *c1, *c2, [round(x, 4) for x in RAP["fark"].get("%s-%s" % (a, b), RAP["fark"].get("%s-%sA" % (a, b), []))]))
# etiket uzunlugu duyarliligi
for ad, kw in (("sonda eksik kare (puan.py)", {}), ("etiket 1 kare saga", {"kay": 1}), ("son etiket uzatilir", {"son": "uzat"})): print("  ", ad, {a: "%.4f %d" % (olc(c.sum(0))[0], c[:, 1].sum()) for a in ("R0", "T0", "T1", "Ce") for c in [say(U[a], **kw)]})
# esit yanlis uyari: olaysiz iitb kaydinda en cok b dk/saat (gozlenen butun degerler uzerinden tam arama)
NS = {a: np.sort(np.concatenate(list(P[a]["iitb_normal"].values()))) for a in P}
def esik(a, b): u = np.unique(NS[a]); r = 60 * (len(NS[a]) - np.searchsorted(NS[a], u, "left")) / len(NS[a]); i = np.flatnonzero(r <= b)[0]; return u[i], r[i]
o8 = dk(P["R0"]["iitb_normal"], .5)
for b in (20, 15, 12.819, 12.301, 10, o8 + 1e-9, 5):
    s, C_ = [], {}
    for a in ("R0", "T0", "T1", "Ce", "S30e"):
        e, r = esik(a, b); C_[a] = say({v: P[a]["iitb"][v] >= e for v in V}); f = olc(C_[a].sum(0)); s.append("%s %.3f (%d, olaysiz %.1f, testte %.1f, e %.3f)" % (a, f[0], C_[a][:, 1].sum(), r, f[3], e)); OUT["esit"]["%.1f %s" % (b, a)] = [float(f[0]), int(C_[a][:, 1].sum()), float(r), float(f[3])]
    print("%.1f dk/saat | " % b + " | ".join(s)); X = {a: olc(C_[a][IX].sum(1))[0] for a in C_}
    print("      " + "  ".join("%s-%s %+.3f [%+.3f; %+.3f]" % (x, y, olc(C_[x].sum(0))[0] - olc(C_[y].sum(0))[0], *np.percentile(X[x] - X[y], [2.5, 97.5])) for x, y in (("T0", "R0"), ("T1", "R0"), ("T1", "T0"), ("T0", "Ce"), ("T1", "Ce"))))
# sans: uyari dizisi butun kume uzerinde kaydirilir
uz = np.cumsum([0] + [len(U["R0"][v]) for v in V])
for a in ("R0", "T0", "T1", "Ce", "S30e"):
    t = np.concatenate([U[a][v] for v in V]); w = []
    for _ in range(100): x = np.roll(t, rs.integers(1500, len(t) - 1500)); w.append(olc(say({v: x[uz[i]:uz[i + 1]] for i, v in enumerate(V)}).sum(0))[0])
    print("sans", a, "%.3f (gercek %.3f)" % (np.mean(w), OUT["kol"][a][0]), "uyarili kare payi testte %.2f" % t.mean())
exec(open(BU + "/d3.py").read())
json.dump(OUT, open(BU + "/denetim.json", "w"), indent=1, default=float)
