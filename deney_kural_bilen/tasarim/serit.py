# -*- coding: utf-8 -*-
"""3_mimari 3.2, 3.5, 3.6: aday (A) ve guclu (T) sinirlar, uc serit, esikler. Esikler yalniz iki gelistirme sahasinin olaysiz kaydindan bulunur;
etiket okunmaz.
  python serit.py sinir                          -> sinir.json (A ve B_G = 4'teki T; istem sozcukleri bunlara bagli)
  python serit.py kos U0|U1|U2|U3 [--h-kapali]   -> esik_<kol>.json, ../karar/<kume>_<kol>.npz ({vid: [T, tur]}, uyari <=> >= 0,5)
U0: yalniz G. U1: G + H + Y, model lojit/<kume>.jsonl ({vid, f, lg}). U2: U1, model kayitli S30. U3: U1, model kararlari yarim video kaydirilmis.
--h-kapali: H seridi kapanir, payi G'ye gecer (bayrak cevirme sinamasi basarisiz olursa)."""
import argparse
import functools
import json
import os

import ortak as O
import numpy as np
import kanit as KN

BUTCE, PAY = 10.0, {"G": 4.0, "H": 3.0, "Y": 3.0}
EPS = 1e-6
NESNE_TUR = ("hand_truck", "left_bag")  # sozlesmelerde kurali olmayan, nesneye bagli turler
SINIR = os.path.join(O.BU, "sinir.json")


def izgara(a, b, adim=0.05):
    return [round(a + i * adim, 2) for i in range(int(round((b - a) / adim)) + 1)]


def dk(m):
    return 60.0 * float(np.mean(m))


# ------------------------------------------------------------------ sinirlar
@functools.lru_cache(None)
def _olaysiz():
    return [np.concatenate([x for x, _ in KN.oku(k).values()]).astype(float) for k in O.OLAYSIZ]


def _en_kucuk(ad, hangi, bas, butce):
    for t in izgara(bas, 6.0):
        if np.mean([dk(Z[:, KN.NO[ad], hangi] >= t - EPS) for Z in _olaysiz()]) <= butce + 1e-9:
            return t
    return float("inf")


@functools.lru_cache(None)
def guclu(bg):
    """T_j: x_temiz >= T_j suresi en cok bg / 12 dk/saat; hazir sinirin altina inmez"""
    return {r: _en_kucuk(r, 1, 1.0, bg / len(KN.KURAL)) for r in KN.HEPSI}


def sinir_bul():
    T = guclu(PAY["G"])
    return {"A": {r: min(_en_kucuk(r, 0, 0.7, 3.0), T[r]) for r in KN.HEPSI}, "T": T}


def sinir():
    with open(SINIR) as f:
        return json.load(f)


# ------------------------------------------------------------------ pencereler
def adim(k):
    return max(int(round(O.PENCERE_S * O.fps(k))), 1)


def adaylar(x, f, n, tur, A):
    """K: pencerede x_tum >= A olan sozlesme turleri"""
    w = x[max(f - n + 1, 0):f + 1]
    return [t for t in tur if t in KN.NO and w[:, KN.NO[t], 0].max() >= A[t] - EPS]


def acik_mi(K, tur, nesne):
    return bool(K) or (any(t in NESNE_TUR for t in tur) and any(n["s"] >= 30 for n in nesne))


# ------------------------------------------------------------------ model kararlari
def lojit_yolu(k, kol):
    return os.path.join(O.PC, k + "_S30.jsonl") if kol == "U2" else os.path.join(O.LOJIT, k + ".jsonl")


def _lse(z):
    m = z.max()
    return float(m + np.log(np.exp(z - m).sum()))


def kararlar(k, kol):
    """-> {vid: [(f, Λ_H, H turu, Λ_Y, Y turu)]}; pencere kapaliysa ya da logit yoksa Λ = None"""
    tur, V, yok = O.turler(k), {}, 0
    if kol == "U0":
        return V
    L = {}
    for d in O.satirlar(lojit_yolu(k, kol)):
        if "vid" in d:
            L[(d["vid"], d["f"])] = d["lg"]
        elif "turler" in d:
            assert d["turler"] == tur, (k, "tur sirasi")
    for d in O.satirlar(os.path.join(O.GIRDI, k + ".jsonl")):
        y = (d["f"], None, -1, None, -1)
        if d["acik"]:
            a = (d["vid"], d["f"])
            if a not in L:
                raise SystemExit("acik pencerenin logiti yok: %s %s" % (k, a))
            if L[a] is None:
                yok += 1
            else:
                lg = np.asarray(L[a], float)
                assert len(lg) == 1 + len(tur), (k, a, len(lg))
                i = [tur.index(t) for t in d["K"]]
                z = lg[1:]
                y = (d["f"], _lse(z[i]) - lg[0] if i else None, i[int(np.argmax(z[i]))] if i else -1, _lse(z) - lg[0], int(np.argmax(z)))
        V.setdefault(d["vid"], []).append(y)
    for v, D in V.items():
        D.sort()
        if kol == "U3":  # karar izgarasi ayni kalir; kararin tamami (acik/kapali dahil) yarim video kayar
            n = len(D)
            V[v] = [(D[i][0],) + D[(i + n // 2) % n][1:] for i in range(n)]
    if yok:
        print("%s %s: logiti bos acik pencere %d" % (k, kol, yok), flush=True)
    return V


class Kume(object):
    """Bir kumenin esikten bagimsiz girdileri: x_temiz ve karelere yayilmis model kararlari"""

    def __init__(self, k, kol):
        self.k, self.tur, self.X = k, O.turler(k), {v: x[:, :, 1].astype(float) for v, (x, _) in KN.oku(k).items()}
        self.j = [(i, t, KN.NO[t]) for i, t in enumerate(self.tur) if t in KN.NO]
        V, g = kararlar(k, kol), int(round(O.GECIKME_S * O.fps(k)))
        self.M = {v: yay(V.get(v, []), len(x), g) for v, x in self.X.items()}

    def g_maske(self, T):
        return np.concatenate([np.any([x[:, j] >= T[t] - EPS for _, t, j in self.j], axis=0) for x in self.X.values()])

    def lam(self, i):
        return np.concatenate([m[:, i] for m in self.M.values()])

    def puan(self, T, th, ty):
        return {v: puanla(x, self.M[v], self.j, len(self.tur), T, th, ty) for v, x in self.X.items()}


def yay(D, T, g):
    """Karar, pencere sonundan g kare sonra gecerli olur, sonrakinin gecerli olmasina kadar surer -> [T, 4]: Λ_H, H turu, Λ_Y, Y turu (-inf: yok)"""
    m = np.tile([-np.inf, -1.0, -np.inf, -1.0], (T, 1))
    for f, lh, h, ly, y in D:
        m[min(f + g, T):] = (-np.inf if lh is None else lh, h, -np.inf if ly is None else ly, y)
    return m


def _sig(d):
    """σ(d); d >= 0 <=> >= 0,5 (float32'ye yuvarlaninca da)"""
    s = 1.0 / (1.0 + np.exp(-np.clip(d, -40, 40)))
    return np.where(np.isneginf(d), 0.0, np.where(d >= 0, np.maximum(s, 0.5), np.minimum(s, 0.4999)))


def puanla(x, m, J, n, T, th, ty):
    """-> [T, tur]. En yuksek deger = max(G, H, Y); tur: once G, sonra H, sonra Y"""
    G = np.zeros((len(x), n))
    for i, t, j in J:
        if np.isfinite(T[t]):
            G[:, i] = (x[:, j] > 0) * _sig(np.where(x[:, j] >= T[t] - EPS, 1.0, -1.0) * np.abs(4 * np.log(np.maximum(x[:, j], 1e-9) / T[t])))
    H, Y = _sig(m[:, 0] - th), _sig(m[:, 2] - ty)
    S, r = G.copy(), np.arange(len(x))
    hi, yi = m[:, 1].astype(int), m[:, 3].astype(int)
    for s, i in ((H, hi), (Y, yi)):
        q = i >= 0
        S[r[q], i[q]] = np.maximum(S[r[q], i[q]], s[q])
    p = S.max(1)
    sec = np.where(G.max(1) >= 0.5, G.argmax(1), np.where(H >= 0.5, hi, np.where(Y >= 0.5, yi, S.argmax(1))))
    S = np.minimum(S, (p * (1 - 1e-4))[:, None])
    S[r, sec] = p
    return S.astype(np.float32)


# ------------------------------------------------------------------ esikler
def esik_bul(kol, h_kapali=False):
    """Yalniz olaysiz gelistirme kaydi. g: uc seridin birlesimi ortalama 10 dk/saati asmayan en buyuk carpan (adim 0,1)"""
    Q = [Kume(k, kol) for k in O.OLAYSIZ]
    pg, ph, py = (BUTCE, 0.0, 0.0) if kol == "U0" else (PAY["G"] + PAY["H"], 0.0, PAY["Y"]) if h_kapali else (PAY["G"], PAY["H"], PAY["Y"])
    LH, LY = [q.lam(0) for q in Q], [q.lam(2) for q in Q]

    def teta(L, b):
        if b == 0:
            return float("inf")
        for t in izgara(-20, 20):
            if np.mean([dk(l >= t) for l in L]) <= b + 1e-9:
                return t
        return float("inf")

    def dene(g):
        T, th, ty = guclu(round(pg * g, 4)), teta(LH, ph * g), teta(LY, py * g)
        M = [(q.g_maske(T), lh >= th, ly >= ty) for q, lh, ly in zip(Q, LH, LY)]
        return {"g": g, "T": T, "theta_H": th, "theta_Y": ty, "dk_saat": [round(dk(a | b | c), 2) for a, b, c in M],
                "dk_saat_G_H_Y": [[round(dk(s), 2) for s in m] for m in M]}, np.mean([dk(a | b | c) for a, b, c in M])
    i, (e, u) = 10, dene(1.0)
    if u > BUTCE:
        while u > BUTCE and i > 1:
            i -= 1
            e, u = dene(round(i * 0.1, 1))
    else:
        while i < 600:
            y, v = dene(round((i + 1) * 0.1, 1))
            if v > BUTCE:
                break
            i, e = i + 1, y
    e.update(kol=kol, h_kapali=h_kapali, kaynak=O.OLAYSIZ, butce=BUTCE)
    return e


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="k", required=True)
    sp.add_parser("sinir")
    q = sp.add_parser("kos")
    q.add_argument("kol", choices=["U0", "U1", "U2", "U3"])
    q.add_argument("--h-kapali", action="store_true")
    q.add_argument("--kume", nargs="+", default=O.KUMELER)
    a = ap.parse_args()
    if a.k == "sinir":
        s = sinir_bul()
        with open(SINIR, "w") as f:
            json.dump(s, f, indent=1)
        for r in KN.HEPSI:
            print("%-14s A %.2f  T %.2f" % (r, s["A"][r], s["T"][r]))
        return
    e = esik_bul(a.kol, a.h_kapali)
    with open(os.path.join(O.BU, "esik_%s.json" % a.kol), "w") as f:
        json.dump(e, f, indent=1)
    print(json.dumps(e))
    for k in a.kume:
        S = Kume(k, a.kol).puan(e["T"], e["theta_H"], e["theta_Y"])
        np.savez_compressed(os.path.join(O.KARAR, "%s_%s.npz" % (k, a.kol)), **S)
        print("yazildi", k, a.kol, "video", len(S), flush=True)


if __name__ == "__main__":
    main()
