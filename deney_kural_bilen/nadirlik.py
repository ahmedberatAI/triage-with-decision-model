# -*- coding: utf-8 -*-
"""T1 ve T2 (KAYIT.md): nadirlik toplami. Etiket okunmaz. Tablolar yalniz iki gelistirme sahasinin olaysiz kaydindan.
  python nadirlik.py T1 | T2       T2: model tarafi tasarim/lojit/<kume>.jsonl"""
import json, os, sys
import numpy as np
import kural_bilen_pc_kos as KB
from kural_bilen_pc_kos import C, K, S1, SON, r0, kol_oku
import etiketsiz_deger as D0  # noqa: F401
DEV = ("shanghaitech", "avenue"); KUME = ["shanghaitech", "shanghaitech_normal", "avenue", "avenue_normal", "ucsd", "ucsd_normal", "behave", "caviar", "caviar_normal"]
TABAN = 1e-3
tur = lambda k: list(K.sozlesme_yukle(k.replace("_normal", ""))["alerts"]); fps = lambda k: C.get_dataset_cfg(k.replace("_normal", ""))["fps"]


def model_puani(kol, k):
    """kare basina 1 - P(uyari yok), 1,098 s gecikmeyle"""
    T = {v: len(s) for v, s in r0(k).items()}
    if kol == "T1":
        return {v: s.max(1) for v, s in kol_oku(k, "S30=S30", T, fps(k))[1].items()}
    y = os.path.join(KB.BU, "tasarim", "lojit", k + ".jsonl"); z = os.path.join(SON, "%s_YENI.jsonl" % k); n = len(tur(k))
    with open(z, "w", encoding="utf-8") as f:
        f.write(json.dumps({"kol": "YENI", "turler": tur(k)}) + "\n")
        for l in open(y, encoding="utf-8"):
            d = json.loads(l); p = np.zeros(n) if d["lg"] is None else S1.uyari(S1.olasilik(np.array([d["lg"]], float)))[0]
            f.write(json.dumps({"vid": d["vid"], "f": d["f"], "T": d["T"], "p": [round(float(x), 5) for x in p], "ms": None, "lg": d["lg"]}) + "\n")
    return {v: s.max(1) for v, s in kol_oku(k, "x=YENI", T, fps(k))[1].items()}


def tablo(A):
    """A: saha basina puan dizisi -> puan icin 'olaysiz kayitta en az bu kadar' orani (sahalar esit agirlikta)"""
    A = [np.sort(np.asarray(a, np.float64)) for a in A]
    return lambda x: np.clip(np.mean([1 - np.searchsorted(a, x, side="left") / len(a) for a in A], 0), TABAN, 1)


def main(kol):
    N = {d: r0(d + "_normal") for d in DEV}; TB = {}
    for t in sorted({t for d in DEV for t in tur(d)}):
        TB[t] = tablo([np.concatenate([s[:, tur(d).index(t)] for s in N[d].values()]) for d in DEV if t in tur(d)])
    MN = {d: model_puani(kol, d + "_normal") for d in DEV}; QM = tablo([np.concatenate(list(MN[d].values())) for d in DEV])
    def puan(k):
        M, o = model_puani(kol, k), {}
        for v, s in r0(k).items():
            Q = np.stack([-np.log(TB[t](s[:, j])) if t in TB else np.zeros(len(s)) for j, t in enumerate(tur(k))], 1)
            o[v] = (Q, -np.log(QM(M[v])))
        return o
    P = {k: puan(k) for k in KUME}
    top = lambda k: np.concatenate([q.max(1) + m for q, m in P[k].values()])
    for e in np.arange(0, 14, .01):
        d = [60 * float((top(x + "_normal") >= e).mean()) for x in DEV]
        if np.mean(d) <= 10: break
    print(kol, "esik %.2f, olaysiz %.1f / %.1f dk/saat" % (e, d[0], d[1]), "| tablosu olmayan turler:", sorted({t for k in KUME for t in tur(k)} - set(TB)))
    for k in KUME:
        o = {}
        for v, (q, m) in P[k].items():
            s = np.zeros(q.shape, np.float32); j = q.argmax(1); s[np.arange(len(q)), j] = 1 / (1 + np.exp(-(q.max(1) + m - e))); o[v] = s
        np.savez_compressed(os.path.join(SON, "%s_%s.npz" % (k, kol)), **o)
        print(" ", k, "uyarida gecen %.1f dk/saat" % (60 * np.mean(np.concatenate([s.max(1) >= .5 for s in o.values()]))))


if __name__ == "__main__": main(sys.argv[1])
