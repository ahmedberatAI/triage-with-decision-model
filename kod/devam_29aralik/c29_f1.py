# -*- coding: utf-8 -*-
"""Kartta canli kosulan duzenlerin olay F1'i (tanimlar canli_f1.py ile ayni: her an, o anda gercekten verilmis yargi).  -> sonuclar/pc/c29_f1.json"""
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import canli2  # noqa: E402
import common as C  # noqa: E402
import temiz_test as TT  # noqa: E402

KOL = {"shanghaitech": {"hazir": "canli_son_shanghaitech_kural", "birlesim": "canli_son_shanghaitech_sc", "yazilan": "c29_kural_shanghaitech", "is_bolumu": "c29_od_shanghaitech"},
       "avenue": {"hazir": "canli_son_avenue_kural", "birlesim": "canli_son_avenue_sc", "yazilan": "c29_kural_avenue"}}


def yukle(ds, d):
    K = {}
    for p in sorted(glob.glob(os.path.join(C.SONUC, d, "*.jsonl"))):
        if "00_isinma" in p:
            continue
        L = [json.loads(l) for l in open(p, encoding="utf-8")]
        for r in L:
            r["dec"].setdefault("tur", max(int(r["dec"]["cat"]) - 1, 0))
        K[os.path.basename(p)[:-6]] = (canli2.canli_skor(L, max(r["dec"]["tur"] for r in L) + 1, C.get_dataset_cfg(ds)["fps"]), json.load(open(p.replace(".jsonl", ".karar.json"), encoding="utf-8"))["turler"] if os.path.exists(p.replace(".jsonl", ".karar.json")) else None)
    return K


def main():
    out = {}
    for ds, KL in KOL.items():
        fps = C.get_dataset_cfg(ds)["fps"]
        S = {k: yukle(ds, d if os.path.isdir(os.path.join(C.SONUC, d)) else d + "_kismi") for k, d in KL.items()}
        S = {k: v for k, v in S.items() if v}
        V = sorted(set.intersection(*[set(v) for v in S.values()]))
        E = TT.etiket(ds, {v: len(S["hazir"][v][0]) for v in V})
        B = {k: np.concatenate([TT.bolum_sayim(E[v]["anom"], E[v]["anom"], S[k][v][0].max(1) >= 0.5, fps) for v in V]) for k in S}
        pk = np.random.RandomState(0).randint(0, len(V if False else B["hazir"]), (2000, len(B["hazir"])))
        M = {k: TT.olc(b.sum(0)) for k, b in B.items()}
        F = {k: np.array([TT.olc(x)[0] for x in b[pk].sum(1)]) for k, b in B.items()}
        q = lambda x: [round(float(y), 3) for y in np.nanpercentile(x, [2.5, 97.5])]  # noqa: E731
        out[ds] = {"video": V, "olay": int(B["hazir"][:, 0].sum()), "sure_dk": round(sum(len(E[v]["anom"]) for v in V) / fps / 60, 1),
                   "kol": {k: {"f1": round(float(M[k][0]), 3), "aralik": q(F[k]), "yakalanan": int(B[k][:, 1].sum()), "yanlis_dk_saat": round(float(M[k][3]), 1)} for k in M},
                   "fark_hazir": {k: [round(float(M[k][0] - M["hazir"][0]), 3)] + q(F[k] - F["hazir"]) for k in M if k != "hazir"}}
        if "is_bolumu" in S:  # tekerlekli olaylar: yalniz karar modelinin "wheels" uyarisi
            ct = list(C.get_dataset_cfg(ds)["cats"])
            ix = [ct.index(x) for x in ("bicycle", "car", "motorcycle", "skateboarding", "hand_truck")]
            n = h = 0
            for v in V:
                s, t = S["is_bolumu"][v]
                w = s[:, t.index("wheels")] >= 0.5 if "wheels" in t and s.shape[1] > t.index("wheels") else np.zeros(len(s), bool)
                c = TT.bolum_sayim(E[v]["cats"][:, ix].max(1), E[v]["anom"], w, fps).sum(0)
                n, h = n + int(c[0]), h + int(c[1])
            out[ds]["tekerlekli"] = [h, n]
        print(ds, json.dumps(out[ds], ensure_ascii=False), flush=True)
    C.save_json(os.path.join(C.SONUC, "pc", "c29_f1.json"), out)


if __name__ == "__main__":
    main()
