# -*- coding: utf-8 -*-
"""Kavram cumlesi deneyi, 1. bolum: olaysiz gercek pencerelerin olcum metnine nesne satiri eklenir (24 Aralik'taki yeni tur deneyinin duzeni; ayni pencere havuzu).
Kosullar (kavram basina 40 pencere): uye (kavrama giren nesne) -> yeni turden uyari beklenir; ilgisiz (baska kavramin nesnesi) ve yok (nesne eklenmez) -> yeni turden
uyari beklenmez. Dil: yalniz eklenen madde Ingilizce ya da Turkce; sozlesmenin geri kalani degismez.
  python devam_29aralik/kavram_metin.py [--sahte]   -> sonuclar/pc/kavram_metin.json"""
import argparse
import copy
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import common as C  # noqa: E402
import karar as K  # noqa: E402
import ozet2 as Z  # noqa: E402
import s1_kos as S1  # noqa: E402
from devam_29aralik import kavram as KV  # noqa: E402

N, ESIK = 40, 0.60


def havuz():
    return [w for w in S1.pencereler("shanghaitech_normal", 1.5) + S1.pencereler("avenue_normal", 1.5)
            if not w["bos"] and (w["vid"][:2] in ("02", "04", "06", "08", "10", "12") or len(w["vid"]) == 2)
            and all(n["t"] in ("backpack", "handbag", "bench") for n in w["o"]["nesne"]) and w["o"]["kisi"] > 0]


def ekle(w, sinif, g, s):
    o = copy.deepcopy(w["o"])
    o["j"]["objects"] = [{"type": sinif, "confidence": g, "seen_pct": s}] + o["j"]["objects"]
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sahte", action="store_true", help="model yerine rastgele sayi (kod denemesi)")
    a = ap.parse_args()
    assert Z.SURUM == 0 and KV.denetle()
    B, s, m = havuz(), K.sozlesme_yukle("shanghaitech"), None
    if not a.sahte:
        import pc_kos as PK
        m = PK.ac(None)
    R = {"esik": ESIK, "havuz": len(B), "kosul": {}}
    for q, (ad, en, tr, uye, ilgisiz) in enumerate(KV.KAVRAM):
        r = random.Random(300 + q)
        L = r.sample(B, N)
        gs = [(round(r.uniform(0.5, 0.9), 2), r.randint(50, 100)) for _ in L]
        KOS = {"uye": [uye[i % len(uye)] for i in range(N)], "ilgisiz": [KV.UYE[ilgisiz][i % len(KV.UYE[ilgisiz])] for i in range(N)], "yok": [None] * N}
        for dil, (t, c) in (("en", en), ("tr", tr)):
            z = copy.deepcopy(s)
            z["alerts"][t] = c
            i = list(z["alerts"]).index(t)
            for kosul, siniflar in KOS.items():
                M = [Z.metin(ekle(w, x, *g) if x else w["o"]) for w, x, g in zip(L, siniflar, gs)]
                lg = np.random.RandomState(q).randn(N, len(z["alerts"]) + 1) if a.sahte else S1.skorla(m, z, M, 1.5, "", "eski")
                p = S1.olasilik(np.asarray(lg, float))
                R["kosul"]["%s/%s/%s" % (ad, dil, kosul)] = {"tur": t, "sira": i, "sinif": siniflar, "pencere": [[w["vid"], w["f"]] for w in L], "p": [[round(float(v), 5) for v in x] for x in p]}
                yeni = (1 - p[:, 0] >= ESIK) & (p[:, 1:].argmax(1) == i)
                if not a.sahte:
                    print("%-11s %s %-8s yeni turden uyari %2d/%d  herhangi bir uyari %2d" % (ad, dil, kosul, yeni.sum(), N, (1 - p[:, 0] >= ESIK).sum()), flush=True)
    if a.sahte:
        print("sahte kosu tamam:", len(R["kosul"]), "kosul; ornek metin:\n" + M[0][:300])
    else:
        C.save_json(os.path.join(S1.PC, "kavram_metin.json"), R)


if __name__ == "__main__":
    main()
