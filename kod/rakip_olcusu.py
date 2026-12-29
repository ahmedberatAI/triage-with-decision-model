# Rakiplerin kendi olculeri, bizim kollarla: (1) AnyAnomaly: C-ShT / C-Ave tur basina micro AUC, turlerin duz ortalamasi. (2) AnomalyRuler: ShanghaiTech kare duzeyinde dogruluk / kesinlik / yakalama. (3) gecikmenin AUC'ye etkisi.
import os, sys, json, numpy as np
sys.path.insert(0, "/home/omen/proje/kod"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, esit_butce as EB, labels as LB, sc_kol as SC
from karma import lo
def auc(y, s):
    o = np.argsort(s, kind="stable"); s2 = s[o]; r = np.empty(len(s)); i = np.r_[0, np.flatnonzero(np.diff(s2)) + 1, len(s)]
    for a, b in zip(i[:-1], i[1:]): r[o[a:b]] = (a + b - 1) / 2.0
    p = y.sum(); return (r[y].sum() - p * (p - 1) / 2.0) / (p * (len(y) - p))
def yum(x, sg):
    k = int(3 * sg) | 1; g = np.exp(-0.5 * (np.arange(-k, k + 1) / sg) ** 2); g /= g.sum(); return np.convolve(np.pad(x, k, mode="edge"), g, "valid")
def pencere(ds, kol, fps, gec, KT):  # ham P(tur), karar gec ms sonra gecerli
    G = {}
    for l in open(os.path.join(C.SONUC, "pc", "%s_%s.jsonl" % (ds, kol))):
        d = json.loads(l)
        if "vid" in d: G.setdefault(d["vid"], [d["T"], []])[1].append((d["f"], d["lg"]))
    O = {}
    for v, (T, L) in G.items():
        S = np.zeros((T, KT))
        for f, lg in sorted(L, key=lambda x: x[0]):
            if lg is None: p = np.r_[1.0, np.zeros(KT)]  # izlenen kimse yok: model cagrilmadi
            else: p = np.exp(np.array(lg) - max(lg)); p /= p.sum()
            S[min(f + int(round(gec * fps / 1000.0)), T):] = p[1:]
        O[v] = S
    return O
EYLEM = {"shanghaitech": ["skateboarding", "throwing", "running", "loitering", "jumping", "falling", "fighting"], "avenue": ["throwing", "running", "dancing"]}
for ds in ("shanghaitech", "avenue"):
    fps = C.get_dataset_cfg(ds)["fps"]; cats = list(C.get_dataset_cfg(ds)["cats"]); A = EB.yukle(ds, ds, [], ek_kol=["Msd=Msd", "SC4=SC4", "S4=S4"]); L = {v: LB.load_labels(ds, v) for v in A["C"]}
    if ds == "shanghaitech": print("etiket alanlari", {k: np.asarray(x).shape for k, x in L[sorted(L)[0]].items() if hasattr(x, "__len__") and not isinstance(x, (str, list))})
    yk = next(k for k in L[sorted(L)[0]] if np.asarray(L[sorted(L)[0]][k]).ndim == 2); V = sorted(L); Yt = {v: np.asarray(L[v][yk]) > 0 for v in V}
    if Yt[V[0]].shape[1] != len(cats): Yt = {v: y.T for v, y in Yt.items()}
    KOL = {"R0": A["R0"], "C": A["C"], "S0": A["S0"], "Msd": A["Msd"]}
    for k in ("S30", "S4k400"):
        try: KOL[k + " P(tur)"] = pencere(ds, k, fps, 1098, len(cats))
        except FileNotFoundError: pass
    b = lambda a, m: {v: 1 / (1 + np.exp(-0.5 * (lo(a[v][:min(len(a[v]), len(m[v]))]) + lo(m[v][:min(len(a[v]), len(m[v]))])))) if v in m else a[v] for v in a}
    KOL["C + S0"] = b(A["C"], A["S0"]); KOL["C + S4"] = b(A["C"], KOL["S4k400 P(tur)"])
    print("\n%s: AnyAnomaly olcusu (tur basina micro AUC, 0,5 s yumusatma) | %s" % (ds, " ".join(cats)))
    for ad, S in KOL.items():
        r = []
        for j in range(len(cats)):
            y, s = [], []
            for v in V:
                n = min(len(Yt[v]), len(S[v])) if v in S else len(Yt[v]); y.append(Yt[v][:n, j]); s.append(yum(np.asarray(S[v][:n, j], float), 0.5 * fps) if v in S else np.zeros(n))
            r.append(100 * auc(np.concatenate(y), np.concatenate(s)))
        e = [x for x, c in zip(r, cats) if c in EYLEM[ds]]; g = [x for x, c in zip(r, cats) if c not in EYLEM[ds]]
        print("%-14s genel %.1f  eylem %.1f  gorunum %.1f | %s" % (ad, np.mean(r), np.mean(e), np.mean(g), " ".join("%.0f" % x for x in r)))
    an = {v: np.asarray(L[v]["anom"]) > 0 for v in V}
    if ds == "shanghaitech":
        print("\nAnomalyRuler olcusu (kare duzeyi): dogruluk / kesinlik / yakalama / F1")
        for ad, S, t in (("R0 0,5", A["R0"], .5), ("C 0,5", A["C"], .5), ("C 0,39", A["C"], .39), ("S4 (kendi esigi)", A["S4"], .5), ("SC4 0,42", A["SC4"], .42), ("Msd 0,5", A["Msd"], .5)):
            y = np.concatenate([an[v][:min(len(an[v]), len(S[v]))] for v in V]); u = np.concatenate([S[v].max(1)[:min(len(an[v]), len(S[v]))] >= t for v in V]); k, r = (y & u).sum() / max(u.sum(), 1), (y & u).sum() / y.sum()
            print("%-18s %.1f / %.1f / %.1f / %.1f" % (ad, 100 * (y == u).mean(), 100 * k, 100 * r, 200 * k * r / (k + r)))
    for g in (1098, 0):
        B = EB.yukle(ds, ds, [], gecikme_ms=g, ek_kol=["S4=S4"]); r = []
        for S in (B["S4"], {v: SC.birlestir(A["C"][v], B["S4"][v]) for v in V}):
            y = np.concatenate([an[v][:min(len(an[v]), len(S[v]))] for v in V]); r.append(100 * auc(y, np.concatenate([yum(np.asarray(S[v], float).max(1)[:min(len(an[v]), len(S[v]))], 0.5 * fps) for v in V])))
        print("%s gecikme %d ms: S4 AUC %.1f, C + S4 AUC %.1f" % (ds, g, *r))
