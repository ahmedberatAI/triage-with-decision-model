# -*- coding: utf-8 -*-
"""Olaysiz videolarda yanlis uyari: kol basina saatte kac dakika ve kac uyari. S1 icin kamera ayrimi: arka plani egitimde gorulen (tek
numarali) ve hic gorulmeyen (cift numarali) ShanghaiTech sahneleri ile Avenue ayri verilir. Etiket gerekmez: videolarin hepsi olaysizdir.
  python yanlis_uyari.py --kol S1=S1 Ms2=Ms2 ...   (ad = sonuclar/pc/<kume>_<dosya>.jsonl ya da .npz)
"""
import argparse
import glob
import json
import os

import numpy as np

import common as C
import etiketsiz_kos as EK
import s0_kos as S0

PC = os.path.join(C.SONUC, "pc")
ESKI = ["R0", "C", "C-T", "S0", "S0+", "KD", "D", "R", "M"]


def kol_oku(onek, tanim, T, fps, gecikme_ms=1098.0, adim_s=1.5):
    """tanim: ad=dosya[@aralik s[,gecikme ms]] -> ad, {vid: [T, K]}. Dosya: sonuclar/pc/<onek>_<dosya>.npz ya da .jsonl"""
    ad, y = tanim.split("=")
    y, _, r = y.partition("@")
    r = [float(v) for v in r.split(",")] if r else [adim_s]
    yol = os.path.join(PC, "%s_%s" % (onek, y))
    if os.path.exists(yol + ".npz"):
        q = np.load(yol + ".npz")
        return ad, {v: q[v] for v in q.files}
    return ad, S0.s0_skor(yol + ".jsonl", T, int(round((r[1] if len(r) > 1 else gecikme_ms) / 1000.0 * fps)), int(round(r[0] * fps)))[0]


def yukle(ds, kollar, gecikme_ms=1098.0, adim_s=1.5, eski=ESKI):
    """-> {kol: {vid: [T, K]}}, {vid: T}, fps"""
    n = ds + "_normal"
    fps = C.get_dataset_cfg(ds)["fps"]
    gk = int(round(gecikme_ms / 1000.0 * fps))
    z = np.load(os.path.join(EK.KOK, "%s_R0.npz" % n))
    T = {v: len(z[v]) for v in z.files}
    S = {}
    for k in eski:
        y = os.path.join(EK.KOK, "%s_%s.npz" % (n, k))
        if os.path.exists(y):
            q = np.load(y)
            S[k] = {v: q[v] for v in q.files}
    if "S0" in eski:
        S["S0"], _ = S0.s0_skor(os.path.join(PC, "%s_S0_secim.jsonl" % n), T, gk, int(round(1.5 * fps)))
        S["S0+"] = {v: EK.toplam_kural(s) for v, s in S["S0"].items()}
        S["KD"], _ = EK.kademeli(S["C"], S["S0"], fps)
    for e in kollar:
        ad, S[ad] = kol_oku(n, e, T, fps, gecikme_ms, adim_s)
        if ad[:2] in ("S1", "S2", "S3", "S4"):  # S1 -> KD1, S2 -> KD2
            S["KD" + ad[1:]], _ = EK.kademeli(S["C"], S[ad], fps)
    return S, T, fps


def oran(S, V, fps, n_boot=2000):
    a = np.array([[(S[v].max(1) >= 0.5).sum(), len(S[v]), len(C.runs(S[v].max(1) >= 0.5))] for v in V], float)
    pk = np.random.RandomState(0).randint(0, len(V), (n_boot, len(V)))
    b = a[pk].sum(1)
    return 60 * a[:, 0].sum() / a[:, 1].sum(), np.percentile(60 * b[:, 0] / b[:, 1], [2.5, 97.5]), a[:, 2].sum() / (a[:, 1].sum() / fps / 3600.0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--kol", nargs="*", default=[])
    ap.add_argument("--gecikme-ms", type=float, default=1098)
    ap.add_argument("--json")
    a = ap.parse_args()
    out = {}
    for ds in ("shanghaitech", "avenue"):
        S, T, fps = yukle(ds, a.kol, a.gecikme_ms)
        ch = C.get_dataset_cfg(ds)["cats"]
        G = [("tek sahneler (egitim arka plani)", [v for v in T if int(v[:2]) % 2]), ("cift sahneler (gorulmemis)", [v for v in T if int(v[:2]) % 2 == 0]),
             ("cift, 02 haric", [v for v in T if int(v[:2]) % 2 == 0 and v[:2] != "02"])] if ds == "shanghaitech" else [("Avenue (gorulmemis)", sorted(T))]
        for ad, V in G:
            print("\n%s: %d video, %.1f dakika\n| Kol | Yanlış uyarı dk/saat | Uyarı/saat | En çok |\n|---|---|---|---|" % (ad, len(V), sum(T[v] for v in V) / fps / 60))
            for k, s in S.items():
                m, g, u = oran(s, V, fps)
                t = np.zeros(len(ch))
                for v in V:
                    q = s[v].max(1) >= 0.5
                    t += np.bincount(s[v].argmax(1)[q], minlength=len(ch)) / float(fps)
                out["%s | %s" % (ad, k)] = [m] + g.tolist() + [u]
                print("| %s | %.1f [%.1f–%.1f] | %.0f | %s |" % (k, m, g[0], g[1], u, ", ".join("%s %.0f s" % (ch[i], t[i]) for i in np.argsort(-t)[:4] if t[i] > 0)))
    if a.json:
        C.save_json(os.path.expanduser(a.json), out)
