# -*- coding: utf-8 -*-
"""IITB-Corridor: butun kollarin puanlari. ETIKET OKUNMAZ.  python kollar.py kural | model | birlestir
Kok: PROJE_ROOT=~/proje_iitb. 'iitb' test, 'iitb_normal' egitim (olaysiz) videolari."""
import glob, json, multiprocessing as mp, os, sys
sys.path[:0] = [os.path.expanduser("~/proje_iitb/kod"), os.path.expanduser("~/proje_iitb/deney")]
os.environ["OZET_SURUM"] = "0"
import numpy as np
import common as C, features as F, rules as R, kurallar_c as KC
ES, PC, DU = (os.path.join(C.SONUC, x) for x in ("etiketsiz", "pc", "dumps")); CF = C.get_dataset_cfg("iitb"); FPS, CATS = CF["fps"], list(CF["cats"])
KUME = [k for k in ("iitb", "iitb_normal") if glob.glob(os.path.join(DU, k, "*.jsonl"))]
def bir(p):
    fr = F.load_jsonl(p); n = max(int(d["f"]) for d in fr) + 1; fr = F.frames_dense(fr, n, FPS); X = F.compute_features(fr, fps=FPS); v = np.array(["v"] * n); k = C.load_json(os.path.join(C.KOD, "kurallar", "c_iitb.json"))
    return os.path.splitext(os.path.basename(p))[0], X, np.asarray(R.rule_scores(X, F.FEATURE_NAMES, R.default_params(CATS), CATS, v), np.float32), KC.skorla(k, CATS, X, KC.sinif_guvenleri(fr), v, FPS)
def kural():
    X = {}
    for k in KUME:
        with mp.Pool(14) as q: L = q.map(bir, sorted(glob.glob(os.path.join(DU, k, "*.jsonl"))), chunksize=1)
        np.savez_compressed(os.path.join(ES, k + "_R0.npz"), **{v: r for v, _, r, _ in L}); np.savez_compressed(os.path.join(ES, k + "_C.npz"), **{v: c for v, _, _, c in L}); X[k] = {v: x for v, x, _, _ in L}
        print(k, "video", len(L), "dk %.1f" % (sum(len(x) for x in X[k].values()) / FPS / 60), "R0 uyarida %.1f dk/saat" % (60 * np.mean(np.concatenate([r.max(1) for _, _, r, _ in L]) >= .5)))
    if "iitb_normal" in X:  # R0A: yaygin_rakipler.kural ile ayni adimlar
        par, kat = R.default_params(CATS), {c: 1.0 for c in CATS}; pu = lambda k: {v: R.rule_scores(x, F.FEATURE_NAMES, par, CATS, np.array(["v"] * len(x))) for v, x in X[k].items()}
        for tur in range(200):
            U = np.concatenate(list(pu("iitb_normal").values())) >= .5; top = 60 * U.any(1).mean()
            if top <= 10: break
            c = CATS[int(np.argmax([(U[:, j] & (U.sum(1) == 1)).mean() + 1e-3 * U[:, j].mean() for j in range(len(CATS))]))]; kat[c] = round(kat[c] + .1, 1)
            for f, op, ad in R.RULE_DEFS[c]["conds"]:
                t = R.RULE_DEFS[c]["th"][ad]; par["cats"][c]["th"][ad] = (min(t * kat[c], .95) if f.startswith("conf") else t * kat[c]) if op == ">=" else t / kat[c]
        for k in X: np.savez_compressed(os.path.join(PC, k + "_R0A.npz"), **{v: np.asarray(s, np.float32) for v, s in pu(k).items()})
        print("R0A: egitim kaydinda %.1f dk/saat, sikilan %s" % (top, {c: m for c, m in kat.items() if m > 1}))
def birlestir():
    import nadirlik as ND, kural_bilen_pc_kos as KB, esik_etiketsiz as EE
    DEV = ND.DEV; tur = ND.tur; N = {d: KB.r0(d + "_normal") for d in DEV}
    TB = {t: ND.tablo([np.concatenate([s[:, tur(d).index(t)] for s in N[d].values()]) for d in DEV if t in tur(d)]) for t in sorted({t for d in DEV for t in tur(d)})}
    QM = ND.tablo([np.concatenate(list(ND.model_puani("T1", d + "_normal").values())) for d in DEV]); print("tablosu olmayan turler", [t for t in CATS if t not in TB])
    for k in KUME:
        M, O, r, c = KB.kol_oku(k, "S30=S30", {v: len(s) for v, s in KB.r0(k).items()}, FPS)[1], {x: {} for x in ("T0", "T1", "S30e", "Ce", "R0")}, KB.r0(k), np.load(os.path.join(ES, k + "_C.npz"))
        for v, s in r.items():
            Q = np.stack([-np.log(TB[t](s[:, j])) if t in TB else np.zeros(len(s)) for j, t in enumerate(CATS)], 1); m = M[v].max(1); qm = -np.log(QM(m)); z = Q.max(1)
            for ad, y, e in (("T0", z, 3.007), ("T1", z + qm, 4.44)):
                j = Q.argmax(1); a = M[v].argmax(1); yok = np.array([CATS[i] not in TB for i in a]) & (m > 0); j = np.where(yok & (ad == "T1"), a, j); S = np.zeros(Q.shape, np.float32); S[np.arange(len(j)), j] = 1 / (1 + np.exp(-(y - e))) ; S[np.arange(len(j)), j] = np.where(y >= e, np.maximum(S[np.arange(len(j)), j], .5), np.minimum(S[np.arange(len(j)), j], .4999)); O[ad][v] = S
            O["S30e"][v] = EE.kaydir(M[v], .6).astype(np.float32); O["Ce"][v] = EE.kaydir(c[v], .39).astype(np.float32); O["R0"][v] = s
        for ad, d in O.items(): np.savez_compressed(os.path.join(ES if ad == "R0" else PC, k + "_" + ad + ".npz"), **d); print(k, ad, "uyarida %.1f dk/saat" % (60 * np.mean(np.concatenate([x.max(1) for x in d.values()]) >= .5)))
if __name__ == "__main__": {"kural": kural, "birlestir": birlestir}[sys.argv[1]]()
