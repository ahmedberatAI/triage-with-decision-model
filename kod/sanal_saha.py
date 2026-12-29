# -*- coding: utf-8 -*-
"""Sanal saha: etiketsiz egitim verisi icin iz uretici (S1 kolu).

Uc boyutlu basit bir sahnede kisiler, araclar ve nesneler hareket eder; kutulari bir kamera modeliyle goruntuye izdusurulur,
ustune gercek algilayici + izleyici gurultusu eklenir ve sonuc ds_dump bicimindeki karelere yazilir. Kareler karttaki ozet
koduyla (ozet.py) ozetlenir. Olayin ne zaman oldugu programca bilinir; insan etiketi kullanilmaz.

Gurultu kaynagi: ETIKETSIZ normal videolarin izleri (kutu titremesi, guven dizisi, kopukluk; gurultu_cikar). Olaylarin hareket
degerleri genel bilgiden alinmistir (yuruyus ~1.3 m/s, kosu 2.4-5.5 m/s, ...); test videolarindan ayarlanmamistir.
"""
import glob
import json
import math
import os

import numpy as np

import ozet as O

C = {n: i for i, n in enumerate(O.COCO80)}
G_ = 9.81


# ------------------------------------------------------------------ gurultu kitapligi (etiketsiz normal videolar)
def _yum(s, k):
    p = np.pad(s, (k // 2, k // 2), mode="edge")
    return np.convolve(p, np.ones(k) / k, "valid")[:len(s)]


def gurultu_cikar(klasorler, cikti, haric=(), yavas_s=0.75):
    """Kisi izlerinin yumusatilmis yoldan sapmalari + guven + gorulme maskesi; kisi disi izlerin guven dizileri."""
    KS, NS = [], []
    for kl, fps in klasorler:
        for p in sorted(glob.glob(os.path.join(os.path.expanduser(kl), "*.jsonl"))):
            vid = os.path.splitext(os.path.basename(p))[0]
            if vid in haric:
                continue
            T, W, H = {}, 1, 1
            for l in open(p, encoding="utf-8"):
                if not l.strip():
                    continue
                d = json.loads(l)
                W, H = d["W"], d["H"]
                for o in d["objs"]:
                    T.setdefault((o["id"], o["c"]), []).append((d["f"], o["p"], o["x"], o["y"], o["w"], o["h"]))
            for (i, c), L in T.items():
                a = np.array(L, np.float64)
                f0, n = int(a[0, 0]), int(a[-1, 0] - a[0, 0] + 1)
                var = np.zeros(n, bool)
                k = (a[:, 0] - f0).astype(int)
                var[k] = True
                t = np.arange(n)
                g = [np.interp(t, k, a[:, j]) for j in range(1, 6)]
                if c != 0:
                    if len(a) >= 2 and len(NS) < 4000:
                        NS.append((c, fps, g[0].astype(np.float32), var, float(np.median(a[:, 5])) / H, float(np.median(a[:, 4] / a[:, 5])),
                                   float(np.hypot(a[-1, 2] - a[0, 2], a[-1, 3] - a[0, 3]) / max(np.median(a[:, 5]), 1.0))))
                    continue
                if len(a) < 30 or n < 36:
                    continue
                h, w = g[4], g[3]
                cx, yb = g[1] + w / 2, g[2] + h
                yol_h = float(np.hypot(*(np.array([cx[-1] - cx[0], yb[-1] - yb[0]]) / np.median(h))) / (n / fps) * 1.7)
                ks = int(round(0.75 * fps)) | 1
                kb = min(int(round((yavas_s if yol_h < 0.35 else 0.75) * fps)), 2 * n // 3) | 1  # yavas_s: yerinde duranlarin boy ve eninde egilme, el kol hareketi ve kismi ortulme gibi saniyeler suren degisimler de kalsin
                hs = np.maximum(_yum(h, ks), 4)
                E = np.stack([(cx - _yum(cx, ks)) / hs, (yb - _yum(yb, ks)) / hs, np.log(h / np.maximum(_yum(h, kb), 4)), np.log(np.maximum(w, 1) / np.maximum(_yum(w, kb), 1))], 1)
                ic = (g[1] > 4) & (g[2] > 4) & (g[1] + w < W - 4) & (g[2] + h < H - 4)
                ic[:8] = ic[-8:] = False
                kos = np.flatnonzero(np.diff(np.r_[0, ic.astype(int), 0])).reshape(-1, 2)
                if not len(kos):
                    continue
                i0, i1 = kos[np.argmax(kos[:, 1] - kos[:, 0])]
                if i1 - i0 < 36:
                    continue
                hiz = float(np.hypot(*(np.array([cx[-1] - cx[0], yb[-1] - yb[0]]) / np.median(hs))) / (n / fps) * 1.7)
                KS.append((fps, hiz, float(np.median(h) / H), E[i0:i1].astype(np.float32), g[0][i0:i1].astype(np.float32), var[i0:i1]))
    d = {"n_k": np.array(len(KS)), "n_n": np.array(len(NS))}
    for i, (fps, hiz, hh, E, p, v) in enumerate(KS):
        d["k%d" % i], d["kp%d" % i], d["kv%d" % i], d["km%d" % i] = E, p, v, np.array([fps, hiz, hh], np.float32)
    for i, (c, fps, p, v, hh, eb, yd) in enumerate(NS):
        d["n%d" % i], d["nv%d" % i], d["nm%d" % i] = p, v, np.array([c, fps, hh, eb, yd], np.float32)
    np.savez_compressed(cikti, **d)
    return len(KS), len(NS)


class Kitaplik(object):
    def __init__(self, yol):
        z = np.load(yol)
        self.K = [(z["km%d" % i], z["k%d" % i], z["kp%d" % i], z["kv%d" % i]) for i in range(int(z["n_k"]))]
        self.N = [(z["nm%d" % i], z["n%d" % i], z["nv%d" % i]) for i in range(int(z["n_n"]))]
        h = np.array([k[0][1] for k in self.K])
        self.duran, self.yuruyen = np.nonzero(h < 0.35)[0], np.nonzero(h >= 0.5)[0]
        yasak = {C[x] for x in ("bicycle", "car", "motorcycle", "truck", "bus", "dog", "sports_ball")}
        self.hayalet = [i for i, k in enumerate(self.N) if int(k[0][0]) not in yasak and k[0][4] < 0.6]

    def kisi(self, r, T, fps, duran=False, hizli=1.0, boy=None):
        """-> sapmalar [T, 4], guven [T], gorulme [T], kopus [T] (yeni iz numarasi)"""
        E, P, V, Y, n = np.zeros((T, 4)), np.zeros(T), np.zeros(T, bool), np.zeros(T, bool), 0
        havuz, g = self.duran if duran else self.yuruyen, max(int(0.35 * fps), 2)
        while n < T:
            for _ in range(5):
                m, e, p, v = self.K[havuz[r.integers(len(havuz))]]
                if boy is None or 0.6 < m[2] / max(boy, 1e-3) < 1.7:
                    break
            i = np.arange(0, len(e), hizli * m[0] / fps)
            i = i[i < len(e) - 1].astype(int)
            if r.random() < 0.5:
                i = i[::-1]
            a, b = max(n - g, 0), min(n + len(i) - g * (n > 0), T)
            i = i[:b - a]
            w = np.ones(b - a)
            if n:
                k = min(g, b - a)
                w[:k] = (np.arange(k) + 1.0) / (g + 1)
                if r.random() < 0.30:
                    Y[n - 1] = True
            e = e[i] * (np.array([-1, 1, 1, 1]) if r.random() < 0.5 else 1)
            E[a:b] = E[a:b] * (1 - w)[:, None] + e * w[:, None]
            P[a:b] = P[a:b] * (1 - w) + p[i] * w
            V[a:b] = np.where(w > 0.5, v[i], V[a:b])
            if b <= n:
                b = n + 1
            n = b
        return E, P, V, Y

# ------------------------------------------------------------------ kamera
class Kamera(object):
    def __init__(self, W, H, fov, egim, yuk):
        self.W, self.H, self.h = W, H, yuk
        self.f = W / 2.0 / math.tan(math.radians(fov) / 2)
        self.c, self.s = math.cos(math.radians(egim)), math.sin(math.radians(egim))

    def __call__(self, X, Y, Z):
        Z = Z - self.h
        d = np.maximum(Y * self.c - Z * self.s, 0.25)
        return self.W / 2.0 + self.f * X / d, self.H / 2.0 - self.f * (Y * self.s + Z * self.c) / d, d

    def zemin(self, x, y):
        a, b = (x - self.W / 2.0) / self.f, (self.H / 2.0 - y) / self.f
        dz = -self.s + b * self.c
        t = self.h / max(-dz, 1e-3)
        return a * t, (self.c + b * self.s) * t

    def boy_px(self, y, m=1.7):
        """y satirinda duran m metrelik kisinin piksel boyu"""
        X, Y = self.zemin(self.W / 2.0, y)
        return y - float(self(np.float64(0), np.float64(Y), np.float64(m))[1])

    def ufuk(self, pay=0.045):
        """kisi boyunun goruntunun pay kadari oldugu en ust satir"""
        for y in np.linspace(0, self.H, 160):
            b = (self.H / 2.0 - y) / self.f
            if -self.s + b * self.c < -0.02 and self.boy_px(y) >= pay * self.H:
                return y
        return self.H * 0.5


def rastgele_kamera(r, yakin=False):
    W, H = [(856, 480), (640, 360), (1280, 720), (1920, 1080)][r.integers(4)]
    if yakin:
        return Kamera(W, H, r.uniform(50, 85), r.uniform(-4, 9), r.uniform(1.3, 2.4))
    for _ in range(200):
        k = Kamera(W, H, r.uniform(42, 90), r.uniform(6, 42), r.lognormal(1.35, 0.38))
        b = k.boy_px(0.75 * H) / H
        if k.ufuk() < 0.62 * H and k.boy_px(0.97 * H) < 0.95 * H and r.random() < math.exp(-0.5 * (math.log(max(b, 1e-3) / 0.31) / 0.40) ** 2):
            return k
    return Kamera(W, H, 60, 20, 4.5)


def kutu(K, X, Y, yon, boy, en, der, z0):
    """Yonlu dikdortgen prizmanin goruntu kutusu. der: yon boyunca uzunluk, en: dik yonde. Hepsi [T]."""
    c, s = np.cos(yon), np.sin(yon)
    xs, ys = [], []
    for a in (-0.5, 0.5):
        for b in (-0.5, 0.5):
            px, py = X + a * der * c - b * en * s, Y + a * der * s + b * en * c
            for z in (z0, z0 + boy):
                u, v, _ = K(px, py, z)
                xs.append(u), ys.append(v)
    xs, ys = np.stack(xs), np.stack(ys)
    return xs.min(0), ys.min(0), xs.max(0), ys.max(0)


def kutu_kisi(K, X, Y, yon, boy, en, der, z0):
    """Eliptik govdenin goruntu kutusu: der yon boyunca, en dik yonde; bas govdeden dar."""
    R = np.maximum(np.hypot(X, Y), 0.3)
    lx, ly = X / R, Y / R
    ca = np.cos(yon) * lx + np.sin(yon) * ly
    sa = np.sqrt(np.clip(1 - ca * ca, 0, 1))
    yan, on = 0.5 * np.sqrt((der * sa) ** 2 + (en * ca) ** 2), 0.5 * np.sqrt((der * ca) ** 2 + (en * sa) ** 2)
    u, _, d = K(X, Y, z0 + 0.5 * boy)
    w = yan * K.f / d
    ust = np.where(boy > 1.0, 0.35, 0.9) * on
    v = [K(X + i * lx, Y + i * ly, z)[1] for i, z in ((0.6 * on, z0), (-0.6 * on, z0), (ust, z0 + boy), (-ust, z0 + boy))]
    return u - w, np.minimum.reduce(v), u + w, np.maximum.reduce(v)


# ------------------------------------------------------------------ yardimcilar
def ou(r, T, dt, tau, sd):
    """Ornstein-Uhlenbeck dizisi (ortalamaya donen rastgele yuruyus)."""
    a = math.exp(-dt / tau)
    e = r.normal(0, sd * math.sqrt(1 - a * a), T)
    x = np.empty(T)
    x[0] = r.normal(0, sd)
    for i in range(1, T):
        x[i] = a * x[i - 1] + e[i]
    return x


def gez(r, T, dt, tau, sd):
    """Yumusak gezinme: ou dizisinin yarim saniyelik ortalamasi (konum icin; ou'nun hizi beyaz gurultudur)."""
    return _yum(ou(r, T, dt, tau, sd), int(0.5 / dt) | 1)


def tut(r, T, fps, oran, sure):
    """Iki durumlu gorulme maskesi: ortalama oran, ortalama kesintisiz gorulme suresi (s)."""
    if oran >= 0.995:
        return np.ones(T, bool)
    kapan = min(1.0 / max(sure * fps, 1.0), 1.0)
    ac = min(kapan * oran / max(1 - oran, 1e-3), 1.0)
    m, d = np.empty(T, bool), r.random() < oran
    u = r.random(T)
    for i in range(T):
        m[i] = d
        d = (u[i] >= kapan) if d else (u[i] < ac)
    return m


class Sahne(object):
    """T karelik bir klip. iz: (sinif, id[T], var[T], p[T], x0, y0, x1, y1); olay: {ad: bool[T]}; kisi: gercek durumlar."""

    def __init__(self, r, K, kit, T, fps):
        self.r, self.K, self.kit, self.T, self.fps = r, K, kit, T, fps
        self.iz, self.olay, self.kisi, self.sonid = [], {}, [], 0
        self.t = np.arange(T) / float(fps)
        self.gurultu = 1.0
        self.tempo = 1.0  # yurume hizinin sahaya gore carpani
        self.kipir, self.jest = None, 0.0  # GENIS=2: duranlarin yavas kutu degisimi carpani; saniyede jest/egilme sayisi
        self.taki, self.taki_gor, self.bekleyen, self.enc = 0.30, None, 0.14, 26  # canta tasiyanlarin payi, cantanin gorulme orani, bekleyen grup sayisi, en cok grup
        self.y0 = min(K.ufuk(r.uniform(0.06, 0.13)), 0.72 * K.H)
        self.alt = r.choice([0.0, 0.25, 0.6])  # sahneye gore: yurume yolu goruntunun alt kenarini ne siklikta keser
        Yn = 0.9 * K.h if K.h < 3 else 0.55 * K.h  # kameraya bundan yakina girilmez
        self.ymax = float(K(np.float64(0), np.float64(max(Yn, 1.2)), np.float64(0))[1])

    def yid(self):
        self.sonid += 1
        return self.sonid

    def isaretle(self, ad, m):
        self.olay[ad] = self.olay.get(ad, np.zeros(self.T, bool)) | m

    # -- yol: goruntude iki nokta arasindan sabit hizla gecis; orta noktaya to aninda varir
    def yol(self, v, to=None, sapma=0.25, kenar=True, asgari=2.5):
        r, K = self.r, self.K
        for _ in range(40):
            ya, yb = np.minimum(r.uniform(self.y0, (1.32 if r.random() < self.alt else 0.98) * K.H, 2), self.ymax)
            if kenar and r.random() < 0.5:
                xa, xb = (0.0, K.W) if r.random() < 0.5 else (K.W, 0.0)
            else:
                xa, xb = r.uniform(0.02, 0.98, 2) * K.W
            a, b = np.array(K.zemin(xa, ya)), np.array(K.zemin(xb, yb))
            L = float(np.hypot(*(b - a)))
            if asgari < L < 120:
                break
        u = (b - a) / max(L, 1e-6)
        to = r.uniform(0.15, 0.85) * self.T / self.fps if to is None else to
        s = L / 2 + (np.cumsum(v) / self.fps - (np.cumsum(v) / self.fps)[min(int(to * self.fps), self.T - 1)] if np.ndim(v) else v * (self.t - to))
        yan = sapma * np.sin(2 * np.pi * (s / max(L, 1.0) * r.uniform(0.3, 1.2) + r.random()))
        P = a[None] + u[None] * s[:, None] + np.array([-u[1], u[0]])[None] * yan[:, None]
        return P[:, 0], P[:, 1], np.full(self.T, math.atan2(u[1], u[0]))

    def yer(self, pay=0.08, yakin=1.0):
        """Goruntu icinde rastgele bir zemin noktasi."""
        x, y = self.r.uniform(pay, 1 - pay) * self.K.W, self.r.uniform(self.y0 + 0.1 * (self.K.H - self.y0), 0.95 * self.K.H * yakin)
        return self.K.zemin(x, y)

    # -- kisi
    def kisi_ekle(self, X, Y, yon, boy=1.7, en=0.5, der=0.55, z0=0.0, duran=False, hizli=1.0, buyut=(1, 1, 1, 1), guven=0.0, gor=None, ortus=0.015, gizli=False, kir=None):
        r, T = self.r, self.T
        f = lambda v: np.broadcast_to(np.asarray(v, np.float64), (T,))  # noqa: E731
        x0, y0, x1, y1 = kutu_kisi(self.K, np.asarray(X, float), np.asarray(Y, float), np.asarray(yon, float), f(boy), f(en), f(der), f(z0))
        h = np.maximum(y1 - y0, 1.0)
        E, p, var, kop = self.kit.kisi(r, T, self.fps, duran, hizli, float(np.median(h)) / self.K.H)
        E = np.clip(E * np.asarray(buyut)[None] * (self.kipir if duran and self.kipir else self.gurultu), -0.8, 0.8)
        cx, yb = (x0 + x1) / 2 + E[:, 0] * h, y1 + E[:, 1] * h
        w, h = (x1 - x0) * np.exp(E[:, 3]), h * np.exp(E[:, 2])
        # gecici ortulme: alttan, yandan ya da tam; kutu birkac karede kuculur (izleyici yumusatir)
        n = r.poisson(ortus * T / self.fps)
        for _ in range(n):
            a = int(r.integers(T))
            b = min(a + max(int(r.uniform(0.3, 1.8) * self.fps), 3), T)
            k, m = r.random(), np.zeros(T)
            m[a:b] = 1.0
            m = _yum(m, max(int(r.uniform(0.15, 0.5) * self.fps), 1) | 1)
            if k < 0.55:
                q = r.uniform(0.1, 0.45) * m
                yb = yb - q * h
                h = h * (1 - q)
            elif k < 0.8:
                q = r.uniform(0.15, 0.4) * m
                cx = cx + (0.5 if r.random() < 0.5 else -0.5) * q * w
                w = w * (1 - q)
            else:
                var[a:b] = False
        if guven:
            p = 1 / (1 + np.exp(-(np.log(np.clip(p, 0.02, 0.98) / (1 - np.clip(p, 0.02, 0.98))) + guven)))
        if gor is not None:
            var = var & gor
        var = var & (p >= 0.25)
        if kir is not None:
            kop = kop | kir
        ids = np.empty(T, np.int64)
        i, son = self.yid(), None
        for t in range(T):
            if kop[t] or (son is not None and t - son > 2.0 * self.fps and var[t]):
                i = self.yid()
            ids[t] = i
            if var[t]:
                son = t
        kx0, ky0, kx1, ky1 = cx - w / 2, yb - h, cx + w / 2, yb
        ic = self.icinde(kx0, ky0, kx1, ky1, cikis=r.uniform(0.08, 0.5))
        if not gizli:
            hz = np.hypot(np.gradient(X), np.gradient(Y)) * self.fps
            self.kisi.append({"X": np.asarray(X), "Y": np.asarray(Y), "hiz": _yum(hz, int(self.fps) | 1), "ic": ic, "var": var & ic, "boy": np.clip(np.minimum(ky1, self.K.H) - np.maximum(ky0, 0), 0, None) / self.K.H})
        self.iz.append((0, ids, var & ic, p, kx0, ky0, kx1, ky1))
        return ic

    def icinde(self, x0, y0, x1, y1, yan=None, dik=0.33, cikis=None):
        """Kutunun goruntude kalan payi: algilayici yandan yarim gorunen kisiyi genellikle gec bulur, alttan kesileni bulur."""
        yan = self.r.uniform(0.45, 0.85) if yan is None else yan
        a = np.clip(np.minimum(x1, self.K.W) - np.maximum(x0, 0), 0, None) / np.maximum(x1 - x0, 1e-6)
        b = np.clip(np.minimum(y1, self.K.H) - np.maximum(y0, 0), 0, None) / np.maximum(y1 - y0, 1e-6)
        if cikis is None or cikis >= yan:
            return (a >= yan) & (b >= dik)
        m, u = np.empty(len(a), bool), False
        for i in range(len(a)):
            u = b[i] >= dik and a[i] >= (cikis if u else yan)
            m[i] = u
        return m

    # -- kisi disi nesne
    def nesne_ekle(self, sinif, X, Y, yon, boy, en, der, z0=0.0, p=0.6, oran=0.9, sure=1.0, titreme=0.015):
        r, T = self.r, self.T
        f = lambda v: np.broadcast_to(np.asarray(v, np.float64), (T,))  # noqa: E731
        x0, y0, x1, y1 = kutu(self.K, X, Y, f(yon), f(boy), f(en), f(der), f(z0))
        ic = self.icinde(x0, y0, x1, y1)
        if sinif is None:
            return ic, np.zeros(T, bool)
        g = 1 / (1 + np.exp(-(math.log(p / (1 - p)) + ou(r, T, 1.0 / self.fps, 0.4, r.uniform(0.25, 0.6)))))
        var = tut(r, T, self.fps, oran, sure) & (g >= 0.25) & ic
        h, w = np.maximum(y1 - y0, 1), np.maximum(x1 - x0, 1)
        e = [ou(r, T, 1.0 / self.fps, 0.12, titreme) for _ in range(4)]
        cx, cy = (x0 + x1) / 2 + e[0] * w, (y0 + y1) / 2 + e[1] * h
        w, h = w * np.exp(e[2]), h * np.exp(e[3])
        ids = np.empty(T, np.int64)
        i, son = self.yid(), None
        for t in range(T):
            if son is not None and t - son > 2.0 * self.fps and var[t]:
                i = self.yid()
            ids[t] = i
            if var[t]:
                son = t
        self.iz.append((C[sinif], ids, var, g, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
        return ic, var

    def hayalet_ekle(self):
        """Etiketsiz videolarda gorulen duragan yanlis algilamalardan biri (bank, frizbi, kayak, ...)"""
        r = self.r
        m, p, v = self.kit.N[self.kit.hayalet[r.integers(len(self.kit.hayalet))]]
        n, T = len(p), self.T
        i = np.arange(0, n, m[1] / self.fps).astype(int)
        i = i[i < n]
        a = r.integers(-len(i) // 2, T)
        var, g = np.zeros(T, bool), np.zeros(T)
        for j, k in enumerate(i):
            if 0 <= a + j < T:
                var[a + j], g[a + j] = v[k], p[k]
        if r.random() < 0.4 and len(i) < T:  # tekrar eden yanlis algilama
            var, g = np.tile(v[i], T // len(i) + 1)[:T].copy(), np.tile(p[i], T // len(i) + 1)[:T].copy()
        h = m[2] * self.K.H
        w = h * m[3]
        cx, cy = r.uniform(0.03, 0.97) * self.K.W, r.uniform(self.y0, self.K.H * 0.95)
        e = [ou(r, T, 1.0 / self.fps, 0.15, 0.02 * h) for _ in range(2)]
        self.iz.append((int(m[0]), np.full(T, self.yid()), var, g, cx - w / 2 + e[0], cy - h / 2 + e[1], cx + w / 2 + e[0], cy + h / 2 + e[1]))

    def yanlis_ekle(self, sinif):
        """Kisa ve dusuk guvenli yanlis algilama (orn. bir kare 'bisiklet'); olay degildir."""
        r = self.r
        a, n = r.integers(self.T), int(r.integers(1, max(2, int(0.35 * self.fps))))
        var = np.zeros(self.T, bool)
        var[a:a + n] = True
        h = r.uniform(0.04, 0.2) * self.K.H
        w = h * r.uniform(0.7, 1.8)
        cx, cy = r.uniform(0.05, 0.95) * self.K.W, r.uniform(self.y0, self.K.H * 0.95)
        o = np.ones(self.T)
        self.iz.append((C[sinif], np.full(self.T, self.yid()), var, r.uniform(0.25, 0.45) * o, (cx - w / 2) * o, (cy - h / 2) * o, (cx + w / 2) * o, (cy + h / 2) * o))

    def ortusme(self, dis=None):
        """Ondeki kisi arkadakini orter: arkadakinin kutusu alttan ya da yandan kisalir, cok ortulurse kaybolur.
        dis: gercek arka planin kisi kutulari (kare basina liste); yalnizca orten olabilirler."""
        r, ki, T = self.r, [q for q in self.iz if q[0] == 0], self.T
        on = [(q[4].copy(), q[5].copy(), q[6].copy(), q[7].copy(), q[2].copy()) for q in ki] + [d for d in (dis or [])]
        ks = int(0.6 * self.fps) | 1
        for b, q in enumerate(ki):
            x0, y0, x1, y1, _ = on[b]
            w, h = np.maximum(x1 - x0, 1), np.maximum(y1 - y0, 1)
            alt, sol, sag = np.zeros(T), np.zeros(T), np.zeros(T)
            for a, o in enumerate(on):
                if a == b:
                    continue
                yakin = o[4] & (o[3] > y1 + 0.02 * h) & (o[0] < x1) & (o[2] > x0) & (o[1] < y1)
                if not yakin.any():
                    continue
                tam, tam2 = (0.0 if r.random() < 0.7 else r.uniform(0.5, 1.0)), (0.0 if r.random() < 0.65 else r.uniform(0.4, 1.0))  # algilayici cogu kez butun govdeyi tamamlar
                ox = np.clip((np.minimum(x1, o[2]) - np.maximum(x0, o[0])) / w, 0, 1) * yakin
                oy = np.clip((y1 - np.maximum(o[1], y0)) / h, 0, 1) * yakin
                alt = np.maximum(alt, np.where(ox >= 0.55, oy, 0) * tam)
                yn = np.where((ox > 0.15) & (ox < 0.55) & (oy > 0.4), ox, 0) * tam2
                soldan = (o[0] + o[2]) < (x0 + x1)
                sol, sag = np.maximum(sol, np.where(soldan, yn, 0)), np.maximum(sag, np.where(soldan, 0, yn))
                q[2][(oy * ox > r.uniform(0.6, 0.9)) & yakin] = False
            if alt.any() or sol.any() or sag.any():
                alt, sol, sag = (_yum(np.minimum(v, 0.55), ks) for v in (alt, sol, sag))
                q[7][:] = q[7] - alt * h
                q[4][:], q[6][:] = q[4] + sol * w, q[6] - np.minimum(sag, 0.75 - sol) * w

    # -- cikti
    def kareler(self, dis=None):
        K, F = self.K, []
        self.ortusme(dis)
        # iz numarasi karismasi: birbirine cok yaklasan iki kisi numaralarini degistirebilir
        ki = [q for q in self.iz if q[0] == 0]
        for i in range(len(ki)):
            for j in range(i + 1, len(ki)):
                d = np.hypot((ki[i][4] + ki[i][6] - ki[j][4] - ki[j][6]) / 2, ki[i][7] - ki[j][7]) / np.maximum(ki[i][7] - ki[i][5], 1)
                yak = np.nonzero((d < 0.45) & ki[i][2] & ki[j][2])[0]
                if len(yak) and self.r.random() < 0.10:
                    t = int(yak[self.r.integers(len(yak))])
                    a, b = ki[i][1][t:].copy(), ki[j][1][t:].copy()
                    ki[i][1][t:], ki[j][1][t:] = b, a
        n = [np.round(np.stack([np.clip(q[4], 0, K.W), np.clip(q[5], 0, K.H), np.clip(q[6], 0, K.W), np.clip(q[7], 0, K.H)], 1), 1) for q in self.iz]
        for t in range(self.T):
            L = []
            for q, k in zip(self.iz, n):
                if q[2][t]:
                    x0, y0, x1, y1 = k[t]
                    if x1 - x0 >= 2 and y1 - y0 >= 2:
                        L.append({"id": int(q[1][t]), "c": int(q[0]), "p": round(float(q[3][t]), 4), "x": float(x0), "y": float(y0), "w": float(x1 - x0), "h": float(y1 - y0)})
            F.append({"f": t, "t": t / float(self.fps), "W": K.W, "H": K.H, "objs": L})
        return F


# ------------------------------------------------------------------ davranislar. Her biri sahneye kisi/nesne ekler, olay araligini isaretler
COCUK = 0.05  # cocuklarin payi (GENIS=2: 0.02)


def _boy(r):
    return float(np.clip(r.normal(1.71, 0.09), 1.45, 1.95)) if r.random() > COCUK else float(r.uniform(1.1, 1.45))


def yuru(s, v=None, grup=1, to=None, taki=True):
    r = s.r
    v = float(np.clip(r.normal(1.3, 0.24), 0.5, 2.15)) * s.tempo if v is None else v
    d = np.full(s.T, v)
    if r.random() < 0.10:  # kisa duraklama
        a = r.integers(s.T)
        d[a:a + int(r.uniform(1, 6) * s.fps)] = 0.05
        d = _yum(d, int(0.5 * s.fps) | 1)
    X, Y, yon = s.yol(d, to, r.uniform(0, 0.5))
    ic = np.zeros(s.T, bool)
    for g in range(grup):
        o = r.uniform(0.5, 0.95) * g
        k = r.normal(0, 0.25) if g else 0.0
        gx, gy = X - np.sin(yon) * o + np.cos(yon) * k, Y + np.cos(yon) * o + np.sin(yon) * k
        c = s.kisi_ekle(gx + gez(r, s.T, 1 / s.fps, 1.5, 0.06), gy + gez(r, s.T, 1 / s.fps, 1.5, 0.06), yon, _boy(r), r.uniform(0.5, 0.62), r.uniform(0.55, 0.9))
        ic |= c
        if taki and r.random() < s.taki:
            tasi(s, gx, gy, yon)
    return X, Y, yon, ic


def tasi(s, X, Y, yon, sinif=None, sag=None):
    """Kisinin tasidigi canta; 'bag' olayi, cantanin gercekten gorulebildigi kareler."""
    r = s.r
    sinif = sinif or ["backpack", "handbag", "suitcase"][r.choice(3, p=[0.55, 0.38, 0.07])]
    b, e, z = {"backpack": (0.46, 0.32, 0.95), "handbag": (0.32, 0.28, 0.65), "suitcase": (0.65, 0.4, 0.0)}[sinif]
    p, oran = float(np.clip(r.beta(3.5, 3.5), 0.26, 0.9)), float(np.clip(r.beta(1.1, 1.8) if s.taki_gor is None else r.beta(3 * s.taki_gor, 3 * (1 - s.taki_gor)), 0.02, 1))
    ic, var = s.nesne_ekle(sinif, X - np.cos(yon) * 0.2, Y - np.sin(yon) * 0.2, yon, b, e, 0.25, z, p, oran, r.uniform(0.3, 2.5))
    s.isaretle("bag", ic)
    s.isaretle("bag_goruldu", var)


def jest(s):
    """Olagan duran insanin boy carpani: kol kaldirma (telefon, el sallama, sac duzeltme) ve egilme (cantaya uzanma, yaslanma). Olay degildir."""
    r, k = s.r, np.ones(s.T)
    if s.jest <= 0:
        return k
    for _ in range(r.poisson(s.jest * s.T / s.fps)):
        t0, su = r.uniform(0, s.T / s.fps), r.uniform(0.25, 1.6)
        a = r.uniform(0.04, 0.22) if r.random() < 0.4 else -r.uniform(0.06, 0.38)
        k += a / (1 + ((s.t - t0) / su) ** 4)
    return np.clip(k, 0.55, 1.25)


def dur(s, sure=None, kisi=1, dolas=0.12, bas=None, olay=None):
    """Yerinde duran ya da dolanan kisi(ler). sure None: butun klip."""
    r = s.r
    X0, Y0 = s.yer()
    a = 0 if bas is None else int(bas * s.fps)
    b = s.T if sure is None else min(a + int(sure * s.fps), s.T)
    gor = np.zeros(s.T, bool)
    gor[a:b] = True
    ic = np.zeros(s.T, bool)
    for g in range(kisi):
        X = X0 + g * r.uniform(0.5, 0.9) + gez(r, s.T, 1 / s.fps, r.uniform(1, 4), dolas)
        Y = Y0 + r.normal(0, 0.2) * (g > 0) + gez(r, s.T, 1 / s.fps, r.uniform(1, 4), dolas)
        c = s.kisi_ekle(X, Y, np.full(s.T, r.uniform(0, 6.28)) + gez(r, s.T, 1 / s.fps, 4, 0.3), _boy(r) * jest(s), r.uniform(0.5, 0.62), r.uniform(0.42, 0.62), duran=dolas < 0.3, gor=gor)
        ic |= c & gor
        if s.taki_gor is not None and gor.all() and r.random() < s.taki:
            tasi(s, X, Y, np.zeros(s.T))
    if olay:
        s.isaretle(olay, ic)
    return ic, a


def kos(s, v=None, to=None):
    r = s.r
    v = r.uniform(2.3, 6.8) if v is None else v
    X, Y, yon = s.yol(v, to, r.uniform(0, 0.4), asgari=4)
    fr = r.uniform(2.5, 3.2)
    z = r.uniform(0.03, 0.11) * np.abs(np.sin(np.pi * fr * s.t + r.uniform(0, 3)))
    der = r.uniform(0.5, 0.7) + r.uniform(0.15, 0.55) * np.abs(np.sin(np.pi * fr * s.t))
    ic = s.kisi_ekle(X, Y, yon, _boy(r) * r.uniform(0.93, 1.0), r.uniform(0.5, 0.65), der, z, hizli=r.uniform(1.2, 1.7), buyut=(1.2, r.uniform(1.0, 2.0), r.uniform(1.0, 1.6), r.uniform(1.0, 1.7)), guven=r.uniform(-0.5, 0.1))
    s.isaretle("running", ic)
    return ic


def _binici(s, X, Y, yon, boy, z0, der, v):
    r = s.r
    return s.kisi_ekle(X, Y, yon, boy, 0.5, der, z0, duran=r.random() < 0.6, buyut=(1, 0.8, 0.9, 0.9), guven=r.uniform(-0.9, 0.2), gor=tut(r, s.T, s.fps, r.uniform(0.7, 1), 1.0))


def bisiklet(s, itme=None):
    r = s.r
    itme = r.random() < 0.18 if itme is None else itme
    v = r.uniform(0.8, 1.6) if itme else r.uniform(1.9, 6.5)
    X, Y, yon = s.yol(v, None, r.uniform(0, 0.4), asgari=4)
    gz = r.random() < 0.88
    p, oran = float(np.clip(r.beta(3.2, 2.2), 0.28, 0.95)), float(np.clip(r.beta(3, 1.1), 0.08, 1))
    if itme:
        s.kisi_ekle(X, Y, yon, _boy(r), 0.5, 0.65)
        ic, _ = s.nesne_ekle("bicycle" if gz else None, X - np.sin(yon) * 0.5, Y + np.cos(yon) * 0.5, yon, 1.05, 0.5, 1.7, 0, p, oran, r.uniform(0.3, 2))
    else:
        _binici(s, X, Y, yon, r.uniform(1.35, 1.6), r.uniform(0.2, 0.4), r.uniform(0.7, 1.05), v)
        ic, _ = s.nesne_ekle("bicycle" if gz else None, X, Y, yon, r.uniform(1.0, 1.15), 0.5, 1.75, 0, p, oran, r.uniform(0.3, 2))
    s.isaretle("bicycle", ic)
    s.isaretle("bicycle_pushed" if itme else "bicycle_ridden", ic)


def motosiklet(s):
    r = s.r
    v, kick = r.uniform(2.2, 9.0), r.random() < 0.3
    X, Y, yon = s.yol(v, None, r.uniform(0, 0.3), asgari=5)
    if kick:  # ayakta surulen elektrikli scooter
        _binici(s, X, Y, yon, 1.7, 0.12, 0.6, v)
        sn, b, d = [None, "bicycle", "motorcycle", "skateboard"][r.choice(4, p=[0.35, 0.25, 0.25, 0.15])], 1.1, 1.1
        p, oran = r.uniform(0.27, 0.6), r.uniform(0.1, 0.8)
    else:
        _binici(s, X, Y, yon, r.uniform(1.25, 1.5), r.uniform(0.3, 0.5), r.uniform(0.7, 1.0), v)
        sn, b, d = ["motorcycle", "bicycle", "car", None][r.choice(4, p=[0.8, 0.09, 0.04, 0.07])], 1.15, 1.9
        p, oran = float(np.clip(r.beta(4, 2), 0.28, 0.95)), float(np.clip(r.beta(4, 1.1), 0.15, 1))
    ic, _ = s.nesne_ekle(sn, X, Y, yon, b, 0.7, d, 0, p, oran, r.uniform(0.3, 2))
    s.isaretle("motorcycle", ic)
    if kick:
        s.isaretle("e_scooter", ic)


ARAC = {"car": (1.5, 1.8, 4.4), "van": (2.1, 2.0, 5.2), "truck": (2.8, 2.4, 7.0), "bus": (3.1, 2.5, 10.5)}


def araba(s, parkli=False, olay="car"):
    r = s.r
    tur = ["car", "van", "truck", "bus"][r.choice(4, p=[0.68, 0.16, 0.12, 0.04])]
    b, e, d = ARAC[tur]
    if parkli:
        x, y = s.yer(0.0)
        X, Y, yon = np.full(s.T, x), np.full(s.T, y), np.full(s.T, r.uniform(0, 6.28))
    else:
        X, Y, yon = s.yol(r.uniform(1.0, 9.0), None, r.uniform(0, 0.4), asgari=6)
    sn = {"car": ["car", "truck"][int(r.random() < 0.08)], "van": ["car", "truck", "bus"][r.choice(3, p=[0.5, 0.35, 0.15])], "truck": ["truck", "car", "bus"][r.choice(3, p=[0.7, 0.2, 0.1])], "bus": ["bus", "truck"][int(r.random() < 0.25)]}[tur]
    ic, _ = s.nesne_ekle(sn, X, Y, yon, b, e, d, 0, float(np.clip(r.beta(5, 1.8), 0.3, 0.96)), float(np.clip(r.beta(6, 1), 0.3, 1)), r.uniform(0.6, 3))
    s.isaretle(olay, ic)


def kaykay(s):
    r = s.r
    X, Y, yon = s.yol(r.uniform(1.7, 5.2), None, r.uniform(0, 0.6), asgari=4)
    itis = 0.12 * np.clip(np.sin(2 * np.pi * s.t * r.uniform(0.4, 0.9) + r.uniform(0, 6)), 0, None)
    ic = s.kisi_ekle(X, Y, yon, _boy(r) * r.uniform(0.88, 1.0), 0.5, r.uniform(0.5, 0.8) + 2 * itis, 0.12, duran=r.random() < 0.7, buyut=(1, 0.9, 1, 1.1), guven=r.uniform(-0.4, 0.1))
    if r.random() < 0.6:
        s.nesne_ekle(["skateboard", "snowboard", "surfboard", "skis"][r.choice(4, p=[0.84, 0.06, 0.05, 0.05])], X, Y, yon, 0.14, 0.25, 0.8, 0, r.uniform(0.27, 0.7), r.uniform(0.08, 0.85), r.uniform(0.1, 0.8))
    s.isaretle("skateboarding", ic)


def el_arabasi(s):
    r = s.r
    X, Y, yon = s.yol(r.uniform(0.7, 1.6), None, r.uniform(0, 0.3), asgari=3)
    ic = s.kisi_ekle(X, Y, yon, _boy(r), 0.5, 0.7)
    sn = [None, "suitcase", "chair", "bench", "bicycle", "motorcycle", "car", "truck", "refrigerator", "handbag", "skateboard"][r.choice(11, p=[0.34, 0.2, 0.09, 0.05, 0.08, 0.05, 0.05, 0.05, 0.02, 0.04, 0.03])]
    yn = 1 if r.random() < 0.75 else -1
    a, _ = s.nesne_ekle(sn, X + yn * np.cos(yon) * 0.9, Y + yn * np.sin(yon) * 0.9, yon, r.uniform(0.9, 1.4), 0.6, r.uniform(0.7, 1.4), 0, r.uniform(0.26, 0.65), r.uniform(0.1, 0.85), r.uniform(0.1, 1.0))
    s.isaretle("hand_truck", ic | a)
    if sn in ("bicycle", "motorcycle", "car", "truck"):
        s.isaretle("belirsiz_arac", ic | a)


def kopek(s):
    r = s.r
    X, Y, yon, _ = yuru(s, taki=False)
    ic, _ = s.nesne_ekle("dog" if r.random() < 0.92 else "cat", X + np.cos(yon) * r.uniform(-1, 1.5) + gez(r, s.T, 1 / s.fps, 1, 0.3), Y + np.sin(yon) + gez(r, s.T, 1 / s.fps, 1, 0.3), yon, r.uniform(0.35, 0.7), 0.25, r.uniform(0.5, 0.95), 0, float(np.clip(r.beta(4, 2), 0.28, 0.93)), float(np.clip(r.beta(4, 1.2), 0.2, 1)), r.uniform(0.3, 2))
    s.isaretle("dog", ic)


def dus(s):
    r, n = s.r, s.T
    a = int(r.uniform(0.15, 0.8) * n)
    X, Y, yon = s.yol(r.uniform(0.3, 1.8) if r.random() < 0.8 else r.uniform(2.4, 4), a / s.fps, 0.1)
    X, Y = X.copy(), Y.copy()
    dt = r.uniform(0.35, 1.0)
    q = 1 / (1 + np.exp(-np.clip((s.t - a / s.fps - dt / 2) / (dt / 7), -50, 50)))
    kay = min(a + int(dt * s.fps), n - 1)
    X[kay:], Y[kay:] = X[kay], Y[kay]
    kal = r.uniform(1.5, 25)
    kalk = 1 / (1 + np.exp(-np.clip((s.t - a / s.fps - dt - kal) / 0.35, -50, 50))) if r.random() < 0.6 else 0 * s.t
    q = q * (1 - kalk)
    b = _boy(r)
    yon2 = yon + r.uniform(-1.2, 1.2) * q
    yat = tut(r, n, s.fps, r.uniform(0.55, 1.0), 1.0) | (q < 0.5)
    kir = np.zeros(n, bool)
    if r.random() < 0.4:
        kir[min(a + int(r.uniform(0.3, 1.2) * dt * s.fps), n - 1)] = True
    ic = s.kisi_ekle(X, Y, yon2, b * (1 - q) + r.uniform(0.3, 0.6) * q, 0.5 + 0.1 * q, 0.6 * (1 - q) + b * q, gor=yat, buyut=(1, 1, 1, 1), kir=kir)
    s.isaretle("falling", ic & (q > 0.35))


def kavga(s, kisi=None):
    r, n = s.r, s.T
    kisi = 2 + int(r.random() < 0.3) + int(r.random() < 0.1) if kisi is None else kisi
    X0, Y0 = s.yer(0.12)
    a, b = int(r.uniform(0, 0.4) * n), n
    if r.random() < 0.5:
        b = min(a + int(r.uniform(2, 12) * s.fps), n)
    cx, cy = X0 + ou(r, n, 1 / s.fps, 2.0, r.uniform(0.2, 0.7)), Y0 + ou(r, n, 1 / s.fps, 2.0, r.uniform(0.2, 0.7))
    sd, ta = r.uniform(0.12, 0.32), r.uniform(0.15, 0.45)
    aci = r.uniform(0, 6.28) + ou(r, n, 1 / s.fps, 2.5, 0.8)
    akt = np.zeros(n, bool)
    akt[a:b] = True
    ic = np.zeros(n, bool)
    for g in range(kisi):
        d = r.uniform(0.25, 0.5)
        th = aci + 2 * np.pi * g / kisi
        k = np.where(akt, 1.0, 0.15)
        ky = int(0.15 * s.fps) | 1
        X, Y = cx + d * np.cos(th) + k * _yum(ou(r, n, 1 / s.fps, ta, 1.15 * sd), ky), cy + d * np.sin(th) + k * _yum(ou(r, n, 1 / s.fps, ta, 1.15 * sd), ky)
        kol = np.where(akt, np.abs(ou(r, n, 1 / s.fps, 0.25, 0.3)), 0)
        kir = akt & (r.random(n) < 0.12 / s.fps)
        ic |= s.kisi_ekle(X, Y, th + np.pi, _boy(r) * (1 - 0.12 * np.where(akt, np.abs(ou(r, n, 1 / s.fps, 0.5, 0.8)).clip(0, 2), 0)), 0.5 + 0.3 * kol, 0.5 + kol, duran=False, buyut=(1.2, 1.2, 1.3, 1.3), gor=tut(r, n, s.fps, r.uniform(0.55, 0.95), 0.8), ortus=0.05, guven=-0.3, kir=kir)
    s.isaretle("fighting", ic & akt)


def firlat(s, top=False, genis=False):
    """Bir kisi bir nesne firlatir. top: iki kisi topla oynar (ball_play)."""
    r, n = s.r, s.T
    X0, Y0 = s.yer(0.15)
    yon = r.uniform(0, 6.28)
    T0 = [r.uniform(0.15, 0.85) * n / s.fps] if not top else list(np.arange(r.uniform(0, 2), n / s.fps, r.uniform(1.2, 2.6)))
    tek_t, egil, gk, gb = genis and not top and r.random() < 0.4, np.zeros(n), 0.15, 0.16
    if genis and not top:  # savurmanin kutuya yansimasi kisiden kisiye ve bakis acisina gore degisir
        gk, gb = r.uniform(0.1, 0.6), r.uniform(0.0, 0.28)
    if tek_t:  # ayni kisi birkac kez firlatir; arada cogu kez egilip nesneyi alir
        T0 = list(np.cumsum(np.r_[r.uniform(0.1, 0.6) * n / s.fps, r.uniform(1.4, 5.0, r.integers(1, 5))]))
        T0 = [t for t in T0 if t < n / s.fps]
        for t0, t1 in zip(T0[:-1], T0[1:]):
            if t1 - t0 > 2.0 and r.random() < 0.6:
                egil += r.uniform(0.2, 0.45) * np.exp(-0.5 * ((s.t - (t0 + t1) / 2) / r.uniform(0.25, 0.5)) ** 2)
    kol = np.zeros(n)
    boy_ = _boy(r)
    sn = ["sports_ball", "frisbee", "handbag", "backpack", "bird", "kite", "bottle", "umbrella"][r.choice(8, p=[0.46, 0.14, 0.14, 0.1, 0.05, 0.04, 0.04, 0.03])] if not top else "sports_ball"
    gz = r.random() < (0.5 if genis and not top else 0.72)
    boyut = {"handbag": 0.35, "backpack": 0.45, "umbrella": 0.5, "kite": 0.4}.get(sn, r.uniform(0.18, 0.32))
    D = r.uniform(3, 9)
    akt = np.zeros(n, bool)
    Xn, Yn, Zn, var = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n, bool)
    for j, t0 in enumerate(T0):
        yn = yon if (not top or j % 2 == 0) else yon + np.pi
        bx, by = (X0, Y0) if (not top or j % 2 == 0) else (X0 + D * np.cos(yon), Y0 + D * np.sin(yon))
        kol += np.exp(-0.5 * ((s.t - t0) / 0.16) ** 2) * (j % 2 == 0 or not top)
        vh, vz = r.uniform(3.5, 11), r.uniform(0.5, 4.5)
        if top:
            vh = D / max(r.uniform(0.6, 1.1), 0.1)
        ucus = (vz + math.sqrt(vz * vz + 2 * G_ * 1.6)) / G_
        u = s.t - t0
        m = (u >= 0) & (u <= ucus)
        z = 1.6 + vz * u - 0.5 * G_ * u * u
        Xn[m], Yn[m], Zn[m] = bx + vh * u[m] * np.cos(yn), by + vh * u[m] * np.sin(yn), np.clip(z[m], 0, None)
        var |= m
        kn = (u > ucus) & (u <= ucus + (0.5 if not top else 0.1))
        Xn[kn], Yn[kn] = bx + vh * ucus * np.cos(yn), by + vh * ucus * np.sin(yn)
        var |= kn
        akt |= (u >= -0.3) & (u <= ucus + 0.15)
    for t0, t1 in zip(T0[:-1], T0[1:]) if tek_t else ():
        if t1 - t0 < 3.0:  # kisa araliklarla suren firlatma tek olaydir
            akt |= (s.t >= t0) & (s.t <= t1)
    yu = r.random() < 0.35 and not top
    X, Y, yo = (X0 + 0.9 * (s.t - T0[0]) * np.cos(yon), Y0 + 0.9 * (s.t - T0[0]) * np.sin(yon), np.full(n, yon)) if yu else (X0 + gez(r, n, 1 / s.fps, 1.5, 0.12), Y0 + gez(r, n, 1 / s.fps, 1.5, 0.12), np.full(n, yon))
    ic = s.kisi_ekle(X, Y, yo, boy_ * (1 + gb * kol) * (1 - egil), 0.5 + gk * kol, 0.5 + r.uniform(0.3, 0.7) * kol, duran=not yu)
    if top:
        s.kisi_ekle(X0 + D * np.cos(yon) + gez(r, n, 1 / s.fps, 1.5, 0.15), Y0 + D * np.sin(yon) + gez(r, n, 1 / s.fps, 1.5, 0.15), yo + np.pi, _boy(r), 0.5, 0.55, duran=True)
    if gz:
        x0, y0, x1, y1 = kutu(s.K, Xn, Yn, np.zeros(n), np.full(n, boyut), np.full(n, boyut), np.full(n, boyut), Zn)
        p = np.clip(r.uniform(0.27, 0.75) + gez(r, n, 1 / s.fps, 0.2, 0.08), 0.05, 0.95)
        v = var & tut(r, n, s.fps, r.uniform(0.25, 0.95), 0.25) & (p >= 0.25) & s.icinde(x0, y0, x1, y1)
        s.iz.append((C[sn], np.full(n, s.yid()), v, p, x0, y0, x1, y1))
        s.isaretle("firlatma_izi", v)
    s.isaretle("ball_play" if top else "throwing", (ic | var) & akt)


def zipla(s):
    r, n = s.r, s.T
    a, k = r.uniform(0.1, 0.85) * n / s.fps, int(r.integers(1, 8))
    amp, z, akt = r.uniform(0.18, 0.55), np.zeros(n), np.zeros(n, bool)
    t0 = a
    for _ in range(k):
        A = amp * r.uniform(0.8, 1.15)
        d = 2 * math.sqrt(2 * A / G_)
        u = s.t - t0
        m = (u >= 0) & (u <= d)
        z[m] = A * 4 * (u[m] / d) * (1 - u[m] / d)
        akt |= (u >= -0.15) & (u <= d + 0.1)
        t0 += d + r.uniform(0.12, 0.7)
    v = 0.0 if r.random() < 0.65 else r.uniform(0.8, 2.0)
    if v:
        X, Y, yon = s.yol(v, a, 0.2)
    else:
        x, y = s.yer()
        X, Y, yon = x + gez(r, n, 1 / s.fps, 1.5, 0.1), y + gez(r, n, 1 / s.fps, 1.5, 0.1), np.full(n, r.uniform(0, 6.28))
    com = np.clip(-np.gradient(z) * s.fps, 0, None)
    ic = s.kisi_ekle(X, Y, yon, _boy(r) * (1 - 0.05 * np.clip(com, 0, 2)) + 0.12 * (z > 0.1), 0.5 + 0.2 * (z > 0.1), 0.5 + r.uniform(0, 0.3) * (z > 0.05), z, duran=not v)
    s.isaretle("jumping", ic & akt)


def dans(s):
    r, n = s.r, s.T
    X0, Y0 = s.yer(0.12)
    a = int(r.uniform(0, 0.4) * n)
    akt = np.zeros(n, bool)
    akt[a:a + int(r.uniform(3, 40) * s.fps)] = True
    k = np.where(akt, 1.0, 0.1)
    fr = r.uniform(0.7, 2.0)
    sal = np.sin(2 * np.pi * fr * s.t + r.uniform(0, 6))
    X, Y = X0 + k * (0.25 * sal + ou(r, n, 1 / s.fps, 1.0, 0.3)), Y0 + k * ou(r, n, 1 / s.fps, 1.0, 0.3)
    kol = k * (r.uniform(0.2, 0.55) * np.abs(np.sin(np.pi * fr * s.t)) + np.abs(ou(r, n, 1 / s.fps, 0.4, 0.2)))
    ic = s.kisi_ekle(X, Y, ou(r, n, 1 / s.fps, 1.2, 1.5) * k, _boy(r) * (1 + 0.08 * k * sal), 0.5 + kol, 0.5 + 0.7 * kol, 0.05 * k * np.abs(sal), duran=False, buyut=(1, 1, 1.1, 1.1))
    s.isaretle("dancing", ic & akt)


def yakin_gec(s):
    """Kameraya cok yakin gecen kisi. Olay, gorunen boyun goruntunun %65'ini gectigi kareler; %45-65 arasi belirsiz."""
    r, K = s.r, s.K
    b_, v = _boy(r), r.uniform(0.25, 1.4)
    for _ in range(40):  # goruntunun buyuk bolumunu kaplayan bir uzaklik secilir
        d = r.uniform(0.7, 4.5)
        u0, v0, u1, v1 = (float(np.ravel(q)[0]) for q in kutu_kisi(K, np.array([0.0]), np.array([d]), np.array([0.0]), np.array([b_]), np.array([0.5]), np.array([0.6]), np.array([0.0])))
        pay = (min(v1, K.H) - max(v0, 0)) / K.H
        if pay >= (0.66 if r.random() < 0.8 else 0.45):
            break
    to = r.uniform(0.2, 0.8) * s.T / s.fps
    yn = 1 if r.random() < 0.5 else -1
    if r.random() < 0.4:  # yaklasip duran, sonra giden
        dur_s = r.uniform(2, 12)
        u = np.where(s.t < to, s.t - to, np.where(s.t < to + dur_s, 0.0, s.t - to - dur_s))
        X, Y = yn * v * u + gez(r, s.T, 1 / s.fps, 1.5, 0.08), d + 0.5 * np.abs(v * u) + gez(r, s.T, 1 / s.fps, 1.5, 0.05)
    else:
        X, Y = yn * v * (s.t - to), d + 0.15 * v * (s.t - to) * r.uniform(-1, 1)
    n0 = len(s.kisi)
    s.kisi_ekle(X, np.maximum(Y, 0.7), np.full(s.T, 0.0 if yn > 0 else np.pi), b_, 0.5, 0.6, guven=0.3)
    b = s.kisi[n0]
    s.isaretle("too_close", b["ic"] & (b["boy"] >= 0.65))
    s.isaretle("too_close_belirsiz", b["ic"] & (b["boy"] >= 0.45) & (b["boy"] < 0.65))


# ------------------------------------------------------------------ gercek arka plan: etiketsiz normal videodan bir parca
class GercekArkaPlan(object):
    """Etiketsiz normal videonun izleri + yaklasik kamera (kisi kutularinin boyu ile yeri arasindaki dogrudan)."""

    def __init__(self, yol, fps):
        self.F, self.fps = [json.loads(l) for l in open(yol, encoding="utf-8") if l.strip()], fps
        self.W, self.H = self.F[0]["W"], self.F[0]["H"]
        y, h = [], []
        for d in self.F[::5]:
            for o in d["objs"]:
                if o["c"] == 0 and o["p"] >= 0.5 and 1.8 < o["h"] / max(o["w"], 1) < 4 and o["y"] + o["h"] < 0.985 * self.H and o["x"] > 3 and o["x"] + o["w"] < self.W - 3:
                    y.append(o["y"] + o["h"]), h.append(o["h"])
        self.K = None
        if len(y) >= 60 and np.std(y) > 0.03 * self.H:
            y, h = np.array(y), np.array(h)
            for _ in range(3):
                a, b = np.polyfit(y, h, 1)
                e = np.abs(h - a * y - b)
                k = e < 2.5 * np.median(e) + 1
                y, h = y[k], h[k]
            if 0.05 < a < 1.2:
                yh, f = -b / a, self.W / 2.0 / math.tan(math.radians(60) / 2)
                egim = math.degrees(math.atan((self.H / 2.0 - yh) / f))
                yuk = 1.7 / a
                if 1.2 < yuk < 25 and -5 < egim < 60:
                    # egik kamerada boy ~ cos(egim) kadar kisalir: yuksekligi kutularin ortancasina gore duzelt
                    for _ in range(6):
                        K = Kamera(self.W, self.H, 60, max(egim, 0.5), yuk)
                        o = np.median([K.boy_px(q) for q in np.percentile(y, [20, 50, 80])] / np.percentile(a * y + b, [20, 50, 80]))
                        yuk *= float(np.clip(o, 0.7, 1.4))
                    self.K = K

    def parca(self, r, T, ayna):
        a = int(r.integers(0, max(len(self.F) - T, 0) + 1))
        P = []
        for t, d in enumerate(self.F[a:a + T]):
            L = [dict(o, x=(self.W - o["x"] - o["w"]) if ayna else o["x"]) for o in d["objs"]]
            P.append(L)
        return P
