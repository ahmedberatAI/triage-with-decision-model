# -*- coding: utf-8 -*-
"""3_mimari 3.1: her karede kural basina oran, temiz gorulme ve suren oran (x_tum, x_temiz). Nedensel; etiket okumaz.
  python kanit.py yaz [KUME...]   -> ara/<kume>_kanit.npz   (anahtar: "<vid>|x" [T, R, 2], "<vid>|e" [T, R, 2])
  python kanit.py denetle         -> gelistirme kumelerinde en yuksekler, features.py sutunlariyla karsilastirma
e[..., 0]: olcumu veren kisinin gorunusu (0 temiz, 1 baskasi ortuyor, 2 goruntu kenari); e[..., 1]: ek deger (dusme: 1 = yatma, 0 = boy
kaybi; kavga: ikilinin goreli hizi, boy/s)."""
import glob
import math
import multiprocessing as mp
import os
import sys

import ortak as O
import numpy as np
import features as F
import rules as R

C = O.C
KURAL = ["bicycle", "car", "motorcycle", "skateboarding", "running", "loitering", "falling", "fighting", "throwing", "jumping", "dancing", "too_close"]
EK = ["crowd", "alone"]  # yalniz bir cumle baglaninca kullanilir; hicbir sozlesmede yok
HEPSI = KURAL + EK
NO = {r: i for i, r in enumerate(HEPSI)}
SURE = dict({r: R.RULE_DEFS[r]["n"] / 25.0 for r in KURAL}, crowd=1.0, alone=0.04)
TH = {r: R.RULE_DEFS[r]["th"] for r in KURAL}
NESNE = {C.COCO_BICYCLE: "bicycle", C.COCO_CAR: "car", C.COCO_MOTORCYCLE: "motorcycle", C.COCO_SKATEBOARD: "skateboarding"}
ORTEN = (C.COCO_PERSON, C.COCO_CAR, C.COCO_BUS, C.COCO_TRUCK)
ORTU = 0.05


class Kanit(F.FeatureExtractor):
    def __init__(self, fps):
        super().__init__(fps=fps)
        self.kir, self.tek = {}, None  # kir: iz -> [(t, kenarda, ortenler)]

    def _gorunus(self, tr, sure, es=None):
        k = [(e, any(c != es for c in o)) for t, e, o in self.kir[tr.tid] if t >= self.last_t - sure - 1e-9]
        return 2 if any(e for e, _ in k) else 1 if any(o for _, o in k) else 0

    def kare(self, fr):
        """-> (33 ozellik, oran [R, 2], ek [R, 2])"""
        x = self.update(fr)
        t, W, H = self.last_t, self.W or 1280.0, self.H or 720.0
        r, e = np.zeros((len(HEPSI), 2)), np.zeros((len(HEPSI), 2))

        def koy(ad, v, g=0, ek=0.0):
            j = NO[ad]
            if v > r[j, 0]:
                r[j, 0], e[j] = v, (g, ek)
            if g == 0:
                r[j, 1] = max(r[j, 1], v)

        kisi, gor, kutu, nk = [], set(), [], 0
        for o in fr.get("objs") or []:
            if not (o["w"] > 0 and o["h"] > 0):
                continue
            c, i = int(o["c"]), o.get("id")
            nk += c == C.COCO_PERSON
            if c in NESNE:
                koy(NESNE[c], float(o["p"]) / TH[NESNE[c]]["conf"])
            if c in ORTEN:
                kutu.append((o["x"], o["y"], o["x"] + o["w"], o["y"] + o["h"], i))
            if i is not None and 0 <= i < C.UNTRACKED_ID and i not in gor:
                gor.add(i)
                if c == C.COCO_PERSON and i in self.tracks:
                    kisi.append(self.tracks[i])
        mx, my = max(0.004 * W, 2), max(0.006 * H, 2)  # ozet2._kenar
        for z in kisi:
            _, cx, cy, w, h = z.obs[-1]
            a = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
            ken = a[0] <= mx or a[2] >= W - mx or a[1] <= my or a[3] >= H - my
            ort = []
            for b in kutu:
                if b[4] != z.tid:
                    ix, iy = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
                    if ix > 0 and iy > 0 and ix * iy / (w * h) >= ORTU:
                        ort.append(b[4])
            L = self.kir.setdefault(z.tid, [])
            L.append((t, ken, tuple(ort)))
            while L[0][0] < t - 2.0 - 1e-9:
                L.pop(0)
        for i in [i for i in self.kir if i not in self.tracks]:
            del self.kir[i]
        kin = {}
        for z in kisi:
            k = kin[z.tid] = self._window_kin(z, t)
            g1, g2 = self._gorunus(z, 1.0), self._gorunus(z, 2.0)
            w, h = z.obs[-1][3:5]
            if k is not None:
                koy("running", k["spd"] / TH["running"]["spd"], g1)
            koy("falling", TH["falling"]["lie"] / max(h / max(w, 1.0), 1e-6), g1, 1.0)
            if len(z.obs) >= 3:  # formuller features.py ile ayni
                a = np.asarray(z.obs, dtype=np.float64)
                s = F._median3(a[:, 4] / np.maximum(a[:, 3], 1.0))
                pm = np.maximum.accumulate(s)
                koy("falling", float(np.max((pm - s) / np.maximum(pm, 1e-6))) / TH["falling"]["drop"], g2, 0.0)
                m = a[:, 0] >= t - self.win_s - 1e-9
                if m.sum() >= 3:
                    aw, d = s[m], np.diff(a[m, 0])
                    ok = d > 1e-6
                    if ok.any():
                        koy("dancing", float((np.abs(np.diff(aw))[ok] / d[ok] / max(float(np.mean(aw)), 1e-6)).max()) / TH["dancing"]["rate"], g1)
                if m.sum() >= 5:
                    tc, y = a[m, 0] - a[m, 0].mean(), a[m, 2] / max(float(np.median(a[m, 4])), 1.0)
                    pay = float(np.sum(tc * tc))
                    q = y - y.mean() - (float(np.sum(tc * (y - y.mean()))) / pay if pay > 1e-6 else 0.0) * tc
                    koy("jumping", float(q.max() - q.min()) / TH["jumping"]["osc"], g1)
            koy("too_close", h / H / TH["too_close"]["hfrac"])
            yas, net = t - z.first_t, math.hypot(z.last_c[0] - z.first_c[0], z.last_c[1] - z.first_c[1])
            if yas >= 3.0 and z.path > 1e-6 and net / z.path <= TH["loitering"]["disp"]:  # yol orani kapi, sure oran (kesinlesen A/T tablosu boyle bulundu)
                koy("loitering", yas / TH["loitering"]["dwell"])
        en = None
        for i in range(len(kisi)):
            for j in range(i + 1, len(kisi)):
                a, b = kisi[i].obs[-1], kisi[j].obs[-1]
                hm = max((a[4] + b[4]) / 2.0, 1.0)
                d = math.hypot(a[1] - b[1], a[2] - b[2]) / hm
                if en is None or d < en[0]:
                    en = (d, kisi[i], kisi[j], hm)
        if en:
            d, p, q, hm = en
            v = self._rel_speed(p, q, kin[p.tid], kin[q.tid], t, hm)
            koy("fighting", min(TH["fighting"]["dist"] / max(d, 1e-6), v / TH["fighting"]["relv"]), max(self._gorunus(p, 1.0, q.tid), self._gorunus(q, 1.0, p.tid)), v)
        koy("throwing", float(x[F.fidx("n_small_fast")]))
        koy("crowd", nk / 10.0)
        self.tek = (t if self.tek is None else self.tek) if nk == 1 else None
        if self.tek is not None:
            koy("alone", (t - self.tek) / 5.0)
        return x, r, e


def hesapla(kareler, fps, ham=False):
    """frames_dense ciktisi -> (x [T, R, 2] suren oran, e [T, R, 2]) ; ham: ayrica (33 ozellik, suresiz oran)"""
    z = Kanit(fps)
    L = [z.kare(f) for f in kareler]
    X, r, e = (np.stack([l[i] for l in L]) for i in range(3))
    x = np.zeros_like(r)
    for j, ad in enumerate(HEPSI):
        k = max(int(round(SURE[ad] * fps)), 1)
        x[:, j] = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.zeros((k - 1, 2)), r[:, j]]), k, axis=0).min(-1)
    return (x.astype(np.float32), e.astype(np.float32)) + ((X, r) if ham else ())


def yukle_dokum(k, v):
    fr = F.load_jsonl(os.path.join(O.SON, "dumps", k, v + ".jsonl"))
    return F.frames_dense(fr, max(int(d["f"]) for d in fr) + 1, O.fps(k))


def vidler(k):
    return sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(O.SON, "dumps", k, "*.jsonl")))


def _bir(a):
    k, v, ham = a
    return v, hesapla(yukle_dokum(k, v), O.fps(k), ham)


def yaz(kumeler):
    for k in kumeler:
        with mp.Pool(16) as q:
            V = dict(q.imap_unordered(_bir, [(k, v, False) for v in vidler(k)]))
        T = {d["vid"]: d["T"] for d in O.satirlar(os.path.join(O.PC, k + "_S30.jsonl")) if "vid" in d}
        assert set(T) == set(V) and all(len(V[v][0]) == T[v] for v in V), k
        np.savez_compressed(os.path.join(O.ARA, k + "_kanit.npz"), **{"%s|%s" % (v, ad): a for v, xe in V.items() for ad, a in zip("xe", xe)})
        print(k, "fps %g" % O.fps(k), "video", len(V), "dakika %.1f" % (sum(T.values()) / O.fps(k) / 60), flush=True)


def oku(k):
    """-> {vid: (x, e)}"""
    z = np.load(os.path.join(O.ARA, k + "_kanit.npz"))
    return {a[:-2]: (z[a], z[a[:-2] + "|e"]) for a in z.files if a.endswith("|x")}


def denetle():
    f = lambda X, ad: X[:, F.fidx(ad)].astype(float)  # noqa: E731
    B = {"bicycle": lambda X: f(X, "conf_bicycle") / .4, "car": lambda X: f(X, "conf_car") / .4, "motorcycle": lambda X: f(X, "conf_motorcycle") / .4,
         "skateboarding": lambda X: f(X, "conf_skateboard") / .35, "running": lambda X: f(X, "spd_person_max") / 2, "jumping": lambda X: f(X, "vosc_max") / .25,
         "dancing": lambda X: f(X, "aspect_rate_max") / 1.5, "too_close": lambda X: f(X, "h_person_max") / .55, "throwing": lambda X: f(X, "n_small_fast"),
         "falling": lambda X: np.maximum(f(X, "aspect_drop_max") / .45, np.where(f(X, "aspect_min") == 3.0, 0, .9 / np.maximum(f(X, "aspect_min"), 1e-6))),
         "fighting": lambda X: np.where(f(X, "pp_dist_min") >= 10, 0, np.minimum(1 / np.maximum(f(X, "pp_dist_min"), 1e-6), f(X, "close_pair_relspd") / 1.5)),
         "loitering": lambda X: np.where(f(X, "loiter_ratio_min") <= .3, f(X, "loiter_dwell_s") / 10, 0)}
    for k in ("shanghaitech", "avenue", "shanghaitech_normal", "avenue_normal"):
        with mp.Pool(16) as q:
            V = [s[1] for s in q.imap_unordered(_bir, [(k, v, True) for v in vidler(k)])]
        X, r = np.concatenate([v[2] for v in V]), np.concatenate([v[3] for v in V])[:, :, 0]
        print(k, "kare", len(X))
        for ad, g in B.items():
            d = np.abs(r[:, NO[ad]] - g(X))
            print("  %-14s en buyuk fark %.2g, >0,001 olan kare %d (%%%.3f)" % (ad, d.max(), (d > 1e-3).sum(), 100 * (d > 1e-3).mean()))


if __name__ == "__main__":
    os.makedirs(O.ARA, exist_ok=True)
    yaz(sys.argv[2:] or O.KUMELER) if sys.argv[1] == "yaz" else denetle()
