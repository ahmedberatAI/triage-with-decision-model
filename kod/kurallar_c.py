# -*- coding: utf-8 -*-
"""C kolu: saha sozlesmesinden bir dil modelinin yazdigi (derlenmis) kurallar. Cihazda yalnizca bu motor calisir.

Kural dosyasi (JSON):
 {"yazar": "...", "alerts": {"bicycle": {"any": [{"all": [["conf:bicycle", ">=", 0.5]], "hold_s": 0.5}]}}}
 any: maddelerden biri yeter; all: maddenin butun kosullari ayni anda; hold_s: kosul kesintisiz bu kadar surmeli.
Degiskenler: features.FEATURE_NAMES ve "conf:<coco sinifi>" (o karedeki en yuksek algilayici guveni, yoksa 0).
Skor rules.py ile ayni: tetiklenen madde [0.5, 1], tetiklenmeyen [0, 0.49]; uyari kosulu tam olarak skor >= 0.5.
"""
import numpy as np

try:
    from . import common as C
    from . import features as F
    from . import ozet as O
    from . import rules as R
except ImportError:
    import common as C
    import features as F
    import ozet as O
    import rules as R

OPS = (">=", "<=")


def degiskenler():
    return list(F.FEATURE_NAMES) + ["conf:" + c for c in O.COCO80]


def sinif_guvenleri(frames):
    """[T, 80] kare basina sinif basina en yuksek guven."""
    P = np.zeros((len(frames), 80), np.float32)
    for i, fr in enumerate(frames):
        for o in fr.get("objs") or []:
            c = int(o.get("c", -1))
            if 0 <= c < 80:
                P[i, c] = max(P[i, c], float(o.get("p", 0.0)))
    return P


def dogrula(k, turler):
    dg = set(degiskenler())
    h = []
    for t in turler:
        a = k.get("alerts", {}).get(t)
        if a is None:
            h.append("eksik tur: %s" % t)
            continue
        if not isinstance(a.get("any"), list):
            h.append("%s: 'any' listesi yok" % t)
            continue
        for m in a["any"]:
            if not m.get("all") or float(m.get("hold_s", 0)) < 0:
                h.append("%s: bos madde ya da hatali hold_s" % t)
            for kos in m.get("all", []):
                if len(kos) != 3 or kos[0] not in dg or kos[1] not in OPS or not np.isfinite(float(kos[2])):
                    h.append("%s: hatali kosul %r" % (t, kos))
    h += ["bilinmeyen tur: %s" % t for t in k.get("alerts", {}) if t not in turler]
    return h


def skorla(k, turler, X, P, vids, fps):
    """-> S[T, K] tur basina skor"""
    fi = {n: i for i, n in enumerate(F.FEATURE_NAMES)}
    ci = {"conf:" + c: i for i, c in enumerate(O.COCO80)}
    al = lambda ad: (X[:, fi[ad]] if ad in fi else P[:, ci[ad]]).astype(np.float64)  # noqa: E731
    st = C.segment_starts(vids)
    S = np.zeros((X.shape[0], len(turler)), np.float32)
    for j, t in enumerate(turler):
        for m in (k["alerts"].get(t) or {}).get("any", []):
            kos, r = None, None
            for ad, op, th in m["all"]:
                c, rr = R._cond_ratio(al(ad), op, th)
                kos, r = (c, rr) if kos is None else (kos & c, np.minimum(r, rr))
            n = max(int(round(float(m.get("hold_s", 0)) * fps)), 1)
            f = R.run_length(kos, st) >= n
            s = np.where(f, 0.5 + 0.5 * np.clip(r - 1.0, 0, 1), 0.49 * np.clip(r, 0, 1))
            S[:, j] = np.maximum(S[:, j], s)
    return S


class KuralAkisi(object):
    """skorla'nin kare kare calisan karsiligi (kartta SC kolu): step(x[33], guven[80]) -> S[tur]"""

    def __init__(self, k, turler, fps):
        fi = {n: i for i, n in enumerate(F.FEATURE_NAMES)}
        ci = {"conf:" + c: len(fi) + i for i, c in enumerate(O.COCO80)}
        fi.update(ci)
        self.n_tur, self.M = len(turler), []
        for j, t in enumerate(turler):
            for m in (k["alerts"].get(t) or {}).get("any", []):
                self.M.append((j, [(fi[ad], op, float(th)) for ad, op, th in m["all"]], max(int(round(float(m.get("hold_s", 0)) * fps)), 1)))
        self.say = [0] * len(self.M)

    def step(self, x, guven):
        v = np.concatenate([np.asarray(x, np.float64), np.asarray(guven, np.float64)])
        S = np.zeros(self.n_tur, np.float32)
        for i, (j, L, n) in enumerate(self.M):
            ok, r = True, np.inf
            for a, op, th in L:
                c, rr = R._cond_ratio(v[a], op, th)
                ok, r = ok and bool(c), min(r, float(rr))
            self.say[i] = self.say[i] + 1 if ok else 0
            s = 0.5 + 0.5 * min(max(r - 1.0, 0.0), 1.0) if self.say[i] >= n else 0.49 * min(max(r, 0.0), 1.0)
            S[j] = max(S[j], s)
        return S
