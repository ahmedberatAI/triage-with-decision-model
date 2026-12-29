# -*- coding: utf-8 -*-
"""Karma kol (SH): her karede calisan kucuk ag (Ms) + olay gudumlu karar modeli (S1). Hicbir adimda insan etiketi kullanilmaz.

* Hizli katman (Ms) her karede uyari olasiligi verir. Aday uyari surerken karar modeli bosaldikca yeniden cagrilir; aday yokken
  1,5 s'de bir cagrilir (yavas ve hizli katmanin bilmedigi uyarilar icin).
* Uyari skoru, hizli katmanin o andaki yargisi ile modelin son yargisinin lojistik birlesimidir. Birlesimin alti katsayisi
  sentetik kliplerde bulunur.
* Kartta GPU ortaktir: model karar verirken yeni kareler bekler, karar bitince TOPLA saniyede islenir. Bu yuzden kare sirasinda
  modelin yargisi hemen sonraki karede hazirdir, ama o karelerin skoru gec ortaya cikar (duvar()). Ikisi de benzetilir.
  python karma.py klip --kume shanghaitech --n 480 --tohum 24        -> ~/proje/egitim/karma_<kume>.jsonl  (sentetik ayar klipleri)
  python karma.py hazir --kume shanghaitech shanghaitech_normal ...  -> sonuclar/pc/<kume>_karma.jsonl     (gercek izler)
  python karma.py model --ek ek.safetensors --kol S1 [--dosya ...]   -> model yargilari (<...>_karma_<kol>.jsonl)
  python karma.py birlestir --kol S1 --ad SH                         -> katsayilar + sonuclar/pc/<kume>_SH.npz
"""
import argparse
import glob
import json
import multiprocessing as mp
import os
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

import common as C
import features as F
import izin as IZ
import mlp_np as M
import ozet2 as Z

PC, EGT = os.path.join(C.SONUC, "pc"), os.path.expanduser("~/proje/egitim")
AG = os.path.join(EGT, os.environ.get("KARMA_AG", "ms"))  # hizli katmanin aglari. SH: ms; SH2: genis/ms_g3
P0, ESIK, SERVIS, TOPLA = 1.5, 0.2, 1.1, 0.2  # s; aday esigi; modelin bir karar suresi ve bekleyen karelerin islenmesi (kart kayitlari: 1,098 s ve 0,20 s)


def zamanla(f, fps, servis=SERVIS, p0=P0, esik=ESIK):
    """f: [T] hizli katmanin uyari olasiligi -> karar kareleri (nedensel; model ayni anda tek karar verir)"""
    n, g, an, son = int(round(p0 * fps)), max(int(np.ceil((servis + TOPLA) * fps)), 1), [], -1
    for t in range(len(f)):
        if an and t < an[-1] + g:
            continue
        if t - son >= n or (f[t] >= esik and t + 1 >= 0.5 * fps):
            an.append(t)
            son = t
    return an


def isle(fr, fps, ag, servis=SERVIS, izin=lambda P: P):
    """Izler -> hizli skorlar [T, K+1], karar kareleri ve metinleri"""
    P = izin(ag.forward(F.compute_features(fr, fps=fps)))
    an = zamanla(1.0 - P[:, 0], fps, servis)
    oz, L, s = Z.yeni(fps, P0), [], set(an)
    for t, f in enumerate(fr):
        oz.update(f)
        if t in s:
            L.append([t, None if oz.bos() else Z.metin(oz.olcum())])
    return P, L


def _yaz(v, P, L, **ek):
    return json.dumps(dict({"vid": v, "T": len(P), "hizli": np.round(P, 4).tolist(), "karar": L}, **ek)) + "\n"


def _gercek(a):
    p, fps, y, servis, ds = a
    fr = F.load_jsonl(p)
    vid = os.path.splitext(os.path.basename(p))[0]
    fr = F.frames_dense(fr, max(int(d["f"]) for d in fr) + 1, fps)
    return _yaz(vid, *isle(fr, fps, M.MLP.load(y), servis, lambda P: IZ.olasilik(ds, vid, P)), fps=fps)


def hazir(a):
    for k in a.kume:
        ds = k.replace("_normal", "")
        fps, y = C.get_dataset_cfg(ds)["fps"], os.path.join(AG, "%s_Ms.json" % ds)
        with mp.Pool(a.jobs) as q, open(os.path.join(PC, "%s_karma%s.jsonl" % (k, a.ek)), "w", encoding="utf-8") as f:
            f.writelines(q.imap(_gercek, [(p, fps, y, a.servis, ds) for p in sorted(glob.glob(os.path.join(C.SONUC, "dumps", k, "*.jsonl")))]))
        print(k, "hazir", flush=True)


def _klip(a):
    """Sentetik klip: hizli skorlar + karar metinleri + kare basina dogru (programin bildigi)"""
    import s1_kucuk as SK
    import sentetik as SE
    ds, tohum, i, servis = a
    _, fr, s = SE.klip((tohum, i, 0.4, True))
    fps, cats = s.fps, C.get_dataset_cfg(ds)["cats"]
    P, L = isle(fr, fps, M.MLP.load(os.path.join(AG, "%s_Ms.json" % ds)), servis)
    dw, T = SE.bekleme(s), len(fr)
    y = np.zeros((T, len(cats)), np.float32)
    o = {"nesne": []}
    bg = "gercek" if any(q["id"] >= 100000 for f in fr[:3] for q in f["objs"]) else "sanal"
    for t in range(T):
        w = {"ol": {e: float(v[t]) for e, v in s.olay.items() if v[t] > 0}, "dw": float(dw[t]), "bg": bg}
        o["boy"] = 100.0 * max([min(q["h"], fr[t]["H"]) for q in fr[t]["objs"] if q["c"] == 0] or [0]) / fr[t]["H"]
        for j, c in enumerate(cats):
            v = SK.TUR[c](w, o)
            y[t, j] = -1 if v is None else v
    return _yaz("%d_%d" % (tohum, i), P, L, fps=fps, y=np.round(y, 2).tolist())


def klip(a):
    for ds in a.kume:
        with mp.Pool(a.jobs) as q, open(os.path.join(EGT, "karma_%s%s.jsonl" % (ds, a.ek)), "w", encoding="utf-8") as f:
            f.writelines(q.imap_unordered(_klip, [(ds, a.tohum, i, a.servis) for i in range(a.n)], chunksize=4))
        print(ds, "klip", a.n, flush=True)


def oku(y):
    with open(y, encoding="utf-8") as f:
        return [json.loads(l) for l in f]


def model(a):
    """Her karar metni icin S1 yargisi: [kare, p(uyari yok), p(tur)...]"""
    import karar as K
    import pc_kos as PK
    import s1_kos as S1
    m = PK.ac(a.ek)
    for y in a.dosya:
        ds = os.path.basename(y).replace("karma_", "").split("_")[0].split(".")[0]
        V, t0 = oku(y), time.time()
        J = [(i, t, x) for i, v in enumerate(V) for t, x in v["karar"] if x is not None]
        s = K.sozlesme_yukle(a.sozlesme or ds)
        p = S1.olasilik(S1.skorla_izinli(m, ds, s, [V[i]["vid"] for i, _, _ in J], [x for _, _, x in J], P0, S1.tipik(ds, P0) or "" if a.tipik else "", a.duzen))
        out = {}
        for (i, t, _), q in zip(J, p):
            out.setdefault(V[i]["vid"], []).append([t] + [round(float(v), 5) for v in q])
        with open(y.replace(".jsonl", "_%s.json" % a.kol), "w", encoding="utf-8") as f:
            json.dump(out, f)
        print(a.kol, os.path.basename(y), "karar", len(J), "sure %.0f s" % (time.time() - t0), flush=True)


def lo(p):
    p = np.clip(p, 1e-3, 1 - 1e-3)
    return np.log(p / (1 - p))


def yumusat(x, fps, tau=0.4):
    a, out = 1 - np.exp(-1.0 / (tau * fps)), np.empty_like(x)
    s = x[0]
    for t in range(len(x)):
        s = s + a * (x[t] - s)
        out[t] = s
    return out


def ozellik(v, R, servis=SERVIS):
    """-> X [T, 5] (hizli simdi, hizli yumusatilmis, model, karar anindaki hizli, 1), var [T] (model yargisi geldi mi), m [T, K]"""
    P, fps, T = np.array(v["hizli"]), v["fps"], v["T"]
    f = 1.0 - P[:, 0]
    a, b = lo(f), lo(yumusat(f, fps))
    m, fd, var, tur = np.zeros(T), np.zeros(T), np.zeros(T, bool), np.zeros((T, P.shape[1] - 1))
    D = {int(r[0]): r[1:] for r in R}
    for t, x in v["karar"]:  # goruntu bos ise model cagrilmaz: uyari yok
        p = D.get(int(t), [1.0] + [0.0] * tur.shape[1])
        s = t + 1  # sonraki kareler modeli bekler (kare sirasi); beklemenin bedeli duvar() ile eklenir
        m[s:], fd[s:], var[s:], tur[s:] = lo(1.0 - p[0]), b[t], True, p[1:]
    return np.stack([a, b, m, fd, np.ones(T)], 1), var, tur, P[:, 1:]


def duvar(T, karar, fps, servis=SERVIS):
    """[T] duvar saatindeki her kare aninda gecerli olan (skoru en son cikmis) kare; -1: henuz yok"""
    cik, g, c = np.arange(T, dtype=float), servis * fps, TOPLA * fps
    for t, x in karar:
        if x is not None:
            j = np.arange(t + 1, min(T, int(t + g + c) + 1))
            cik[j] = np.maximum(cik[j], t + g + c * (j - t) / (g + c))
    return np.searchsorted(np.maximum.accumulate(cik), np.arange(T) + 1e-6, side="right") - 1


def lojistik(X, y, w, l2=1.0, adim=40):
    b = np.zeros(X.shape[1])
    for _ in range(adim):
        p = 1 / (1 + np.exp(-np.clip(X @ b, -30, 30)))
        g = X.T @ (w * (p - y)) + l2 * np.r_[b[:-1], 0]
        H = (X * (w * p * (1 - p))[:, None]).T @ X + l2 * np.diag(np.r_[np.ones(len(b) - 1), 1e-6])
        d = np.linalg.solve(H, g)
        b -= d
        if np.abs(d).max() < 1e-6:
            break
    return b


def ayarla(ds, kol, ek="", servis=SERVIS):
    """Birlesim katsayilari yalnizca sentetik kliplerden. Kare agirligi: her klip esit."""
    V = oku(os.path.join(EGT, "karma_%s%s.jsonl" % (ds, ek)))
    with open(os.path.join(EGT, "karma_%s%s_%s.json" % (ds, ek, kol)), encoding="utf-8") as f:
        R = json.load(f)
    A, B = [], []
    for v in V:
        y = np.array(v["y"])
        q = np.where((y >= 0.5).any(1), 1.0, np.where((y < 0).any(1) | (y > 0).any(1), np.nan, 0.0))
        X, var, _, _ = ozellik(v, R.get(v["vid"], []), servis)
        for L, m in ((A, var), (B, ~var)):
            k = m & np.isfinite(q)
            if k.any():
                L.append((X[k], q[k], np.full(k.sum(), 1.0 / v["fps"])))
    c1 = lojistik(*[np.concatenate([x[i] for x in A]) for i in range(3)])
    XB, yB, wB = [np.concatenate([x[i] for x in B]) for i in range(3)]
    c0 = np.zeros(5)
    c0[[0, 1, 4]] = lojistik(XB[:, [0, 1, 4]], yB, wB)
    H = [np.concatenate([x[i] for x in A + B]) for i in range(3)]  # Msy: modelsiz karsilastirma kolu (hizli katman + yumusatma)
    h0 = np.zeros(5)
    h0[[0, 1, 4]] = lojistik(H[0][:, [0, 1, 4]], H[1], H[2])
    return c1, c0, h0


def uygula(v, R, c1, c0, servis=SERVIS):
    X, var, tm, th = ozellik(v, R, servis)
    s = 1 / (1 + np.exp(-np.clip(np.where(var, X @ c1, X @ c0), -30, 30)))
    t = (max(c1[0] + c1[1], 0) * th + max(c1[2], 0) * tm).argmax(1)
    out = np.zeros(th.shape, np.float32)
    out[np.arange(len(s)), t] = s
    j = duvar(len(s), v["karar"], v["fps"], servis)
    return np.where(j[:, None] >= 0, out[np.maximum(j, 0)], 0).astype(np.float32)


def birlestir(a):
    ay = {}
    y = os.path.join(PC, "karma_%s.json" % a.ad)
    if os.path.exists(y):  # daha once islenen kumelerin katsayilari korunur
        ay = C.load_json(y)
    for ds in a.kume:
        c1, c0, h0 = ayarla(ds, a.kol, a.ek, a.servis)
        ay[ds] = {"model_varken": c1.round(3).tolist(), "model_yokken": c0.round(3).tolist(), "yalniz_hizli": h0.round(3).tolist()}
        print(ds, "katsayi [hizli, hizli yumusak, model, karar anindaki hizli, sabit]", c1.round(2).tolist(), "| model yargisi yokken", c0.round(2).tolist())
        for k in (ds, ds + "_normal"):
            if not os.path.exists(os.path.join(PC, "%s_karma%s.jsonl" % (k, a.ek))):  # BEHAVE'in olaysiz kaydi yok
                continue
            V = oku(os.path.join(PC, "%s_karma%s.jsonl" % (k, a.ek)))
            with open(os.path.join(PC, "%s_karma%s_%s.json" % (k, a.ek, a.kol)), encoding="utf-8") as f:
                R = json.load(f)
            np.savez_compressed(os.path.join(PC, "%s_%s.npz" % (k, a.ad)), **{v["vid"]: uygula(v, R.get(v["vid"], []), c1, c0, a.servis) for v in V})
            np.savez_compressed(os.path.join(PC, "%s_Msy%s.npz" % (k, a.ek.replace("_", ""))), **{v["vid"]: uygula(dict(v, karar=[]), [], c1, h0, a.servis) for v in V})
            sn = sum(v["T"] / v["fps"] for v in V)
            print(k, "video", len(V), "dakikada karar %.1f" % (60 * sum(len(v["karar"]) for v in V) / sn), "modelin mesguliyeti %%%.0f" % (100 * a.servis * sum(1 for v in V for _, x in v["karar"] if x is not None) / sn))
    C.save_json(os.path.join(PC, "karma_%s.json" % a.ad), ay)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="k", required=True)
    for ad in ("klip", "hazir", "model", "birlestir"):
        q = sp.add_parser(ad)
        q.add_argument("--kume", nargs="+", default=["shanghaitech", "avenue"] if ad != "hazir" else ["shanghaitech", "shanghaitech_normal", "avenue", "avenue_normal"])
        q.add_argument("--jobs", type=int, default=16)
        q.add_argument("--ek" if ad != "model" else "--agirlik", default="")
        q.add_argument("--servis", type=float, default=SERVIS)
        if ad == "klip":
            q.add_argument("--n", type=int, default=480)
            q.add_argument("--tohum", type=int, default=24)
        if ad == "model":
            q.add_argument("--dosya", nargs="+", required=True)
            q.add_argument("--duzen", default="yeni")
            q.add_argument("--tipik", action="store_true")
            q.add_argument("--sozlesme")
        if ad in ("model", "birlestir"):
            q.add_argument("--kol", required=True)
        if ad == "birlestir":
            q.add_argument("--ad", required=True)
    a = ap.parse_args()
    if a.k == "model":
        a.ek = os.path.expanduser(a.agirlik) or None
    {"klip": klip, "hazir": hazir, "model": model, "birlestir": birlestir}[a.k](a)
