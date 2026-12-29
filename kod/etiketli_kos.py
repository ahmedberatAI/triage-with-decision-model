# -*- coding: utf-8 -*-
"""Etiketli kollar: D (yalniz algilayici guveni), R (ayarli kurallar), M (33 ozellikli kucuk ag), M10 (egitim videolarinin %10'u).

python3 etiketli_kos.py --dataset shanghaitech --kip capraz   -> 5 kat; her videonun skoru o videoyu gormemis ayardan gelir
python3 etiketli_kos.py --dataset shanghaitech --kip bolme    -> raporun 50/20/30 bolmesi; ayar egitim+dogrulamada
python3 etiketli_kos.py --dataset shanghaitech --kip sahne    -> her sahne, yalnizca diger 12 sahnede ayarlanmis kolla puanlanir
python3 etiketli_kos.py --dataset avenue --kip aktarim        -> butun ShanghaiTech'te ayarlanir, Avenue'da degistirilmeden kullanilir (H2)
Cikti: sonuclar/etiketsiz/<veri>_<kol>_<kip>.npz (S0/R0/C ile ayni bicim; uyari esigi 0.5).
Butun etiketli kollar, sonucun olculdugu bilesik olay F1'ine gore ve yalnizca egitim videolarinda ayarlanir: D ve R esikleri
koordinat aramasiyla (olay_ayari), M'nin uyari esigi ve yumusatmasi izgara aramasiyla (esik 0.5'e olceklenir).
--hedef vk: ayni kollar, H1'in grubu (varlik + kinematik) icin ayrica ayarlanir; dosya adi "_vk" ile biter.
"""
import argparse
import copy
import glob
import itertools
import multiprocessing as mp
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # kucuk matrisler: surec basina tek is parcacigi daha hizli
import numpy as np  # noqa: E402

import common as C
import etiketsiz_deger as D
import features as F
import izin as IZ
import labels as LB
import mlp_np as M
import rules as R
import run_offline as RO

KOK = os.path.join(C.SONUC, "etiketsiz")
VARLIK = {"bicycle", "car", "motorcycle", "skateboarding"}
KINEMATIK = {"running", "loitering"}


def _ozellik(a):
    p, fps = a
    fr = F.load_jsonl(p)
    n = max(int(d["f"]) for d in fr) + 1
    return os.path.splitext(os.path.basename(p))[0], F.compute_features(F.frames_dense(fr, n, fps), fps=fps)


def ozellikler(ds, jobs):
    fps = C.get_dataset_cfg(ds)["fps"]
    with mp.Pool(jobs) as pool:
        return dict(pool.map(_ozellik, [(p, fps) for p in sorted(glob.glob(os.path.join(C.SONUC, "dumps", ds, "*.jsonl")))])), fps


def yukle(ds, jobs):
    X, fps = ozellikler(ds, jobs)
    L = {v: LB.load_labels(ds, v) for v in X}
    for v in X:
        assert len(X[v]) == len(L[v]["anom"]), v
    return X, L, fps


def birles(X, L, V):
    return (np.concatenate([X[v] for v in V]), np.concatenate([L[v]["anom"] for v in V]),
            np.concatenate([L[v]["cats"] for v in V]), np.concatenate([[v] * len(X[v]) for v in V]))


def olcekle(s, tau):
    tau = min(max(float(tau), 1e-6), 1 - 1e-6)
    return np.where(s >= tau, 0.5 + 0.5 * (s - tau) / (1 - tau), 0.4999 * s / tau).astype(np.float32)


class OlayF1(object):
    """Bilesik olay F1'inin hizli hesabi (ayar aramasi icin). Tanim etiketsiz_deger.sayim ile aynidir.
    yg: puanlanan olaylar (hepsi ya da varlik+kinematik), ya: herhangi bir anormallik."""

    def __init__(self, yg, ya, vv, fps):
        o, q = D.pay(fps)
        ilk = np.r_[C.segment_starts(vv), len(ya)]
        self.yg, self.dis, self.b, self.e = np.asarray(yg) > 0, np.ones(len(ya), bool), [], []
        for x0, x1 in zip(ilk[:-1], ilk[1:]):
            for b, e in C.runs(np.asarray(ya[x0:x1]) > 0):
                self.dis[max(x0 + b - o, x0):min(x0 + e + 1 + q, x1)] = False
            for b, e in C.runs(self.yg[x0:x1]):
                self.b.append(max(x0 + b - o, x0))
                self.e.append(min(x0 + e + 1 + q, x1))
        self.b, self.e = np.array(self.b, int), np.array(self.e, int)

    def __call__(self, uyari):
        tp, fp = np.count_nonzero(uyari & self.yg), np.count_nonzero(uyari & self.dis)
        if not len(self.b) or not tp:
            return 0.0
        cs = np.concatenate([[0], np.cumsum(uyari)])
        r, k = float((cs[self.e] > cs[self.b]).mean()), tp / float(tp + fp)
        return 2 * r * k / (r + k)


def hedef_olay(ya, yc, cats, hedef):
    """'hepsi': butun olaylar; 'vk': yalnizca varlik ve kinematik turleri (H1'in grubu)"""
    return ya if hedef == "hepsi" else yc[:, [k for k, c in enumerate(cats) if c in VARLIK | KINEMATIK]].max(1)


def olay_ayari(x, ya, yc, vv, p, cats, fps, hedef="hepsi", turler=None, n_grid=tuple(R.N_GRID)):
    """Kural esiklerini, sureyi ve acik/kapali secimini egitim videolarindaki olay F1'ine gore iyilestirir.
    Tek tek degistirme yerel cozume takilabildigi icin iki baslangic denenir: verilen ayar ve butun kurallarin kapali hali."""
    kapali = {"cats": {c: dict(p["cats"].get(c) or {"th": {}, "n": 1}, enabled=False) for c in cats}}
    turler = set(turler or cats) & (set(cats) if hedef == "hepsi" else VARLIK | KINEMATIK)
    if hedef != "hepsi":  # grup puaninda yalnizca grubun turleri uyari verir
        p = {"cats": {c: p["cats"][c] if c in turler else kapali["cats"][c] for c in cats}}
    of = OlayF1(hedef_olay(ya, yc, cats, hedef), ya, vv, fps)
    aday = [_ara(x, ya, yc, vv, copy.deepcopy(q), cats, of, turler, n_grid) for q in (p, kapali)]
    return max(aday, key=lambda z: z[1])


def _ara(x, ya, yc, vv, p, cats, of, turler, n_grid):
    st, fi = C.segment_starts(vv), {n: i for i, n in enumerate(F.FEATURE_NAMES)}
    X64 = x.astype(np.float64)

    def rl(c, th):
        return R.run_length(R._eval_conds(R.RULE_DEFS[c], {"th": th}, lambda f: X64[:, fi[f]])[0], st)

    acik = lambda q: q is not None and q.get("enabled", True)  # noqa: E731
    A = {c: (rl(c, p["cats"][c]["th"]) >= max(int(p["cats"][c]["n"]), 1)) if c in R.RULE_DEFS and acik(p["cats"].get(c))
         else np.zeros(len(ya), bool) for c in cats}
    en = of(np.any(list(A.values()), 0))
    for _ in range(4):
        once = en
        for k, c in enumerate(cats):
            if c not in R.RULE_DEFS or c not in turler:
                continue
            rd, diger = R.RULE_DEFS[c], np.any([A[d] for d in cats if d != c], 0)
            f = of(diger)
            if f > en + 1e-9:
                en, A[c] = f, np.zeros(len(ya), bool)
                p["cats"][c] = dict(p["cats"][c], enabled=False)
            G = [R._cands(X64[:, fi[ft]], yc[:, k] > 0, ya == 0, op, ft, rd["th"][pn]) for ft, op, pn in rd["conds"]]
            for kom in itertools.product(*G):
                th = {rd["conds"][j][2]: kom[j] for j in range(len(kom))}
                r = rl(c, th)
                for n in n_grid:
                    f = of(diger | (r >= n))
                    if f > en + 1e-9:
                        en, A[c] = f, r >= n
                        p["cats"][c] = {"enabled": True, "th": th, "n": n}
        if en <= once + 1e-9:
            break
    return p, en


def kural_uygula(p, X, V, cats):
    return {v: R.rule_scores(X[v], F.FEATURE_NAMES, p, cats, np.array([v] * len(X[v]))) for v in V}


def ayar_D(X, L, tr, cats, fps, hedef="hepsi"):
    x, ya, yc, vv = birles(X, L, tr)
    st, p = C.segment_starts(vv), {"cats": {c: {"enabled": False, "th": {}, "n": 1} for c in cats}}
    for k, c in enumerate(cats):
        pos = yc[:, k] > 0
        if c not in VARLIK or not pos.any():
            continue
        ad = R.RULE_DEFS[c]["conds"][0][0]
        v = x[:, F.fidx(ad)].astype(float)
        best = max(((R._f1(v >= t, pos, ya == 0), t) for t in R._cands(v, pos, ya == 0, ">=", ad, R.RULE_DEFS[c]["th"]["conf"])))
        p["cats"][c] = {"enabled": True, "th": {"conf": best[1]}, "n": 1}
    return olay_ayari(x, ya, yc, vv, p, cats, fps, hedef, turler=VARLIK, n_grid=(1,))[0]


def ayar_R(X, L, tr, cats, fps, hedef="hepsi"):
    x, ya, yc, vv = birles(X, L, tr)
    p = R.tune(x, ya, yc, vv, F.FEATURE_NAMES, cats, verbose=False)
    return olay_ayari(x, ya, yc, vv, p, cats, fps, hedef)[0]


def _uyari(P, ema, v):
    if ema:
        P = C.ema_per_video(P, np.array([v] * len(P)), ema)
    S, a = P[:, 1:].copy(), 1.0 - P[:, 0]
    S[np.arange(len(S)), S.argmax(1)] = a
    return S


def ayar_M(X, L, tr, cats, fps, hedef="hepsi", oran=1.0, seed=0):
    """-> (ag, EMA, uyari esigi)"""
    rng = np.random.RandomState(seed)
    an, no = [[v for v in tr if (L[v]["anom"].max() > 0) == b] for b in (True, False)]
    ic, dg = [], []
    for g in (an, no):  # normal ve olayli videolar ayri ayri %80/%20 (ve gerekiyorsa %oran) bolunur
        g = list(g)
        rng.shuffle(g)
        g = g[:max(int(round(len(g) * oran)), 2)] if g else g
        n = max(int(round(len(g) * 0.2)), 1) if len(g) > 1 else 0
        dg += g[:n]
        ic += g[n:]
    x, ya, yc, vv = birles(X, L, ic)
    xv, yav, ycv, vvv = birles(X, L, dg)
    nr = F.Normalizer()
    nr.fit(x)
    Y, m = M.make_targets(ya, yc)
    Yv, mv = M.make_targets(yav, ycv)
    net = M.train(nr.transform(x), Y, m, nr.transform(xv), Yv, mv, seed=seed, feature_names=F.FEATURE_NAMES,
                  class_names=["normal"] + list(cats), normalizer=nr, verbose=False)
    M.fit_temperature(net, nr.transform(xv), Yv, mv)
    P = {v: net.forward(X[v]) for v in ic + dg}
    en = (-1.0, None, 0.5)
    V = ic + dg
    _, yaV, ycV, vvV = birles(X, L, V)
    of = OlayF1(hedef_olay(yaV, ycV, cats, hedef), yaV, vvV, fps)
    kh = list(range(len(cats))) if hedef == "hepsi" else [k for k, c in enumerate(cats) if c in VARLIK | KINEMATIK]
    for ema in (None, 0.3, 0.1):
        a = np.concatenate([_uyari(P[v], ema, v)[:, kh].max(1) for v in V])
        for t in np.unique(np.percentile(a, np.linspace(40, 99.5, 40))):
            f = of(a >= t)
            if f > en[0]:
                en = (f, ema, float(t))
    return net, en[1], en[2]


def kol_M(X, L, tr, hepsi, cats, fps, hedef="hepsi", oran=1.0):
    net, ema, tau = ayar_M(X, L, tr, cats, fps, hedef, oran)
    return {v: olcekle(_uyari(net.forward(X[v]), ema, v), tau) for v in hepsi}


KOLLAR = {"D": lambda X, L, tr, te, cats, fps, h: kural_uygula(ayar_D(X, L, tr, cats, fps, h), X, te, cats),
          "R": lambda X, L, tr, te, cats, fps, h: kural_uygula(ayar_R(X, L, tr, cats, fps, h), X, te, cats),
          "M": kol_M, "M10": lambda *a: kol_M(*a, oran=0.1)}


def aktarim(kaynak, hedef, jobs, amac="hepsi"):
    """H2: kaynakta (butun videolar, etiketli) ayarlanan kollar hedefte degistirilmeden kullanilir; hedefin etiketi okunmaz.
    R: hedefe ozgu turlerde varsayilan esik; Rortak: yalnizca iki sahada da bulunan turler (hedefe ozgu turlerde sessiz)."""
    X, L, fps = yukle(kaynak, jobs)
    Xh, _ = ozellikler(hedef, jobs)
    ck, ch, V = C.get_dataset_cfg(kaynak)["cats"], C.get_dataset_cfg(hedef)["cats"], sorted(X)
    vars_, sessiz = R.default_params(ch)["cats"], {"enabled": False, "th": {}, "n": 1}
    pD, pR = ayar_D(X, L, V, ck, fps, amac), ayar_R(X, L, V, ck, fps, amac)
    net, ema, tau = ayar_M(X, L, V, ck, fps, amac)
    tasi = lambda p, yeni: {"cats": {c: p["cats"][c] if c in ck else (vars_[c] if yeni else sessiz) for c in ch}}  # noqa: E731
    out = {"D": kural_uygula(tasi(pD, False), Xh, Xh, ch), "R": kural_uygula(tasi(pR, True), Xh, Xh, ch),
           "Rortak": kural_uygula(tasi(pR, False), Xh, Xh, ch), "M": {}}
    ortak = [(i, ck.index(c)) for i, c in enumerate(ch) if c in ck]
    for v in Xh:
        P = net.forward(Xh[v])
        P = C.ema_per_video(P, np.array([v] * len(P)), ema) if ema else P
        S = np.zeros((len(P), len(ch)), np.float32)
        for i, k in ortak:
            S[:, i] = P[:, 1 + k]
        S[np.arange(len(S)), S.argmax(1)] = 1.0 - P[:, 0]  # genel "olagandisi" skoru, en olasi ortak ture yazilir
        out["M"][v] = olcekle(S, tau)
    if "dog" in ch:  # ozellikler arasinda kopek yok; R'de R0'in varsayilan kurali kullanilir, digerleri sessiz
        with np.load(os.path.join(KOK, hedef + "_R0.npz")) as z:
            for v in out["R"]:
                out["R"][v][:, ch.index("dog")] = z[v][:, ch.index("dog")]
    for k, S in out.items():
        S = {v: IZ.skor(hedef, v, s) for v, s in S.items()}
        np.savez_compressed(os.path.join(KOK, "%s_%s_aktarim%s.npz" % (hedef, k, "" if amac == "hepsi" else "_vk")), **S)
    C.save_json(os.path.join(KOK, "%s_aktarim_ayar%s.json" % (hedef, "" if amac == "hepsi" else "_vk")), {"kaynak": kaynak, "D": pD, "R": pR, "M_ema": ema, "M_tau": tau})
    print("aktarim", kaynak, "->", hedef, {k: len(S) for k, S in out.items()}, flush=True)


def _is(a):
    ad, tr, te = a
    X, L, cats, fps, h = _G
    return ad, KOLLAR[ad](X, L, tr, te, cats, fps, h)


def main():
    global _G
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="shanghaitech")
    ap.add_argument("--kip", choices=["capraz", "bolme", "sahne", "aktarim"], required=True)
    ap.add_argument("--kaynak", default="shanghaitech")
    ap.add_argument("--kat", type=int, default=5)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--kollar", nargs="+", default=list(KOLLAR))
    ap.add_argument("--hedef", choices=["hepsi", "vk"], default="hepsi", help="ayarin eniyiledigi olaylar: hepsi ya da varlik+kinematik (H1)")
    a = ap.parse_args()
    if a.kip == "aktarim":
        return aktarim(a.kaynak, a.dataset, a.jobs, a.hedef)
    X, L, fps = yukle(a.dataset, a.jobs)
    cats = C.get_dataset_cfg(a.dataset)["cats"]
    _G = (X, L, cats, fps, a.hedef)
    sp = RO.make_splits({v: L[v]["cats"].sum(0) for v in L}, cats, seed=0)
    if a.kip == "bolme":
        C.save_json(os.path.join(KOK, "%s_bolme.json" % a.dataset), sp)
        plan = [(sp["train"] + sp["val"], sp["test"])]
    elif a.kip == "sahne":
        V, sahne = sorted(X), lambda v: v.split("_")[0]
        plan = [([v for v in V if sahne(v) != g], [v for v in V if sahne(v) == g]) for g in sorted({sahne(v) for v in V})]
    else:
        rng, kat = np.random.RandomState(0), {}
        i = 0
        for g in sorted(set(sp["signature"].values())):
            V = sorted(v for v, s in sp["signature"].items() if s == g)
            rng.shuffle(V)
            for v in V:
                kat[v] = i % a.kat
                i += 1
        plan = [([v for v in sorted(kat) if kat[v] != k], [v for v in sorted(kat) if kat[v] == k]) for k in range(a.kat)]
    with mp.Pool(a.jobs) as pool:
        R_ = pool.map(_is, [(k, tr, te) for k in a.kollar for tr, te in plan], chunksize=1)
    for k in a.kollar:
        S = {}
        for ad, s in R_:
            if ad == k:
                S.update(s)
        np.savez_compressed(os.path.join(KOK, "%s_%s_%s%s.npz" % (a.dataset, k, a.kip, "" if a.hedef == "hepsi" else "_vk")), **S)
        print(k, a.kip, "video", len(S), flush=True)


if __name__ == "__main__":
    main()
