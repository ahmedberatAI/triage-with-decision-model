# -*- coding: utf-8 -*-
"""S1'in kucuk rakipleri: ayni sentetik pencerelerle egitilen kucuk aglar. Insan etiketi kullanilmaz.

  Ms : M ile ayni ag (33 ozellik -> 16 -> tur), her karede calisir. Yalnizca test sozlesmesinin turleri icin egitilir.
  Ms2: ayni buyuklukte ag, S1'in gordugu olcumlerle (ozet2.py) ve S1 ile ayni karar aninda.
  Ms2a: Ms2 ile ayni girdi ve ayni pencereler, ama karar agaci toplulugu (gradyan artirimli); kucuk modellerin en guclusu olarak.
python s1_kucuk.py egit --havuz havuz_ms.jsonl --out ~/proje/egitim/ms       -> her veri kumesi icin Ms ve Ms2 agirliklari
python s1_kucuk.py skor --ag ~/proje/egitim/ms --out ~/proje/sonuclar/pc     -> <kume>_Ms.npz, <kume>_Ms2.jsonl (s0_kos bicimi)
"""
import argparse
import glob
import json
import multiprocessing as mp
import os
import pickle

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

import common as C
import features as F
import izin as IZ
import mlp_np as M
import ozet as O
import ozet2 as Z
import sozlesme_uret as SU

TUR = {"bicycle": SU.BIS, "car": SU.ARA, "motorcycle": SU.MOT, "skateboarding": SU.KAY, "hand_truck": SU.ELA, "running": SU.KOS, "loitering": SU.bekleme, "falling": SU.DUS,
       "fighting": SU.KAV, "throwing": SU.FIR, "jumping": SU.ZIP, "dancing": SU.DAN, "too_close": SU.YAKIN, "left_bag": SU.BIRAK, "dog": SU.KOP}
KUME = {d: (d, d + "_normal") for d in ("shanghaitech", "avenue", "ucsd", "behave", "caviar", "nwpu")}
GELISTIRME = ["shanghaitech", "avenue"]


def hedefler(W, cats):
    """-> kullanilan pencereler, herhangi bir olay [N], turler [N, K]. Belirsiz pencere atilir; sozlesmede olmayan olay = olaysiz."""
    k, Y = [], []
    for i, w in enumerate(W):
        q = [TUR[c](w, w["o"]) for c in cats]
        if any(v is None for v in q) or any(0 < v < 1 for v in q):
            continue
        k.append(i), Y.append(q)
    Y = np.array(Y, float)
    return np.array(k), Y.max(1), Y


def _bir(a):
    X, Y, m, Xv, Yv, mv, cats, ad, s = a
    nr = F.Normalizer(names=ad)
    nr.fit(X)
    net = M.train(nr.transform(X), Y, m, nr.transform(Xv), Yv, mv, seed=s, feature_names=ad, class_names=["normal"] + cats, normalizer=nr, verbose=False)
    M.fit_temperature(net, nr.transform(Xv), Yv, mv)
    return net


def _agac(a):
    """Karar agaci toplulugu; pencerede birden cok olay varsa her olay icin bir satir"""
    from sklearn.ensemble import HistGradientBoostingClassifier as HG
    X, ya, yc, dg, cats = a
    sat = [(i, k + 1) for i in range(len(X)) for k in (np.flatnonzero(yc[i]) if ya[i] else [-1])]
    i, y = np.array([v[0] for v in sat]), np.array([v[1] for v in sat])
    e = ~dg[i]
    m = HG(learning_rate=0.06, max_iter=400, max_leaf_nodes=31, min_samples_leaf=30, l2_regularization=1.0, early_stopping=True, n_iter_no_change=15, random_state=0)
    m.fit(X[i][e], y[e], X_val=X[i][~e], y_val=y[~e])
    return m


def agac_olasilik(m, X, K_):
    P = np.zeros((len(X), K_ + 1))
    P[:, m.classes_.astype(int)] = m.predict_proba(X)
    return P


def egit(a):
    out = os.path.expanduser(a.out)
    os.makedirs(out, exist_ok=True)
    W = []
    for h in a.havuz:
        with open(os.path.expanduser(h), encoding="utf-8") as f:
            W += [json.loads(l) for l in f]
    sa = np.array([int(w["sa"].split("_")[1]) for w in W])
    isler = []
    for ds in a.kume:
        cats = list(C.get_dataset_cfg(ds)["cats"])
        k, ya, yc = hedefler(W, cats)
        Y, m = M.make_targets(ya, yc)
        dg = sa[k] % 10 == 0
        for ad, X, isim in (("Ms", np.array([W[i]["x"] for i in k], float), F.FEATURE_NAMES), ("Ms2", np.array([Z.vektor(W[i]["o"]) for i in k], float), Z.AD2)):
            isler += [(ds, ad, (X[~dg], Y[~dg], m[~dg], X[dg], Y[dg], m[dg], cats, list(isim), s)) for s in range(3)]
        print(ds, "pencere", len(k), "olayli", int(ya.sum()), dict(zip(cats, yc.sum(0).astype(int).tolist())), flush=True)
        with open(os.path.join(out, "%s_Ms2a.pkl" % ds), "wb") as f:
            g = _agac((np.array([Z.vektor(W[i]["o"]) for i in k], float), ya, yc, dg, cats))
            pickle.dump(g, f)
            print(ds, "Ms2a agac turu", g.n_iter_, "dogrulama kaybi %.3f" % -g.validation_score_[-1], flush=True)
    with mp.Pool(min(12, len(isler))) as q:
        R = q.map(_bir, [x[2] for x in isler], chunksize=1)
    en = {}
    for (ds, ad, _), net in zip(isler, R):  # uc tohumdan sentetik dogrulama kaybi en dusuk olan
        v = net.meta["best_val_loss"]
        if (ds, ad) not in en or v < en[ds, ad][0]:
            en[ds, ad] = (v, net)
    for (ds, ad), (v, net) in en.items():
        net.save(os.path.join(out, "%s_%s.json" % (ds, ad)))
        print(ds, ad, "parametre", net.n_params(), "dogrulama kaybi %.3f" % v, "sicaklik %.2f" % net.T, flush=True)


def uyari_skoru(P):
    """[T, K+1] olasilik -> [T, K]: uyari skoru (1 - P(normal)) en olasi ture yazilir"""
    S = P[:, 1:].copy()
    S[np.arange(len(S)), S.argmax(1)] = 1.0 - P[:, 0]
    return S.astype(np.float32)


def _skor(a):
    p, fps, y1, y2, adim_s, ds = a
    vid = os.path.splitext(os.path.basename(p))[0]
    fr = F.load_jsonl(p)
    fr = F.frames_dense(fr, max(int(d["f"]) for d in fr) + 1, fps)
    n1, n2 = M.MLP.load(y1), M.MLP.load(y2)
    S = uyari_skoru(IZ.olasilik(ds, vid, n1.forward(F.compute_features(fr, fps=fps))))
    L = []
    for i, bos, o, _ in Z.video_ozetleri(fr, fps, adim_s):
        x = None if bos else Z.vektor(o)
        L.append([i, len(fr), x, None if bos else uyari_skoru(IZ.olasilik(ds, vid, n2.forward(np.array([x], float))))[0]])
    return vid, S, L


def skor(a):
    ag, out = os.path.expanduser(a.ag), os.path.expanduser(a.out)
    for ds, L in [(k, KUME[k]) for k in a.kume]:
        fps, cats = C.get_dataset_cfg(ds)["fps"], list(C.get_dataset_cfg(ds)["cats"])
        with open("%s/%s_Ms2a.pkl" % (ag, ds), "rb") as f:
            g = pickle.load(f)
        for ad in L:
            P = sorted(glob.glob(os.path.join(C.SONUC, "dumps", ad, "*.jsonl")))
            if not P:  # BEHAVE'in olaysiz kaydi yok
                continue
            with mp.Pool(a.jobs) as q:
                R = q.map(_skor, [(p, fps, "%s/%s_Ms.json" % (ag, ds), "%s/%s_Ms2.json" % (ag, ds), a.adim_s, ds) for p in P], chunksize=2)
            np.savez_compressed(os.path.join(out, "%s_Ms.npz" % ad), **{v: S for v, S, _ in R})
            W = [(v, w) for v, _, K_ in R for w in K_]
            dolu = [i for i, (_, w) in enumerate(W) if w[2] is not None]
            sa = np.zeros((len(W), len(cats)))
            pa = agac_olasilik(g, np.array([W[i][1][2] for i in dolu], float), len(cats))
            for iz, sr in IZ.gruplar(ds, [W[i][0] for i in dolu]).items():
                pa[sr] = IZ.olasilik(ds, W[dolu[sr[0]]][0], pa[sr])
            sa[dolu] = uyari_skoru(pa)
            for kol, al in (("Ms2", lambda i, w: np.zeros(len(cats)) if w[3] is None else w[3]), ("Ms2a", lambda i, w: sa[i])):
                with open(os.path.join(out, "%s_%s.jsonl" % (ad, kol)), "w", encoding="utf-8") as f:
                    f.write(json.dumps({"model": kol, "turler": cats, "duzen": "kucuk ag", "adim_s": a.adim_s}) + "\n")
                    for i, (v, w) in enumerate(W):
                        f.write(json.dumps({"vid": v, "f": w[0], "T": w[1], "p": [round(float(x), 5) for x in al(i, w)]}) + "\n")
            print(ad, "video", len(R), "pencere", len(W), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="k", required=True)
    e, s = sp.add_parser("egit"), sp.add_parser("skor")
    e.add_argument("--havuz", nargs="+", required=True)
    e.add_argument("--out", required=True)
    s.add_argument("--ag", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--jobs", type=int, default=16)
    s.add_argument("--adim-s", type=float, default=1.5)
    for q in (e, s):
        q.add_argument("--kume", nargs="+", default=GELISTIRME)
    a = ap.parse_args()
    {"egit": egit, "skor": skor}[a.k](a)
