# -*- coding: utf-8 -*-
"""Xavier'de yaygin etiketsiz yontemler ile bizim kollar, ayni videolar, ayni olculer (ON_KAYIT.md, 24 Aralik).
python yaygin_tablo.py [ONYUKLEME]   -> tablo: esik (olaysiz kayitta ortalama <= 10 dk/saat), olay F1'i, yanlis uyari, kare AUC, R0'a gore fark ve aralik"""
import os
import sys

import numpy as np

import common as C
import esit_butce as EB
import temiz_test as TT
from kare_auc import auc, yum

KUME = ("shanghaitech", "avenue")
AD = {"H": "Hareket algilama", "R0": "Hazir kurallar (DeepStream)", "R0A": "Sahada ayarlanan kurallar", "NK": "Tek sinif (normal hareket)", "OK": "Kare tahmini agi",
      "C": "BIZIM: LLM'in yazdigi kurallar", "S0+": "BIZIM: karar modeli, egitimsiz", "S4": "BIZIM: karar modeli, egitilmis", "SC0": "BIZIM: kurallar + egitimsiz model", "SC4": "BIZIM: kurallar + egitilmis model"}
SABIT = ("R0", "R0A")


def esik(m, B=10.0):
    """m: olaysiz puan dizileri (kume basina); en dusuk esik ki ortalama uyari suresi <= B dk/saat"""
    for e in np.arange(1, 100) / 100.0:
        if np.mean([60 * (x >= e).mean() for x in m]) <= B:
            return e
    return 0.99


def main(boot=2000):
    ek = [k for k in AD if k not in ("R0", "C", "S0+") and all(os.path.exists(os.path.join(C.SONUC, "pc", "%s_%s.%s" % (d, k, u))) or
          os.path.exists(os.path.join(C.SONUC, "pc", "%s_%s.jsonl" % (d, k))) for d in KUME for u in ("npz",))]
    A, kol = {}, [k for k in AD if k in ek or k in ("R0", "C", "S0+")]
    for d in KUME:
        S, N = (EB.yukle(d, o, [], ek_kol=["%s=%s" % (k, k) for k in ek]) for o in (d, d + "_normal"))
        A[d] = (S, N, TT.etiket(d, {v: len(s) for v, s in S["R0"].items()}), C.get_dataset_cfg(d)["fps"])
    kam = lambda d, v: v[:2] if d == "shanghaitech" else "a"  # noqa: E731
    sonuc = {}
    for kip in ("ortak", "kamera"):
        G, satir = {}, {}
        for k in kol:
            M = {d: {v: s.max(1) for v, s in A[d][1][k].items()} for d in KUME}
            e0 = 0.5 if k in SABIT else esik([np.concatenate(list(M[d].values())) for d in KUME])
            f = []
            for d in KUME:
                S, N, E, fps = A[d]
                if kip == "ortak" or k in SABIT:
                    es = lambda v: e0  # noqa: E731
                else:
                    T = {q: esik([np.concatenate([x for v, x in M[d].items() if kam(d, v) == q])]) for q in {kam(d, v) for v in M[d]}}
                    es = lambda v: T[kam(d, v)]  # noqa: E731
                G[k, d] = np.concatenate([TT.bolum_sayim(E[v]["anom"], E[v]["anom"], S[k][v].max(1) >= es(v), fps, E[v].get("belirsiz")) for v in sorted(E)])
                o = TT.olc(G[k, d].sum(0))
                y = np.concatenate([np.asarray(E[v]["anom"])[:len(S[k][v])] > 0 for v in sorted(E)])
                a = 100 * auc(y, np.concatenate([yum(np.asarray(S[k][v], float).max(1)[:len(E[v]["anom"])], 0.5 * fps) for v in sorted(E)]))
                f.append((o[0], 60 * np.concatenate([M[d][v] >= es(v) for v in M[d]]).mean(), a))
            satir[k] = (e0, f)
        r = np.random.RandomState(0)
        B = {k: np.zeros((boot, 2)) for k in kol}
        for j, d in enumerate(KUME):
            n = len(G[kol[0], d])
            ix = r.randint(0, n, (boot, n))
            for k in kol:
                c = G[k, d][ix].sum(1)
                B[k][:, j] = [TT.olc(x)[0] for x in c]
        print("\n== esik: %s ==" % ("butun kameralara ortak" if kip == "ortak" else "kamera basina"))
        print("%-36s %5s | F1 ST / AV / ort | olaysiz yanlis dk/saat ST / AV | AUC ST / AV | ort F1 - R0 [%%95]" % ("kol", "esik"))
        for k in kol:
            e0, f = satir[k]
            m = np.mean([x[0] for x in f])
            q = B[k].mean(1) - B["R0"].mean(1)
            sonuc[kip, k] = m
            print("%-36s %5.2f | %.3f / %.3f / %.3f | %4.1f / %4.1f | %.1f / %.1f | %+.3f [%+.3f, %+.3f]" % (
                AD[k], e0, f[0][0], f[1][0], m, f[0][1], f[1][1], f[0][2], f[1][2], m - np.mean([x[0] for x in satir["R0"][1]]), *np.percentile(q, [2.5, 97.5])), flush=True)
        for a, b in (("SC0", "R0A"), ("SC0", "NK"), ("SC0", "OK"), ("SC0", "H"), ("SC0", "C"), ("SC4", "SC0"), ("SC4", "R0A"), ("SC4", "NK"), ("SC4", "OK"), ("SC4", "H"), ("SC4", "C"), ("S0+", "R0A"), ("S0+", "NK"), ("S0+", "OK")):
            if a in B and b in B:
                q = B[a].mean(1) - B[b].mean(1)
                print("   %s - %s: %+.3f [%+.3f, %+.3f]" % (a, b, sonuc[kip, a] - sonuc[kip, b], *np.percentile(q, [2.5, 97.5])))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2000)
