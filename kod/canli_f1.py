# -*- coding: utf-8 -*-
"""Kartta canli kosulan iki mimarinin olay F1'i: her an, o anda gercekten verilmis olan yargi gecerlidir (hat + kural / model gecikmesi dahil).
ON_KAYIT.md, 24 Aralik 17.46. Yalnizca gelistirme kumeleri.  python canli_f1.py KUME...   -> sonuclar/pc/canli_f1.json"""
import glob
import json
import os
import sys

import numpy as np

import canli2
import common as C
import temiz_test as TT


def yukle(ds, kol):
    K, n = {}, len(C.get_dataset_cfg(ds)["cats"])
    d = os.path.join(C.SONUC, "canli_son_%s_%s" % (ds, kol))
    d = d if os.path.isdir(d) else d + "_kismi"  # kart kapanirsa bilgisayara alinmis bitmis videolar; iki kol her durumda ayni videolarda karsilastirilir
    for p in sorted(glob.glob(os.path.join(d, "*.jsonl"))):
        L = [json.loads(l) for l in open(p, encoding="utf-8")]
        for r in L:
            r["dec"].setdefault("tur", max(int(r["dec"]["cat"]) - 1, 0))
        K[os.path.basename(p)[:-6]] = canli2.canli_skor(L, n, C.get_dataset_cfg(ds)["fps"])
    return K


def main():
    out, rng = {}, np.random.RandomState(0)
    for ds in sys.argv[1:]:
        fps = C.get_dataset_cfg(ds)["fps"]
        S = {"R0": yukle(ds, "kural"), "SC30": yukle(ds, "sc")}
        V = sorted(set(S["R0"]) & set(S["SC30"]))
        E = TT.etiket(ds, {v: len(S["R0"][v]) for v in V})
        for v in V:
            assert len(S["R0"][v]) == len(S["SC30"][v]) == len(E[v]["anom"]), (v, len(S["R0"][v]), len(S["SC30"][v]), len(E[v]["anom"]))
        B = {k: np.concatenate([TT.bolum_sayim(E[v]["anom"], E[v]["anom"], S[k][v].max(1) >= 0.5, fps) for v in V]) for k in S}
        pk = rng.randint(0, len(B["R0"]), (2000, len(B["R0"])))
        M = {k: TT.olc(b.sum(0)) for k, b in B.items()}
        F = {k: np.array([TT.olc(x)[0] for x in b[pk].sum(1)]) for k, b in B.items()}
        q = lambda x: [round(float(y), 3) for y in np.nanpercentile(x, [2.5, 97.5])]  # noqa: E731
        out[ds] = {"video": len(V), "olay": int(B["R0"][:, 0].sum()), "sure_dk": round(sum(len(E[v]["anom"]) for v in V) / fps / 60, 1),
                   "kol": {k: {"f1": round(float(M[k][0]), 3), "aralik": q(F[k]), "yakalama": round(float(M[k][1]), 3), "zaman_kesinligi": round(float(M[k][2]), 3), "yanlis_dk_saat": round(float(M[k][3]), 1)} for k in M},
                   "fark": [round(float(M["SC30"][0] - M["R0"][0]), 3)] + q(F["SC30"] - F["R0"])}
        print(ds, json.dumps(out[ds], ensure_ascii=False))
    C.save_json(os.path.join(C.SONUC, "pc", "canli_f1.json"), out)


if __name__ == "__main__":
    main()
