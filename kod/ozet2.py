# -*- coding: utf-8 -*-
"""Iz ozeti, ikinci surum (S1 kolu). ozet.py'den farklari:

* Son karardan bu yana gecen BUTUN kareleri kapsar (pencere = karar araligi).
* Her olcum tek bir kisiye baglidir ve "ne kadar surdu" bilgisini tasir; tek karelik sicramalar sayilmaz.
* Goruntu kenarinda yarim gorunen kisiler ayri tutulur (kutu kesilince hiz ve boy/en yanlis cikar).
* Iz numarasi degisen kisi, yer ve boy uyusuyorsa eski iziyle birlestirilir (bekleme suresi, dusme oncesi durus).
* Metin JSON degil, kisa satirlardir; olculmeyen ya da onemsiz satir yazilmaz.
Nedensel: yalnizca <= t kareleri. Etiket kullanilmaz. Uzunluklar kisi boyu 1.7 m sayilarak metreye cevrilir.
"""
import json
import os
from collections import deque

import numpy as np

import common as C
import ozet as O

BOY = O.BOY_M
GEC = 3.5     # s: kisa gecmis
YARICAP = 2.0  # m: "ayni yerde" sayilan uzaklik
SINIF_BOY = {"bicycle": 1.05, "motorcycle": 1.15, "car": 1.5, "truck": 2.8, "bus": 3.1, "dog": 0.5, "cat": 0.3, "suitcase": 0.65, "backpack": 0.46,
             "handbag": 0.32, "sports_ball": 0.22, "frisbee": 0.2, "umbrella": 0.6, "chair": 0.9, "bench": 0.9, "bird": 0.25, "bottle": 0.25}


def _ort(v, k):
    """Kayan ortalama (uclarda kisalan pencere). v: [n] ya da [n, d]"""
    k = max(int(k) | 1, 1)
    if k == 1 or len(v) < 3:
        return v
    s = np.cumsum(np.concatenate([np.zeros((1,) + v.shape[1:]), v]), 0)
    i = np.arange(len(v))
    a, b = np.maximum(i - k // 2, 0), np.minimum(i + k // 2 + 1, len(v))
    return (s[b] - s[a]) / (b - a).reshape((-1,) + (1,) * (v.ndim - 1))


def _med3(v):
    if len(v) < 3:
        return v
    r = v.copy()
    r[1:-1] = np.median(np.stack([v[:-2], v[1:-1], v[2:]]), 0)
    return r


def _suren(v, k, dusuk):
    """En az k ardisik ornekte korunan en yuksek (dusuk: en dusuk) deger"""
    k = min(max(int(k), 1), len(v))
    w = np.lib.stride_tricks.sliding_window_view(v, k)
    return float(w.max(1).min() if dusuk else w.min(1).max())


def _hizlar(t, x, y, uclar, w=0.8, asgari=0.4):
    """uclar: pencere sonu zamanlari. Her uc icin [uc - w, uc] araliginda en kucuk kareler hizi (px/s); olculemiyorsa nan."""
    t0 = t[0]
    u = t - t0
    S = np.concatenate([np.zeros((1, 6)), np.cumsum(np.stack([np.ones_like(u), u, u * u, x, y, u * x], 1), 0)])
    Sy = np.concatenate([[0], np.cumsum(u * y)])
    b = np.searchsorted(t, uclar + 1e-6)
    a = np.searchsorted(t, uclar - w - 1e-6)
    out = np.full(len(uclar), np.nan)
    ok = (b - a >= 5)
    if ok.any():
        ok[ok] &= (t[b[ok] - 1] - t[a[ok]] >= asgari) & (uclar[ok] - t[b[ok] - 1] <= 0.3)
    if ok.any():
        d = S[b[ok]] - S[a[ok]]
        n, st, stt, sx, sy, stx = d.T
        sty = Sy[b[ok]] - Sy[a[ok]]
        p = np.maximum(n * stt - st * st, 1e-9)
        out[ok] = np.hypot((n * stx - st * sx) / p, (n * sty - st * sy) / p)
    return out


class _Iz(object):
    __slots__ = ("c", "k", "kendi", "gec", "son", "tuk", "ilk")

    def __init__(self, c, t):
        self.c, self.k, self.kendi, self.gec, self.son, self.tuk, self.ilk = c, deque(), t, [], t, False, t


SURUM = int(os.environ.get("OZET_SURUM", "1"))  # olcum metninin surumu. 1: S1 ve S1'li kollar; 2: S2 (satir adlari daha acik; okuma_kilavuzu3.txt). Olcumler aynidir

class Ozetleyici2(object):
    """update(kare) her karede; ozet() karar aninda cagrilir -> (olcum sozlugu, metin)."""

    def __init__(self, fps, pencere_s=1.5):
        self.fps, self.P = float(fps), float(pencere_s)
        self.iz, self.kare, self.t, self.W, self.H = {}, deque(), None, 1280.0, 720.0
        self.orn, self.uyum, self.uyum_ust, self.uyum_t = deque(maxlen=500), None, None, -99.0

    # -- kare kare besleme
    def update(self, fr):
        t = float(fr.get("t", fr.get("f", 0) / self.fps))
        if self.t is not None and t <= self.t:
            t = self.t + 1.0 / self.fps
        self.t = t
        if fr.get("W") and fr.get("H"):
            self.W, self.H = float(fr["W"]), float(fr["H"])
        g, nk, yeni, gor = {}, 0, [], set()
        for o in fr.get("objs") or []:
            c, p = int(o.get("c", -1)), float(o.get("p", 0.0))
            if not 0 <= c < 80 or o["w"] <= 0 or o["h"] <= 0:
                continue
            nk += c == 0
            g[c] = max(g.get(c, 0.0), p)
            i = o.get("id")
            if i is None or i < 0 or i >= C.UNTRACKED_ID or i in gor:
                continue
            gor.add(i)
            z, b = self.iz.get(i), (t, float(o["x"]), float(o["y"]), float(o["x"] + o["w"]), float(o["y"] + o["h"]), p)
            if z is None:
                z = self.iz[i] = _Iz(c, t)
                if c == 0:
                    yeni.append((z, b))
            z.c = c
            z.k.append(b)
            z.son = t
            if c == 0 and (not z.gec or t - z.gec[-1][0] >= 0.24):
                z.gec.append((t, (b[1] + b[3]) / 2, b[4], b[4] - b[2]))
                if len(z.gec) > 1600:
                    del z.gec[:200]
                if p >= 0.5 and 1.9 < (b[4] - b[2]) / max(b[3] - b[1], 1) < 4 and not self._kenar(np.array([b]))[0]:
                    self.orn.append((b[4], b[4] - b[2], b[2]))
        for z, b in yeni:
            self._birlestir(z, b, t, gor)
        self.kare.append((t, g, nk))
        while self.kare and self.kare[0][0] < t - self.P + 1e-9:
            self.kare.popleft()
        for i in [i for i, z in self.iz.items() if t - z.son > GEC]:
            del self.iz[i]
        for z in self.iz.values():
            while z.k and z.k[0][0] < t - GEC - 1e-9:
                z.k.popleft()

    def _birlestir(self, z, b, t, gor):
        """Yeni baslayan kisi izi, az once kaybolan bir izin devami mi?"""
        en, h = None, max(b[4] - b[2], 1.0)
        for i, e in self.iz.items():
            if e is z or i in gor or e.c != 0 or e.tuk or not e.k or not 0 < t - e.son <= 1.5:
                continue
            q = e.k[-1]
            hh = max(q[4] - q[2], 1.0)
            ref = max(h, hh)
            d = np.hypot((b[1] + b[3] - q[1] - q[3]) / 2, b[4] - q[4]) / ref
            if d < 0.45 + 0.9 * (t - e.son) and 0.25 < h / hh < 2.2 and (en is None or d < en[0]):
                en = (d, e)
        if en:
            e = en[1]
            e.tuk = True
            z.k = deque(list(e.k) + list(z.k))
            z.gec = e.gec + z.gec
            z.ilk = e.ilk

    def _kenar(self, a):
        """[n] kutu goruntu kenarina degiyor mu"""
        mx, my = max(0.004 * self.W, 2), max(0.006 * self.H, 2)
        return (a[:, 1] <= mx) | (a[:, 3] >= self.W - mx) | (a[:, 2] <= my) | (a[:, 4] >= self.H - my)

    def bos(self):
        return not any(g for _, g, _ in self.kare)

    # -- olcek: sahanin kendisinden, etiketsiz ogrenilir (boy ile ayak satiri ve boy ile bas satiri arasindaki dogrular)
    def _olcek(self):
        if self.t - self.uyum_t > 4 and len(self.orn) >= 40:
            self.uyum_t, A = self.t, np.array(self.orn)
            self.uyum, self.uyum_ust = None, None
            for ad, k in (("uyum", 0), ("uyum_ust", 2)):
                a = A
                if np.std(a[:, k]) > 0.02 * self.H:
                    for _ in range(3):
                        e, b = np.polyfit(a[:, k], a[:, 1], 1)
                        r = np.abs(a[:, 1] - e * a[:, k] - b)
                        a = a[r < 2.5 * np.median(r) + 1]
                    if 0.05 < e < 2.5 and np.median(np.abs(a[:, 1] - e * a[:, k] - b) / a[:, 1]) < 0.12:
                        setattr(self, ad, (e, b))

    def _boy_px(self, y, kisiler):
        """o satirda duran kisinin piksel boyu"""
        if self.uyum:
            return max(self.uyum[0] * y + self.uyum[1], 0.03 * self.H)
        if kisiler:
            return float(np.median([k["h"] for k in kisiler]))
        return None

    def _tam_boy(self, h, w, ust):
        """Kutusu ortulme ya da goruntu kenari yuzunden kisalmis kisinin tam boyu (px): bas satirindan, yoksa kutu eninden"""
        if self.uyum_ust:
            return float(np.clip(self.uyum_ust[0] * ust + self.uyum_ust[1], 0.92 * h, 2.2 * h))
        return max(h, 2.0 * w)

    # -- kisi olcumleri
    def _kisi(self, z):
        t1, fps = self.t, self.fps
        a = np.array(z.k)
        t, w, h = a[:, 0], np.maximum(a[:, 3] - a[:, 1], 1), np.maximum(a[:, 4] - a[:, 2], 1)
        ken, pn = self._kenar(a), t >= t1 - self.P + 1e-9
        if not pn.any():
            return None
        r = {"iz": z, "a": a, "ken": ken, "son": a[-1], "kenarda": bool(ken[pn].mean() > 0.5), "yas": t1 - z.ilk}
        r["boy"] = _suren(_med3(h)[pn], 3, False) / self.H
        yk = t >= t1 - 2.0
        hk = float(np.percentile(h[yk], 70))
        r["h"] = self._tam_boy(hk, float(np.percentile(w[yk], 25)), float(np.percentile(a[yk, 2], 30)))
        r["yarim"] = hk < 0.7 * r["h"]
        # hiz: yalnizca bu iz numarasinin kareleri; once kenara degmeyen kareler, yoksa hepsi
        for ad, m in (("hiz", (t >= z.kendi - 1e-9) & ~ken), ("khiz", t >= z.kendi - 1e-9)):
            r[ad] = r[ad + "_s"] = None
            if m.sum() >= 5:
                tm, cx, cy = t[m], (a[m, 1] + a[m, 3]) / 2, (a[m, 2] + a[m, 4]) / 2
                uc = np.arange(t1, max(t1 - 2.8, tm[0] + 0.35), -0.2)
                v = _hizlar(tm, cx, cy, uc) / r["h"] * BOY
                i = np.nonzero(uc >= t1 - self.P + 0.15)[0]
                vi = v[i]
                if np.isfinite(vi).any():
                    q = np.where(np.isfinite(vi), vi, -1.0)
                    e = np.maximum(q, 0) if (q >= 0).sum() == 1 else np.r_[np.minimum(q[:-1], q[1:]), -1.0]  # iki ardisik olcumde korunan hiz
                    j = int(np.argmax(e))
                    en = float(e[j]) if e[j] > 0 else float(np.nanmin(vi))
                    ust = np.where(np.isfinite(v), v, 0) >= 0.7 * max(en, 0.3)
                    s0 = s1 = int(i[j])
                    while s0 > 0 and ust[s0 - 1]:
                        s0 -= 1
                    while s1 + 1 < len(ust) and ust[s1 + 1]:
                        s1 += 1
                    r[ad], r[ad + "_s"] = en, min(uc[s0] - uc[s1] + 0.8, uc[s0] - tm[0])
        # durus
        k5 = max(int(round(0.2 * fps)), 1)
        asp, tem = _ort(_med3(h / w), k5), ~ken
        r["sekil"] = r["pos"] = r["bas"] = r["zip"] = None
        if (tem & pn).sum() >= 3:
            q = asp[tem]
            tq = t[tem]
            pq = tq >= t1 - self.P + 1e-9
            r["pos"] = _suren(q[pq], max(int(0.2 * fps), 1), True)
            r["once"] = float(np.percentile(q, 80))
            orta = 0.5 * (r["pos"] + r["once"])
            r["pos_s"] = float((q < max(orta, r["pos"] * 1.12)).sum()) / fps
            m1 = tq >= t1 - max(self.P, 1.0)
            if m1.sum() >= 5:
                L = np.log(q[m1])
                r["sekil"] = float(np.abs(np.diff(L)).sum() / max(tq[m1][-1] - tq[m1][0], 0.25))
            # bas asagi inisi: ust kenar iner, alt kenar yerinde kalir (alttan ortulmede ust kenar inmez)
            hh = r["once_h"] = float(np.percentile(h[tem], 80))
            u, d = _ort(_med3(a[tem, 2]), k5), _ort(_med3(a[tem, 4]), k5)
            n = len(u)
            if n >= 6:
                ad = max(int(1.0 * fps), 2)
                en, ip = 0.0, np.nonzero(pq)[0]
                for j in ip[::2]:
                    i0 = max(j - ad, 0)
                    f = (u[j] - u[i0:j + 1]) - np.maximum(d[j] - d[i0:j + 1], 0)
                    en = max(en, float(f.max()))
                r["bas"] = min(en / hh, 1.0)
            # ziplama: ust ve alt kenarin birlikte inip cikmasi
            if n >= int(0.5 * fps):
                en = 0.0
                for e in np.arange(t1, t1 - self.P + 0.15, -0.25):
                    m = (tq <= e + 1e-6) & (tq >= e - 1.0)
                    if m.sum() >= int(0.5 * fps) and tq[m][-1] - tq[m][0] >= 0.5:
                        tc = tq[m] - tq[m].mean()
                        pay = max(float((tc * tc).sum()), 1e-9)
                        U, D = (_ort(x[tem][m], 3) for x in (a[:, 2], a[:, 4]))
                        U, D = (x - x.mean() - tc * float((tc * (x - x.mean())).sum()) / pay for x in (U, D))
                        o = np.where(U * D > 0, np.sign(U) * np.minimum(np.abs(U), np.abs(D)), 0.0)
                        en = max(en, float(o.max() - o.min()))
                r["zip"] = en / r["h"] * BOY
        # salinim: yumusatilmis merkez yolunun uzunlugu
        m1 = (t >= t1 - max(self.P, 1.0)) & (t >= z.kendi - 1e-9)
        r["yol"] = None
        if m1.sum() >= 6:
            c = _ort((a[m1][:, 1:3] + a[m1][:, 3:5]) / 2, k5)
            r["yol"] = float(np.hypot(*np.diff(c, axis=0).T).sum()) / max(t[m1][-1] - t[m1][0], 0.25) / r["h"] * BOY
        # bekleme
        g = np.array(z.gec)
        cx, yb = np.median(a[-max(int(0.4 * fps), 1):, 1] + a[-max(int(0.4 * fps), 1):, 3]) / 2, np.median(a[-max(int(0.4 * fps), 1):, 4])
        uz = np.nonzero(np.hypot(g[:, 1] - cx, g[:, 2] - yb) / r["h"] * BOY > YARICAP)[0]
        r["kal"] = t1 - (g[uz[-1], 0] if len(uz) else g[0, 0])
        r["x"], r["y"] = cx, yb
        return r

    def _cift(self, K):
        """-> (en yakin ikilinin uzakligi m, [uzaklik, gidip gelme hizi, sekil degisimi] en hareketli yakin ikili)"""
        t1, yak, en = self.t, None, None
        s = [k for k in K if t1 - k["son"][0] <= 0.5]
        for i in range(len(s)):
            for j in range(i + 1, len(s)):
                p, q = s[i], s[j]
                hm = (p["h"] + q["h"]) / 2.0
                d = float(np.hypot((p["son"][1] + p["son"][3] - q["son"][1] - q["son"][3]) / 2, (p["son"][2] + p["son"][4] - q["son"][2] - q["son"][4]) / 2)) / hm * BOY
                yak = d if yak is None else min(yak, d)
                if d > 1.8:
                    continue
                a, b = p["a"][p["a"][:, 0] >= t1 - max(self.P, 1.0)], q["a"][q["a"][:, 0] >= t1 - max(self.P, 1.0)]
                _, ia, ib = np.intersect1d(np.round(a[:, 0], 4), np.round(b[:, 0], 4), return_indices=True)
                if len(ia) < 8:
                    continue
                R = _ort((a[ia, 1:3] + a[ia, 3:5] - b[ib, 1:3] - b[ib, 3:5]) / 2, int(round(0.2 * self.fps)))
                sure = max(a[ia[-1], 0] - a[ia[0], 0], 0.25)
                v = float(np.hypot(*np.diff(R, axis=0).T).sum() - np.hypot(*(R[-1] - R[0]))) / sure / hm * BOY
                sek = [k["sekil"] for k in (p, q) if k["sekil"] is not None]
                if en is None or v > en[1]:
                    en = [d, v, float(np.mean(sek)) if sek else None]
        return yak, en

    def _nesneler(self, K):
        n, t1, top = max(len(self.kare), 1), self.t, {}
        for _, g, _ in self.kare:
            for c, p in g.items():
                if c:
                    k = top.setdefault(c, [0, 0.0])
                    k[0] += 1
                    k[1] = max(k[1], p)
        N, U = [], []
        olc = {}
        for z in self.iz.values():
            if z.c == 0:
                continue
            a = np.array([b for b in z.k if b[0] >= max(t1 - max(self.P, 1.0), z.kendi) - 1e-9])
            if len(a) < 3:
                continue
            ad = O.COCO80[z.c]
            h, w = float(np.median(a[:, 4] - a[:, 2])), float(np.median(a[:, 3] - a[:, 1]))
            cx, cy, yb = (a[:, 1] + a[:, 3]) / 2, (a[:, 2] + a[:, 4]) / 2, float(np.median(a[:, 4]))
            hr = self._boy_px(yb, K) or h / SINIF_BOY.get(ad, 1.0) * BOY
            sure = a[-1, 0] - a[0, 0]
            m = max(len(a) // 4, 1)
            dx, dy = cx[-m:].mean() - cx[:m].mean(), cy[-m:].mean() - cy[:m].mean()
            yol = float(np.hypot(dx, dy))
            v = yol / max(sure * (1 - m / float(len(a))), 1.0 / self.fps) / hr * BOY
            # tasiyan / binen kisi: merkez kisinin kutusunda ya da hemen yaninda
            ic, bagil = 0, 0.0
            for k in K:
                b = k["a"]
                _, ia, ib = np.intersect1d(np.round(a[:, 0], 4), np.round(b[:, 0], 4), return_indices=True)
                if len(ia) >= 3:
                    pw, ph = b[ib, 3] - b[ib, 1], b[ib, 4] - b[ib, 2]
                    pay = max(0.25 * w, 0.1 * k["h"])
                    ici = (cx[ia] > b[ib, 1] - pay) & (cx[ia] < b[ib, 3] + pay) & (cy[ia] > b[ib, 2] - 0.1 * ph) & (yb < b[ib, 4] + 0.5 * h + 0.15 * ph)
                    f = float(ici.mean())
                    if f > ic:
                        qx, qy = (b[ib, 1] + b[ib, 3]) / 2, (b[ib, 2] + b[ib, 4]) / 2
                        ic, bagil = f, float(np.hypot((cx[ia][-1] - cx[ia][0]) - (qx[-1] - qx[0]), (cy[ia][-1] - cy[ia][0]) - (qy[-1] - qy[0]))) / max(a[ia[-1], 0] - a[ia[0], 0], 0.1) / hr * BOY
            q = {"v": v if (sure >= 0.25 and len(a) >= 5) else None, "kisi": ic >= 0.5, "n": len(a), "yol": yol / max(h, w, 1)}
            if z.c not in olc or len(a) > olc[z.c]["n"]:
                olc[z.c] = q
            if v >= 2.2 and sure >= 0.08 and max(h, w) <= 0.6 * hr and yol >= 0.8 * max(h, w) and (ic < 0.6 or bagil >= 2.0) and ad not in ("bicycle", "car", "motorcycle", "truck", "bus", "skateboard"):
                U.append((ad, v, sure))
        for c, (k, p) in sorted(top.items(), key=lambda q: -q[1][0] * q[1][1])[:4]:
            m = olc.get(c, {})
            N.append({"t": O.COCO80[c], "g": round(p, 2), "s": int(round(100.0 * k / n)), "v": None if m.get("v") is None else (round(m["v"], 1) if m["v"] >= 0.5 and m["yol"] >= 0.2 else 0.0), "k": bool(m.get("kisi", False))})
        return N, sorted(U, key=lambda q: -q[1])

    # -- karar anindaki ozet
    def olcum(self):
        r1 = lambda v: round(float(v), 1)  # noqa: E731
        self._olcek()
        K = [k for k in (self._kisi(z) for z in self.iz.values() if z.c == 0 and z.k and self.t - z.son <= self.P) if k]
        n = [x[2] for x in self.kare]
        o = {"kisi": int(max(np.median(n[max(i - 1, 0):i + 2]) for i in range(len(n)))) if n else 0}
        o["nesne"], U = self._nesneler(K)
        if K:
            t = [k for k in K if k["hiz"] is not None]
            en = max(t, key=lambda k: k["hiz"]) if t else None
            if en:
                o["hiz"], o["hiz_s"] = r1(en["hiz"]), r1(min(en["hiz_s"], 3.0))
                if en["sekil"] is not None:
                    o["hiz_sekil"] = r1(en["sekil"])
                if en["yarim"]:
                    o["hiz_yarim"] = 1
            kn = [k for k in K if k["khiz"] is not None and k["kenarda"]]
            ke = max(kn, key=lambda k: k["khiz"]) if kn else None
            if ke and (en is None or ke["khiz"] > en["hiz"] + 0.8):
                o["khiz"] = r1(ke["khiz"])
            p = [k for k in K if k["pos"] is not None]
            if p:
                b = max(p, key=lambda k: (k["bas"] or 0) + max(1.7 - k["pos"], 0) + (0.3 if (k["bas"] or 0) > 0.3 and k["pos"] < 1.5 else 0))
                o["pos"], o["pos_s"], o["once"], o["bas"] = r1(b["pos"]), r1(min(b["pos_s"], 3.5)), r1(b["once"]), int(round(100 * (b["bas"] or 0)))
            z = [k["zip"] for k in K if k["zip"] is not None]
            if z:
                o["zip"] = round(max(z), 2)
            c = [k for k in K if k["sekil"] is not None and k["yol"] is not None and (k["hiz"] if k["hiz"] is not None else 9) < 0.8 and k["yas"] >= 1.0]
            if c:
                b = max(c, key=lambda k: k["sekil"] + 0.7 * k["yol"])
                o["can"], o["can_y"] = r1(b["sekil"]), r1(b["yol"])
            o["kal"] = int(round(max(k["kal"] for k in K)))
            o["boy"] = int(round(100 * min(max(k["boy"] for k in K), 1.0)))
            y, g = self._cift(K)
            if y is not None and y < 12:
                o["yakin"] = r1(y)
            if g:
                o["ck_u"], o["ck_v"], o["ck_s"] = r1(g[0]), r1(g[1]), None if g[2] is None else r1(g[2])
        if U:
            o["ucan"] = {"t": U[0][0], "v": r1(U[0][1]), "n": len(U)}
        return o

    def summary(self):
        o = self.olcum()
        return metin(o)


# ------------------------------------------------------------------ metin
def _s(v):
    return "%g" % v


J_ALAN = {"kisi": "people", "hiz": "fastest_person_m_s", "kal": "staying_in_place_s", "boy": "tallest_person_pct_of_picture"}


def json_ile(o, ozet):
    """Surum 0 (S3): olcum sozlugune S0'in JSON ozetini ekler. Sozlesme dogrulari modelin gordugu degerlerden hesaplansin diye sayisal
    alanlar ve nesneler JSON'dan alinir."""
    j = json.loads(ozet) if isinstance(ozet, str) else ozet
    o = dict(o, j=j, nesne=[{"t": n["type"], "g": n["confidence"], "s": n["seen_pct"], "v": None, "k": False} for n in j["objects"]])
    o.update({a: j[b] for a, b in J_ALAN.items() if b in j})
    o["yakin"] = j["closest_pair"]["distance_m"] if "closest_pair" in j else None
    for a in list(J_ALAN) + ["yakin"]:
        if a != "kisi" and (o.get(a) is None or J_ALAN.get(a, "closest_pair") not in j):
            o.pop(a, None)
    return o


class OzetJ(object):
    """Surum 0: S0'in JSON ozeti (ozet.py), Ozetleyici2 ile ayni arayuz"""

    def __init__(self, fps, pencere_s=1.5):
        self.z = O.Ozetleyici(fps)

    def update(self, f):
        self.z.update(f)

    def bos(self):
        return self.z.bos()

    def olcum(self):
        return {"j": json.loads(self.z.summary())}


def yeni(fps, pencere_s=1.5):
    return (OzetJ if SURUM == 0 else Ozetleyici2)(fps, pencere_s)


def metin(o, sinirlar=None, surum=None):
    """Olcum sozlugu -> modele verilen metin (surum 0: S0'in JSON'u; 1 ve 2: kisa satirlar)"""
    surum = SURUM if surum is None else surum
    if surum == 0:
        return json.dumps(dict(o["j"], **({"limits_passed": list(sinirlar)} if sinirlar else {})), separators=(", ", ": "))
    y = surum >= 2
    L = ["people: %d" % o["kisi"]]
    if o["nesne"]:
        L.append("objects: " + "; ".join("%s %s seen %d%%%s%s" % (n["t"].replace("_", " "), _s(n["g"]), n["s"], "" if n["v"] is None else (" still" if n["v"] == 0 else " %s m/s" % _s(n["v"])), "%s with a person" % ("," if y else "") if n["k"] else ", nobody with it" if y and n["v"] is not None else "") for n in o["nesne"]))
    if "hiz" in o:
        L.append("fastest person: %s m/s for %s s%s%s" % (_s(o["hiz"]), _s(o["hiz_s"]), ", shape change %s" % _s(o["hiz_sekil"]) if "hiz_sekil" in o else "", ", partly hidden" if "hiz_yarim" in o else ""))
    if "khiz" in o:
        L.append("fastest at picture edge: %s m/s" % _s(o["khiz"]))
    if "pos" in o:
        L.append("lowest posture: %s%s for %s s, before %s%s" % ("height to width " if y else "", _s(o["pos"]), _s(o["pos_s"]), _s(o["once"]), ", head drop %d%%" % o["bas"] if o["bas"] >= 12 else ""))
    if o.get("zip", 0) >= 0.08:
        L.append("%s: %s m" % ("up and down bounce" if y else "bounce", _s(o["zip"])))
    if "can" in o:
        L.append("liveliest on the spot: shape change %s, sway %s m/s" % (_s(o["can"]), _s(o["can_y"])))
    if "ck_u" in o:
        L.append("restless pair: %s m apart, back and forth %s m/s%s" % (_s(o["ck_u"]), _s(o["ck_v"]), "" if o["ck_s"] is None else ", shape change %s" % _s(o["ck_s"])))
    if "yakin" in o:
        L.append(("nearest two people: %s m apart" if y else "nearest two: %s m") % _s(o["yakin"]))
    if "kal" in o:
        L.append("longest stay%s: %d s" % (" in one place" if y else "", o["kal"]))
        L.append("tallest person: %d%%%s" % (o["boy"], " of the picture height" if y else ""))
    if "ucan" in o:
        L.append("flying object: %s %s m/s" % (o["ucan"]["t"].replace("_", " "), _s(o["ucan"]["v"])))
    if sinirlar:
        L.append("limits passed: " + "; ".join(sinirlar))
    return "\n".join(L)


# sayisal gosterim (kucuk ag ve denetimler icin)
SNF = ["bicycle", "car", "motorcycle", "skateboard", "truck", "bus", "suitcase", "backpack", "handbag", "sports_ball", "dog", "umbrella", "chair", "bench"]
ALAN = ["kisi", "hiz", "hiz_s", "hiz_sekil", "hiz_yarim", "khiz", "pos", "pos_s", "once", "bas", "zip", "can", "can_y", "ck_u", "ck_v", "ck_s", "yakin", "kal", "boy"]
YOK = {"pos": 3.0, "once": 3.0, "ck_u": 5.0, "yakin": 12.0}
AD2 = ALAN + ["%s_%s" % (s, q) for s in SNF for q in ("g", "s", "v", "k")] + ["ucan_v", "ucan_top", "nesne_diger"]


def vektor(o):
    v = [float(o[a]) if o.get(a) is not None else YOK.get(a, 0.0) for a in ALAN]
    N = {n["t"]: n for n in o["nesne"]}
    for s in SNF:
        n = N.get(s)
        v += [n["g"], n["s"] / 100.0, n["v"] if n["v"] is not None else -1.0, float(n["k"])] if n else [0.0, 0.0, 0.0, 0.0]
    u = o.get("ucan")
    return v + [u["v"] if u else 0.0, float(bool(u) and u["t"] in ("sports_ball", "frisbee")), float(sum(1 for n in o["nesne"] if n["t"] not in SNF))]


def video_ozetleri(frames, fps, adim_s=1.5):
    """frames_dense ciktisi -> [(kare, bos_mu, olcum, metin)]"""
    oz, an, out = Ozetleyici2(fps, adim_s), set(O.karar_anlari(len(frames), fps, adim_s)), []
    for i, fr in enumerate(frames):
        oz.update(fr)
        if i in an:
            b = oz.bos()
            m = {"kisi": 0, "nesne": []} if b else oz.olcum()
            out.append((i, b, m, metin(m, surum=SURUM or 1)))  # surum 0'in metni ozet.py'den gelir (s1_kos.pencereler)
    return out


if __name__ == "__main__":
    import sys
    import features as F
    fr = F.load_jsonl(sys.argv[1])
    fps = float(sys.argv[2]) if len(sys.argv) > 2 else 24.0
    for i, b, m, s in video_ozetleri(F.frames_dense(fr, max(int(d["f"]) for d in fr) + 1, fps), fps):
        print("--- %.1f s\n%s\n%s" % (i / fps, s, json.dumps(m)))
