# -*- coding: utf-8 -*-
"""Xavier'de yaygin etiketsiz yontemler, bizim kollarla ayni videolarda (ON_KAYIT.md, 24 Aralik: tanimlar puanlardan once yazildi).

  python yaygin_rakipler.py kural                R0A: hazir kurallar, olaysiz kayitla sikilastirilmis
  python yaygin_rakipler.py teksinif             NK: iz ozelliklerinde k en yakin komsu (kamera basina normal hareket)
  python yaygin_rakipler.py hareket VIDEO_KOKU   H: MOG2 arka plan cikarma
  python yaygin_rakipler.py oto_hepsi VIDEO_KOKU [KUME...]    OK: kare tahmini agi, egitim ve puan (yaygin_oto.py)
Cikti: sonuclar/pc/<kume>_<KOL>.npz, kare basina [T, 1] ([T, tur] R0A icin). Etiket okunmaz.
"""
import collections
import glob
import json
import os
import sys

import numpy as np

import common as C
import features as F

KUME = tuple(os.environ.get("YAYGIN_KUME", "shanghaitech avenue").split())  # yeni kumeler: ucsd behave caviar
PC = os.path.join(C.SONUC, "pc")
CALIS = os.path.expanduser("~/proje/egitim/yaygin")
kamera = lambda ds, v: {"shanghaitech": v[:2], "ucsd": v[:4]}.get(ds, ds)  # noqa: E731


def videolar(onek):
    return sorted(os.path.basename(y)[:-6] for y in glob.glob(os.path.join(C.SONUC, "dumps", onek, "*.jsonl")))


def kareler(onek, v, fps):
    fr = F.load_jsonl(os.path.join(C.SONUC, "dumps", onek, v + ".jsonl"))
    return F.frames_dense(fr, max(int(d["f"]) for d in fr) + 1, fps)


def katlar(ds, V):
    """Olaysiz videolar: kamera icinde sirayla 0, 1, 0, 1 ..."""
    say, k = collections.Counter(), {}
    for v in sorted(V):
        k[v] = say[kamera(ds, v)] % 2
        say[kamera(ds, v)] += 1
    return k


def yumusat(x, fps, tau=0.4):
    a, y, o = 1 - np.exp(-1.0 / (tau * fps)), None, np.empty(len(x))
    for i, v in enumerate(x):
        y = v if y is None else y + a * (v - y)
        o[i] = y
    return o


def z_yaz(ad, ds, ham_test, ham_normal, fps):
    """ham puan -> nedensel yumusatma -> kamera basina saglam z (olaysiz kayit) -> (0, 1); sira korunur"""
    N = {v: yumusat(np.asarray(x, float), fps) for v, x in ham_normal.items()}
    S = {v: yumusat(np.asarray(x, float), fps) for v, x in ham_test.items()}
    P = {}
    for k in {kamera(ds, v) for v in N}:
        a = np.concatenate([x for v, x in N.items() if kamera(ds, v) == k])
        m = np.median(a)
        P[k] = (m, max(1.4826 * np.median(np.abs(a - m)), 0.25 * a.std(), 1e-6))
    d = lambda v, x: (1 / (1 + np.exp(-((x - P[kamera(ds, v)][0]) / P[kamera(ds, v)][1] - 4.0) / 2.0)))[:, None].astype(np.float32)  # noqa: E731
    np.savez_compressed(os.path.join(PC, "%s_%s.npz" % (ds, ad)), **{v: d(v, x) for v, x in S.items()})
    np.savez_compressed(os.path.join(PC, "%s_normal_%s.npz" % (ds, ad)), **{v: d(v, x) for v, x in N.items()})
    print("%s %s: test %d, olaysiz %d video" % (ds, ad, len(S), len(N)), flush=True)


# ---------------------------------------------------------------- R0A
def kural():
    import rules as R
    for ds in KUME:
        fps, cats = C.get_dataset_cfg(ds)["fps"], list(C.get_dataset_cfg(ds)["cats"])
        X = {o: {v: F.compute_features(kareler(o, v, fps), fps=fps) for v in videolar(o)} for o in (ds, ds + "_normal") if videolar(o)}
        if ds + "_normal" not in X:  # BEHAVE: olaysiz kayit yok -> ShanghaiTech'te bulunan sinirlar; iki tur (kosma, kavga) orada degismedi, yani R0 ile ayni
            par = R.default_params(cats)
            np.savez_compressed(os.path.join(PC, "%s_R0A.npz" % ds), **{v: np.asarray(R.rule_scores(x, F.FEATURE_NAMES, par, cats, np.array(["v"] * len(x))), np.float32) for v, x in X[ds].items()})
            print("%s: olaysiz kayit yok, sinirlar tasindi (R0 ile ayni)" % ds, flush=True)
            continue
        par = R.default_params(cats)
        puan = lambda o, p: {v: R.rule_scores(x, F.FEATURE_NAMES, p, cats, np.array(["v"] * len(x))) for v, x in X[o].items()}  # noqa: E731
        kat = {c: 1.0 for c in cats}
        for tur in range(200):
            U = np.concatenate(list(puan(ds + "_normal", par).values())) >= 0.5
            top = 60 * U.any(1).mean()
            if tur == 0:
                ilk = top
            if top <= 10.0:
                break
            tek = [(U[:, j] & (U.sum(1) == 1)).mean() + 1e-3 * U[:, j].mean() for j in range(len(cats))]  # yalniz bu kuralin caldigi sure
            c = cats[int(np.argmax(tek))]
            kat[c] = round(kat[c] + 0.1, 1)
            rd = R.RULE_DEFS[c]
            for f, op, ad in rd["conds"]:
                t = rd["th"][ad]
                par["cats"][c]["th"][ad] = (min(t * kat[c], 0.95) if f.startswith("conf") else t * kat[c]) if op == ">=" else t / kat[c]
        print("%s: olaysiz kayitta %.1f -> %.1f dk/saat; sikilan kurallar %s" % (ds, ilk, top, {c: m for c, m in kat.items() if m > 1}), flush=True)
        for o in X:
            np.savez_compressed(os.path.join(PC, "%s_R0A.npz" % o), **{v: np.asarray(s, np.float32) for v, s in puan(o, par).items()})


# ---------------------------------------------------------------- NK
ESIK = collections.defaultdict(lambda: 0.40, {36: 0.35})


def nesneler(fr, fps):
    """-> [kare, 9 ozellik, sinif]; hiz ve boy degisimi son 0,5 s'den, boyla olceklenir"""
    w, iz, O = max(int(round(0.5 * fps)), 2), collections.defaultdict(list), []
    for i, d in enumerate(fr):
        W, H = float(d.get("W") or 1), float(d.get("H") or 1)
        for o in d.get("objs") or []:
            q = iz[int(o["id"])]
            q.append((i, o["x"] + o["w"] / 2.0, o["y"] + o["h"], max(o["h"], 1.0), max(o["w"], 1.0)))
            while q and q[0][0] < i - w:
                q.pop(0)
            if o["p"] < ESIK[int(o["c"])] or len(q) < 5:
                continue
            a, b = np.mean(q[:3], 0), np.mean(q[-3:], 0)
            dt = max((b[0] - a[0]) / fps, 1e-3)
            vx, vy = (b[1] - a[1]) / b[3] / dt, (b[2] - a[2]) / b[3] / dt
            O.append([i, b[1] / W, b[2] / H, np.log(b[3] / H), vx, vy, np.hypot(vx, vy), np.log(b[3] / b[4]),
                      np.log(b[3] / a[3]) / dt, np.log(b[4] / a[4]) / dt, int(o["c"])])
    return np.array(O, float).reshape(-1, 11)


def teksinif(k=5, seyrek=3, sinif_uzak=4.0):
    from scipy.spatial import cKDTree
    for ds in KUME:
        fps = C.get_dataset_cfg(ds)["fps"]
        D = {o: {v: (lambda fr: (nesneler(fr, fps), len(fr)))(kareler(o, v, fps)) for v in videolar(o)} for o in (ds, ds + "_normal")}
        N, kat = D[ds + "_normal"], katlar(ds, D[ds + "_normal"])

        def model(V):
            A = np.concatenate([N[v][0][::seyrek] for v in V if len(N[v][0])])
            m, s = A[:, 1:10].mean(0), np.maximum(A[:, 1:10].std(0), 0.02)
            T = {int(c): cKDTree((A[A[:, 10] == c][:, 1:10] - m) / s) for c in np.unique(A[:, 10])}

            def puan(X, n):
                p = np.zeros(n)
                if len(X):
                    Z = (X[:, 1:10] - m) / s
                    en = np.full(len(Z), np.inf)
                    for c, t in T.items():
                        kk = min(k, t.n)
                        u = t.query(Z, kk)[0].reshape(len(Z), -1).mean(1)
                        en = np.minimum(en, np.where(X[:, 10] == c, u, np.hypot(u, sinif_uzak)))
                    np.maximum.at(p, X[:, 0].astype(int), np.log1p(en))
                return p
            return puan
        st, no = {}, {}
        for q in sorted({kamera(ds, v) for v in N}):
            Vq = [v for v in N if kamera(ds, v) == q]
            for f in (0, 1):
                g = model([v for v in Vq if kat[v] != f])
                no.update({v: g(*N[v]) for v in Vq if kat[v] == f})
            g = model(Vq)
            st.update({v: g(*x) for v, x in D[ds].items() if kamera(ds, v) == q})
        z_yaz("NK", ds, st, no, fps)


# ---------------------------------------------------------------- videolar
def yol_bul(kok, ds, v, normal):
    y = {"shanghaitech": "shanghaitech/%s/videos/%s.*" % ("training" if normal else "testing", v),
         "avenue": "avenue/%s_videos/%s.*" % ("training" if normal else "testing", v), "ucsd": "ucsd/mp4/%s.*" % v}[ds]
    L = [p for p in glob.glob(os.path.join(kok, y)) if p[-4:] in (".mp4", ".avi")]
    if not L:
        raise IOError("video yok: " + os.path.join(kok, y))
    return L[0]


def oku(yol, boy=None, renk=True):
    import cv2
    c = cv2.VideoCapture(yol)
    while True:
        ok, im = c.read()
        if not ok:
            break
        if boy:
            im = cv2.resize(im, boy, interpolation=cv2.INTER_AREA)
        yield im if renk else cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    c.release()


def _hareket(a):
    import cv2
    cv2.setNumThreads(1)
    kok, ds, v, normal, isit = a
    boy = {"shanghaitech": (428, 240), "avenue": (320, 180), "ucsd": (238, 158) if v[:4] == "ped1" else (360, 240)}[ds]
    m = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=16, detectShadows=True)
    for u in isit:  # kameranin olaysiz kaydi: arka plan oturur (baska videolar)
        for i, im in enumerate(oku(yol_bul(kok, ds, u, True), boy, False)):
            if i % 5 == 0:
                m.apply(im, learningRate=0.01)
    ek, p = np.ones((3, 3), np.uint8), []
    for im in oku(yol_bul(kok, ds, v, normal), boy, False):
        f = (m.apply(im, learningRate=0.002) == 255).astype(np.uint8)  # 127 = golge
        p.append(cv2.morphologyEx(f, cv2.MORPH_OPEN, ek).mean())
    return ds, v, normal, np.array(p)


def hareket(kok):
    from multiprocessing import Pool
    J = []
    for ds in KUME:
        N = videolar(ds + "_normal")
        kat = katlar(ds, N)
        for v in videolar(ds):
            J.append((kok, ds, v, False, [u for u in N if kamera(ds, u) == kamera(ds, v)][:4]))
        for v in N:
            J.append((kok, ds, v, True, [u for u in N if kamera(ds, u) == kamera(ds, v) and kat[u] != kat[v]][:4]))
    R = collections.defaultdict(dict)
    with Pool(int(os.environ.get("IS", "8"))) as h:
        for ds, v, n, p in h.imap_unordered(_hareket, J):
            R[ds, n][v] = p
    for ds in KUME:
        z_yaz("H", ds, uydur(ds, ds, R[ds, False]), uydur(ds, ds + "_normal", R[ds, True]), C.get_dataset_cfg(ds)["fps"])


def uydur(ds, onek, S):
    """Kare sayisini algilama dokumuyle esitler (en cok birkac kare fark beklenir)"""
    fps, o = C.get_dataset_cfg(ds)["fps"], {}
    for v, s in S.items():
        T = len(kareler(onek, v, fps))
        if abs(T - len(s)) > 3:
            print("UYARI kare farki", onek, v, T, len(s), flush=True)
        o[v] = np.asarray(s)[:T] if len(s) >= T else np.pad(s, (0, T - len(s)), mode="edge")
    return o


if __name__ == "__main__":
    k = sys.argv[1]
    if k == "kural":
        kural()
    elif k == "teksinif":
        teksinif()
    elif k == "hareket":
        hareket(sys.argv[2])
    else:
        import yaygin_oto as YO
        getattr(YO, k)(*sys.argv[2:])
