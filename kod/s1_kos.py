# -*- coding: utf-8 -*-
"""S1 kolunun kosusu (PC): iz dokumu -> yeni ozet (ozet2.py) -> karar modeli + egitilmis ek -> uyari skorlari. Etiket okumaz.

  python s1_kos.py ozet --adim-s 1.5                         -> sonuclar/pc/<kume>_ozet2_1.5.jsonl (dort kume)
  python s1_kos.py kos --kume shanghaitech shanghaitech_normal avenue avenue_normal --ek ek.safetensors --kol S1 [--tipik] [--sozlesme ad]
Cikti: sonuclar/pc/<kume>_<kol>.jsonl (s0_kos.py bicimi). p: uyari skoru (1 - P(uyari yok)) en olasi ture yazilir, digerleri kendi
olasiligidir; lg: ham harf logitleri.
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
import karar as K
import ozet2 as Z

PC = os.path.join(C.SONUC, "pc")
KUMELER = ["shanghaitech", "shanghaitech_normal", "avenue", "avenue_normal"]


def _ozet(a):
    p, fps, adim_s = a
    fr = F.load_jsonl(p)
    n = max(int(d["f"]) for d in fr) + 1
    v = os.path.splitext(os.path.basename(p))[0]
    return [{"vid": v, "f": f, "T": n, "bos": bool(bos), "o": o, "ozet": m} for f, bos, o, m in Z.video_ozetleri(F.frames_dense(fr, n, fps), fps, adim_s)]


def ozet_yolu(kume, adim_s):
    return os.path.join(PC, "%s_ozet2_%g.jsonl" % (kume, adim_s))


def ozetle(a):
    for k in a.kume:
        P = sorted(glob.glob(os.path.join(C.SONUC, "dumps", k, "*.jsonl")))
        fps = C.get_dataset_cfg(k.replace("_normal", ""))["fps"]
        with mp.Pool(a.jobs) as q:
            L = [w for x in q.map(_ozet, [(p, fps, a.adim_s) for p in P], chunksize=1) for w in x]
        with open(ozet_yolu(k, a.adim_s), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(w) + "\n" for w in L)
        print(k, "video", len(P), "pencere", len(L), "bos", sum(w["bos"] for w in L), flush=True)


def pencereler(kume, adim_s):
    with open(ozet_yolu(kume, adim_s), encoding="utf-8") as f:
        W = [json.loads(l) for l in f]
    if Z.SURUM == 0:  # S3: metin, S0'in JSON ozetidir (ayni kareler)
        with open(os.path.join(C.SONUC, "etiketsiz", "%s_ozet.jsonl" % kume), encoding="utf-8") as f:
            J = {(d["vid"], d["f"]): d for d in map(json.loads, f) if "f" in d}
        eksik = 0
        for w in W:
            d = J.get((w["vid"], w["f"]))
            eksik += d is None
            w["bos"] = d is None or bool(d["bos"])
            if not w["bos"]:
                w["o"] = Z.json_ile(w["o"], d["ozet"])
        assert eksik <= 0.03 * len(W), (kume, "JSON ozeti eksik", eksik, len(W))
    return W


def tipik(kume, adim_s):
    """Sahanin olaysiz kayitlarindan tipik degerler (etiketsiz)"""
    import s1_veri as V
    return V.tipik_metni([w["o"] for w in pencereler(kume.replace("_normal", "") + "_normal", adim_s) if not w["bos"]])


def istem(s, adim_s, ek="", duzen="yeni"):
    """-> onek metni, (olcum metni -> dal parcalari). Egitimdekiyle ayni bicim (s1_egit.hazir)."""
    onek = K.onek_metni2(s, adim_s, ek)
    if duzen == "yeni":
        return onek, lambda o: (o + K.SORU2, "")
    import s1_egit as E
    onek, soru = E.eski_duzen(onek)
    return onek, lambda o: (o + "\n</state>\n\n", soru)


def skorla(m, s, metinler, adim_s, ek="", duzen="yeni", jeton=9000):
    """-> [N, 1 + tur] logit"""
    import torch
    onek, dal = istem(s, adim_s, ek, duzen)
    D = [tuple(m.belirtec(x) if x else [] for x in dal(o)) for o in metinler]
    na, out = len(s["alerts"]) + 1, None
    out = np.zeros((len(D), na), np.float32)
    sira = sorted(range(len(D)), key=lambda i: len(D[i][0]))
    with torch.inference_mode():
        P, i = m.onek(m.belirtec(onek)), 0
        while i < len(sira):
            j = i + 1
            while j < len(sira) and (j - i + 1) * (len(D[sira[j]][0]) + len(D[sira[j]][1])) <= jeton:
                j += 1
            out[sira[i:j]] = m.dal(P, [D[q] for q in sira[i:j]])[:, :na].float().cpu().numpy()
            i = j
    return out


def skorla_izinli(m, ds, s, vidler, metinler, adim_s, ek="", duzen="yeni"):
    """skorla; kamera basina izinli turleri cikarilmis sozlesmeyle. Izinli turun logiti -99 (olasiligi 0)."""
    lg = np.full((len(metinler), len(s["alerts"]) + 1), -99.0, np.float32)
    for iz, sr in IZ.gruplar(ds, vidler).items():
        si, yer = IZ.sozlesme(s, iz)
        lg[np.ix_(sr, [0] + [y + 1 for y in yer])] = skorla(m, si, [metinler[i] for i in sr], adim_s, ek, duzen)
        if iz or len(sr) < len(metinler):
            print("izinli", iz, "pencere", len(sr), flush=True)
    return lg


def olasilik(lg):
    p = np.exp(lg - lg.max(1, keepdims=True))
    return p / p.sum(1, keepdims=True)


def uyari(p):
    """[N, 1 + tur] olasilik -> [N, tur] uyari skoru"""
    s = p[:, 1:].copy()
    s[np.arange(len(s)), s.argmax(1)] = 1.0 - p[:, 0]
    return s


def kos(a, m=None):
    import pc_kos as PK
    m = m or PK.ac(a.ek)
    for k in a.kume:
        ds = k.replace("_normal", "")
        s = K.sozlesme_yukle(a.sozlesme or ds)
        ek = tipik(k, a.adim_s) or "" if a.tipik else ""
        W = pencereler(k, a.adim_s)
        D = [w for w in W if not w["bos"]]
        t0 = time.time()
        lg = skorla_izinli(m, ds, s, [w["vid"] for w in D], [Z.metin(w["o"]) for w in D], a.adim_s, ek, a.duzen)
        S = {(w["vid"], w["f"]): (x, l) for w, x, l in zip(D, uyari(olasilik(lg)), lg)}
        kim = {"model": os.path.basename(PK.MODEL), "sozlesme": a.sozlesme or ds, "duzen": "s1 " + a.duzen, "turler": list(s["alerts"]), "adim_s": a.adim_s, "tipik": bool(ek), "ozet_surum": Z.SURUM, "ek": os.path.basename(a.ek) if a.ek else None, "nerede": "PC"}
        y = os.path.join(PC, "%s_%s.jsonl" % (k, a.kol))
        with open(y + ".part", "w", encoding="utf-8") as f:
            f.write(json.dumps(kim) + "\n")
            for w in W:
                x, l = S.get((w["vid"], w["f"]), (np.zeros(len(s["alerts"])), None))
                f.write(json.dumps({"vid": w["vid"], "f": w["f"], "T": w["T"], "p": [round(float(v), 5) for v in x], "ms": None, "lg": None if l is None else [round(float(v), 3) for v in l]}) + "\n")
        os.replace(y + ".part", y)
        print(a.kol, k, "pencere", len(W), "dolu", len(D), "uyarili pencere %.3f" % np.mean([x.max() >= 0.5 for x, _ in S.values()]), "sure %.0f s" % (time.time() - t0), flush=True)
    return m


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="k", required=True)
    o, q = sp.add_parser("ozet"), sp.add_parser("kos")
    for x in (o, q):
        x.add_argument("--kume", nargs="+", default=KUMELER)
        x.add_argument("--adim-s", type=float, default=1.5)
    o.add_argument("--jobs", type=int, default=16)
    q.add_argument("--ek")
    q.add_argument("--kol", required=True)
    q.add_argument("--tipik", action="store_true")
    q.add_argument("--sozlesme")
    q.add_argument("--duzen", default="yeni", choices=["yeni", "eski"])
    a = ap.parse_args()
    {"ozet": ozetle, "kos": kos}[a.k](a)
