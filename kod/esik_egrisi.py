# -*- coding: utf-8 -*-
"""(Gelistirme) Bilesik F1'in uyari esigine gore degisimi; hangi kolun hangi calisma noktasinda oldugunu gosterir. Esik secmek icin degil, hata cozumlemesi icindir.
  python esik_egrisi.py --kol S1=S1 Ms2=Ms2 [--kume shanghaitech avenue]"""
import argparse
import os

import numpy as np

import common as C
import esit_butce as EB
import etiketsiz_deger as D
import temiz_test as TT

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--kume", nargs="+", default=["shanghaitech", "avenue"])
    ap.add_argument("--kol", nargs="*", default=[])
    ap.add_argument("--goster", nargs="*")
    a = ap.parse_args()
    ES = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.7, 0.8, 0.9]
    F = {}
    for ds in a.kume:
        fps = C.get_dataset_cfg(ds)["fps"]
        S = EB.yukle(ds, ds, [(k, "_aktarim") for k in TT.AKT], ek_kol=a.kol)
        E = TT.etiket(ds, {v: len(s) for v, s in S["R0"].items()})
        n = ds + "_normal"
        N = EB.yukle(ds, n, [(k, "") for k in TT.AKT], ek_kol=[e for e in a.kol if any(os.path.exists(os.path.join(C.SONUC, "pc", "%s_%s%s" % (n, e.split("=")[1].partition("@")[0], u))) for u in (".npz", ".jsonl"))]) if os.path.exists(os.path.join(EB.EK.KOK, n + "_R0.npz")) else {}
        for k in S:
            if a.goster and k not in a.goster:
                continue
            r = []
            for e in ES:
                c = np.concatenate([TT.bolum_sayim(E[v]["anom"], E[v]["anom"], S[k][v].max(1) >= e, fps, E[v].get("belirsiz")) for v in sorted(E)]).sum(0)
                nn = 60 * D.oran(sum((s.max(1) >= e).sum() for s in N[k].values()), sum(len(s) for s in N[k].values())) if k in N else float("nan")
                r.append(list(TT.olc(c)) + [nn])
            F[ds, k] = np.array(r)
    for ds in a.kume:
        print("\n%s  esik: %s" % (ds, " ".join("%5.2f" % e for e in ES)))
        for (d, k), r in F.items():
            if d == ds:
                print("%-9s F1     %s\n%-9s yakala %s\n%-9s olaysiz%s" % (k, " ".join("%5.3f" % x for x in r[:, 0]), "", " ".join("%5.2f" % x for x in r[:, 1]), "", " ".join("%5.1f" % x for x in r[:, 4])))
    print("\nortalama")
    for k in sorted({k for _, k in F}):
        print("%-9s F1     %s" % (k, " ".join("%5.3f" % x for x in np.mean([F[d, k][:, 0] for d in a.kume], 0))))
