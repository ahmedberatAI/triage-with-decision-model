# -*- coding: utf-8 -*-
"""Etiketsiz egitim penceresi uretici (S1 / Ms kollari). sanal_saha.py ile klip kurar, karttaki ozet koduyla (ozet.py)
ozetler ve her karar aninda hangi olayin surdugunu programdan bilir. Insan etiketi, test videosu ya da test skoru kullanilmaz.

  python sentetik.py uret --n 12000 --tohum 1 --out ~/proje/egitim/pencere_a.jsonl [--gercek 0.45]
Bir satir: {"sa": saha, "kl": klip, "k": karar sirasi, "bg": "sanal"|"gercek", "ev": klibe eklenen olay sayisi, "P": karar araligi (s),
            "o": olcumler (ozet2.py), "ol": {olay: karar araligi icinde surme orani}, "dw": gercek bekleme suresi (s), "x": 33 ozellik (Ms icin)}
"""
import argparse
import glob
import json
import multiprocessing as mp
import os
import time

import numpy as np

import ozet as O
import ozet2 as Z
import sanal_saha as S

KOK = os.path.expanduser("~/proje")
KIT = KOK + ("/egitim/gurultu2.npz" if os.environ.get("GENIS") == "2" else "/egitim/gurultu.npz")
#            olay            agirlik
AGIRLIK = {"kos": 3.2, "bisiklet": 2.2, "motosiklet": 1.4, "araba": 1.6, "kaykay": 1.7, "el_arabasi": 1.3, "bekle": 1.8, "dus": 2.2, "kavga": 2.2,
           "firlat": 2.2, "zipla": 1.7, "dans": 1.4, "yakin": 1.3, "kopek": 0.6, "top": 0.8, "kalabalik": 0.8}


def bekleme(s):
    """[T] sahnedeki kisilerin gercek bekleme suresinin en buyugu: o andaki yerinin 2 m cevresinde kesintisiz gecirdigi sure."""
    T, out = s.T, np.zeros(s.T)
    ad = max(int(s.fps // 4), 1)
    an = np.arange(0, T, ad)
    for k in s.kisi:
        X, Y, ic = k["X"][an], k["Y"][an], k["ic"][an]
        bas = 0
        for i in range(len(an)):
            if not ic[i]:
                bas = i + 1
                continue
            j = i
            while j > bas and np.hypot(X[j - 1] - X[i], Y[j - 1] - Y[i]) < 2.0:
                j -= 1
            # 2 m disina cikildiysa sayac oradan baslar
            d = (an[i] - an[j]) / float(s.fps)
            out[an[i]:an[i] + ad] = np.maximum(out[an[i]:an[i] + ad], d)
    return out


def arka(s, r, yog):
    """Olaysiz kalabalik: yuruyenler (tek ya da grup), duranlar, tasinan cantalar, duragan yanlis algilamalar."""
    T_s = s.T / float(s.fps)
    n = r.poisson(yog * max(T_s, 8) / 12.0)
    for _ in range(int(min(n, s.enc))):
        g = 1 + r.choice(4, p=[0.55, 0.30, 0.10, 0.05])
        S.yuru(s, grup=g, to=r.uniform(-4, T_s + 4))
    for _ in range(r.poisson(s.bekleyen)):  # sohbet eden ya da bekleyen
        S.dur(s, sure=None if r.random() < (0.75 if getattr(s, 'uzun', False) else 0.4) else r.uniform(3, 14), kisi=int(1 + r.choice(4, p=[0.35, 0.4, 0.15, 0.1])), dolas=r.uniform(0.05, 0.25), bas=r.uniform(0, T_s * 0.6))
    if r.random() < 0.6:
        for _ in range(1 + r.poisson(0.9)):
            s.hayalet_ekle()
    if r.random() < 0.22:
        for _ in range(1 + r.poisson(0.8)):
            s.yanlis_ekle(["bicycle", "skateboard", "motorcycle", "car", "sports_ball", "truck", "dog", "bird", "frisbee", "bus"][r.choice(10, p=[0.18, 0.22, 0.1, 0.12, 0.1, 0.06, 0.06, 0.06, 0.06, 0.04])])


def olay_ekle(s, r, ad):
    T_s = s.T / float(s.fps)
    if ad == "kos":
        n = 1 + r.choice(4, p=[0.72, 0.17, 0.07, 0.04])
        to, v = r.uniform(0.2, 0.8) * T_s, r.uniform(2.3, 6.8)
        if GENIS:  # insanda yurumeden kosmaya gecis yaklasik 2 m/s, olagan kosu 2,5-3,5 m/s
            v = float(np.clip(np.exp(r.normal(np.log(3.3 if AYARLI else 3.1), 0.28 if AYARLI else 0.30)), 2.1 if AYARLI else 1.9, 7.5))
        for i in range(n):
            S.kos(s, v * r.uniform(0.9, 1.1), to + i * r.uniform(0.3, 1.2))
    elif ad == "bekle":
        S.dur(s, sure=None if r.random() < 0.6 else r.uniform(12, 60), kisi=int(1 + r.choice(3, p=[0.6, 0.3, 0.1])), dolas=r.choice([r.uniform(0.05, 0.25), r.uniform(0.25, 0.75)]), bas=r.uniform(0, 0.3) * T_s)
    elif ad == "firlat":
        for _ in range(1 + r.choice(3, p=[0.7, 0.2, 0.1])):
            S.firlat(s, genis=GENIS)
    elif ad == "top":
        S.firlat(s, True)
    elif ad == "kalabalik":
        for _ in range(r.integers(6, 14)):
            S.yuru(s, grup=1 + r.integers(3), to=r.uniform(0, T_s))
    elif ad == "yakin":
        S.yakin_gec(s)
    else:
        for _ in range(1 + (r.random() < 0.15)):
            {"bisiklet": S.bisiklet, "motosiklet": S.motosiklet, "araba": S.araba, "kaykay": S.kaykay, "el_arabasi": S.el_arabasi, "dus": S.dus,
             "kavga": S.kavga, "zipla": S.zipla, "dans": S.dans, "kopek": S.kopek}[ad](s)


_K = {}
AYARLI = os.environ.get("GENIS") == "2"  # GENIS=2: yelpaze, gelistirme kameralarinin olaysiz kayitlarindaki olcum dagilimina gore ayarli (24 Aralik 13.30 kaydi)
if AYARLI:
    S.COCUK = 0.02
GENIS = bool(os.environ.get("GENIS"))  # daha genis saha yelpazesi (24 Aralik, S1'in gelistirme kumelerindeki hata cozumlemesinden sonra; ON_KAYIT.md)
ARKA = os.environ.get("ARKA", "tek")   # gercek olaysiz arka planlar. tek: ShanghaiTech'in tek numarali 7 sahnesi; hepsi: ShanghaiTech'in 13 sahnesi + Avenue


G_TITRE, G_TEMPO = (-0.5, 0.4), (-0.33, 0.2)  # GENIS=2: kutu titremesi ve yurume temposu carpanlarinin log-ortalamasi ve sapmasi


def genis_saha(s, q):
    """Sahaya gore degisen kosullar: canta tasiyanlarin payi ve cantanin gorulme orani, bekleyenler, kalabalik, olcum gurultusu. -> yogunluk, goruntu orani"""
    s.taki, s.taki_gor = float(q.uniform(0.05, 0.95)), float(q.uniform(0.15, 0.85))
    s.bekleyen = [0.05, 0.3, 1.0, 2.5][q.choice(4, p=[0.35, 0.3, 0.2, 0.15])]
    s.enc, s.gurultu = 60, float(np.exp(q.normal(0.0, 0.32)))
    if AYARLI:
        s.taki, s.taki_gor = float(q.uniform(0.05, 0.7)), float(q.uniform(0.1, 0.7))
        s.gurultu, s.tempo = float(np.exp(q.normal(*G_TITRE))), float(np.exp(q.normal(*G_TEMPO)))
        s.kipir, s.jest = float(np.exp(q.normal(-0.2, 0.4))), float(q.choice([0.0, q.uniform(0.01, 0.04), q.uniform(0.04, 0.12)], p=[0.3, 0.4, 0.3]))
        s.bekleyen, s.uzun = [0.1, 0.6, 1.8, 4.5][q.choice(4, p=[0.3, 0.3, 0.25, 0.15])], bool(q.random() < 0.35)  # uzun: istasyon girisi gibi, insanlarin uzun bekledigi yer
    yog = [0.0, q.uniform(0.3, 1.2), q.uniform(1.2, 3), q.uniform(3, 7), q.uniform(7, 14)][q.choice(5, p=[0.03, 0.32, 0.35, 0.21, 0.09] if AYARLI else [0.03, 0.27, 0.30, 0.22, 0.18])]
    return yog, float(np.exp(q.normal(0.0, 0.13)))


def _hazir(gercek):
    if "kit" not in _K:
        _K["kit"] = S.Kitaplik(KIT)
        _K["bg"] = []
        if gercek:
            if ARKA == "hepsi":
                for p in sorted(glob.glob(KOK + "/sonuclar/dumps/avenue_normal/*.jsonl")):
                    b = S.GercekArkaPlan(p, 25)
                    if b.K is not None and len(b.F) >= 25 * 8:
                        _K["bg"].append(("av_" + os.path.basename(p)[:-6], b))
            for p in sorted(glob.glob(KOK + "/sonuclar/dumps/shanghaitech_normal/*.jsonl")):
                if ARKA == "hepsi" or int(os.path.basename(p).split("_")[0]) % 2 == 1:  # yalnizca tek numarali sahneler
                    b = S.GercekArkaPlan(p, 24)
                    if b.K is not None and len(b.F) >= 24 * 8:
                        _K["bg"].append((os.path.basename(p)[:-6], b))
    return _K["kit"], _K["bg"]


ESKI = bool(os.environ.get("ESKI"))  # eski ozet (ozet.py) de yazilsin mi: yalnizca karsilastirma icin
X33 = ESKI or bool(os.environ.get("X33"))  # 33 ozellik de yazilsin mi: yalnizca Ms kolunun havuzu icin (hesabi pahali)
KLIP_SAHA = 12  # bir sahadan (ayni kamera, ayni yogunluk, ayni gurultu duzeyi) uretilen klip sayisi


def klip(a):
    tohum, i, oran, kare_iste = a
    kit, BG = _hazir(oran > 0)
    q = np.random.default_rng([tohum, 7, i // KLIP_SAHA])  # saha duzeyindeki secimler
    r = np.random.default_rng([tohum, i])
    gercek = bool(BG) and q.random() < oran
    yakin = q.random() < 0.28
    ad = [x for x in AGIRLIK if (x != "yakin" or yakin)]
    w = np.array([AGIRLIK[x] * (9.0 if x == "yakin" else 1.0) for x in ad])
    k = r.random()
    ev = [] if k < 0.30 else [ad[j] for j in r.choice(len(ad), 1 if k < 0.88 else 2, replace=False, p=w / w.sum())]
    if gercek:
        sahneler = sorted({v[:2] for v, _ in BG})
        sahne = sahneler[q.integers(len(sahneler))]
        aday = [x for x in BG if x[0][:2] == sahne]
        vid, b = aday[r.integers(len(aday))]
        fps, T, K = b.fps, int(min(r.uniform(10, 45) * b.fps, len(b.F))), b.K
        P = b.parca(r, T, q.random() < 0.5)
        s = S.Sahne(r, K, kit, T, fps)
        ev = [e for e in ev if e != "yakin"]
        s.y0 = min(K.ufuk(0.08), 0.72 * K.H)
        if GENIS:
            yog, ger = genis_saha(s, q)
            s.gurultu = 1.0
            if q.random() < 0.35:  # gercek kisilerin arasina benzetim kisileri de katilir
                arka(s, r, min(yog, 4.0) * r.uniform(0.3, 1.0))
    else:
        vid = "sanal"
        fps = [24, 25, 30, 15][q.choice(4, p=[0.35, 0.4, 0.2, 0.05])] if not GENIS else [24, 25, 30, 15, 10][q.choice(5, p=[0.28, 0.32, 0.16, 0.12, 0.12])]
        T, K, P = int(np.clip(r.lognormal(3.05, 0.5), 9, 75) * fps), S.rastgele_kamera(q, yakin), None
        s = S.Sahne(r, K, kit, T, fps)
        s.y0, s.alt, s.gurultu = min(K.ufuk(q.uniform(0.06, 0.13)), 0.72 * K.H), q.choice([0.0, 0.25, 0.6]), float(np.exp(q.normal(-0.02, 0.2)))
        yog = [0.0, q.uniform(0.3, 1.2), q.uniform(1.2, 3), q.uniform(3, 8)][q.choice(4, p=[0.04, 0.42, 0.40, 0.14])]
        if GENIS:
            yog, ger = genis_saha(s, q)
        arka(s, r, yog * r.uniform(0.6, 1.4))
    for e in ev:
        olay_ekle(s, r, e)
    dis = None
    if P is not None:  # gercek kisilerin kutulari, one gecen kisi olarak eklenen kisileri orter
        iz = {}
        for t, L in enumerate(P):
            for o in L:
                if o["c"] == 0:
                    d = iz.setdefault(o["id"], tuple(np.zeros(T) for _ in range(4)) + (np.zeros(T, bool),))
                    d[0][t], d[1][t], d[2][t], d[3][t], d[4][t] = o["x"], o["y"], o["x"] + o["w"], o["y"] + o["h"], True
        dis = list(iz.values())
    F = s.kareler(dis)
    if P is not None:
        for f, L in zip(F, P):
            f["objs"] = [dict(o, id=o["id"] + 100000) for o in L] + f["objs"]
    if GENIS and P is None:  # "kameraya cok yakin" yalnizca bunun icin eklenen kisiye degil, goruntunun %65'ini gecen herkese isaretlenir (45-65 arasi belirsiz)
        for k in s.kisi:
            s.isaretle("too_close", k["ic"] & (k["boy"] >= 0.65))
            s.isaretle("too_close_belirsiz", k["ic"] & (k["boy"] >= 0.45) & (k["boy"] < 0.65))
    if GENIS:  # goruntunun yatay orani sahadan sahaya degisir (kare olmayan piksel, mercek)
        for f in F:
            f["W"] = int(round(f["W"] * ger))
            for o in f["objs"]:
                o["x"], o["w"] = round(o["x"] * ger, 1), round(o["w"] * ger, 1)
    dw = bekleme(s)
    adim = [1.0, 1.5][int(q.random() < 0.5)]  # karar araligi = ozetin kapsadigi sure; sahaya gore
    oz, o2 = O.Ozetleyici(fps) if X33 else None, Z.Ozetleyici2(fps, adim)
    n = max(int(round(adim * fps)), 1)
    an = set(range(int(r.integers(0, n)) + int(0.8 * fps), T, n))
    out = []
    for t, f in enumerate(F):
        o2.update(f)
        if oz:
            oz.update(f)
        if t in an:
            m1 = oz.summary() if ESKI else None
            if o2.bos() or (not s.olay and not o2.kare[-1][2] and r.random() < 0.7):  # kimsenin olmadigi pencereler seyreltilir
                continue
            ol = {e: round(float(v[max(t - n + 1, 0):t + 1].mean()), 2) for e, v in s.olay.items()}
            d = {"sa": "%d_%d" % (tohum, i // KLIP_SAHA), "kl": i, "k": len(out), "bg": "gercek" if P is not None else "sanal", "vid": vid, "ev": len(ev), "P": adim, "o": o2.olcum(),
                 "ol": {e: v for e, v in ol.items() if v > 0}, "dw": round(float(dw[t]), 1), "t": t}
            if oz:
                d["x"] = [round(float(v), 4) for v in oz.x]
            if ESKI:
                d["ozet"] = m1
            out.append(d)
    if kare_iste:
        return out, F, s
    return out


def uret(a):
    t0, n = time.time(), 0
    with mp.Pool(a.jobs) as q, open(os.path.expanduser(a.out) + ".part", "w", encoding="utf-8") as f:
        for L in q.imap_unordered(klip, [(a.tohum, i, a.gercek, False) for i in range(a.n)], chunksize=8):
            for d in L:
                f.write(json.dumps(d) + "\n")
                n += 1
    os.replace(os.path.expanduser(a.out) + ".part", os.path.expanduser(a.out))
    print("klip", a.n, "pencere", n, "sure %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="k", required=True)
    u = sp.add_parser("uret")
    u.add_argument("--n", type=int, required=True)
    u.add_argument("--tohum", type=int, required=True)
    u.add_argument("--out", required=True)
    u.add_argument("--gercek", type=float, default=0.45, help="gercek (etiketsiz, olaysiz) arka plan kullanilan kliplerin orani")
    u.add_argument("--jobs", type=int, default=18)
    uret(ap.parse_args())
