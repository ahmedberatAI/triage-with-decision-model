# -*- coding: utf-8 -*-
"""Raporun metninde gecen, ana tabloda olmayan sayilar: kol basina yakalanan olay, iki katmanin ortak ve ayri yanilgisi, tek kuralin payi, sureler.
Ham kare puanlarindan ve etiketlerden hesaplanir; tanimlar etiketsiz_deger.py ile aynidir.
  python devam_24aralik/ek_sayilar.py shanghaitech avenue --cikti ek_sayilar      (WSL, ~/proje/kod icinden)"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common as C  # noqa: E402
import esit_butce as EB  # noqa: E402
import etiketsiz_deger as D  # noqa: E402
import labels_yeni as LY  # noqa: E402
import temiz_test as TT  # noqa: E402

KOL = ["R0A=R0A", "Ce=Ce", "S30e=S30e", "SC30e=SC30e"]
ap = argparse.ArgumentParser()
ap.add_argument("kume", nargs="+")
ap.add_argument("--cikti")
a = ap.parse_args()
out = {}
for ds in a.kume:
    fps, tur = C.get_dataset_cfg(ds)["fps"], C.get_dataset_cfg(ds)["cats"]
    S = EB.yukle(ds, ds, [], ek_kol=KOL)
    T = {v: len(s) for v, s in S["R0"].items()}
    E_ = TT.etiket(ds, T)
    o, q = D.pay(fps)
    var = {k: [] for k in ("R0", "R0A", "Ce", "S30e", "SC30e")}
    for v in sorted(T):
        for b, e in C.runs(np.asarray(E_[v]["anom"]) > 0):
            for k in var:
                var[k].append(bool((S[k][v].max(1) >= 0.5)[max(b - o, 0):e + 1 + q].any()))
    H = {k: np.array(x) for k, x in var.items()}
    r = {"klip": len(T), "dk": sum(T.values()) / fps / 60, "olay": len(H["R0"]), "yakalanan": {k: int(x.sum()) for k, x in H.items()},
         "ikisi_de": int((H["Ce"] & H["S30e"]).sum()), "en_az_biri": int((H["Ce"] | H["S30e"]).sum())}
    n = ds + "_normal"
    if os.path.exists(os.path.join(EB.EK.KOK, n + "_R0.npz")):
        N = EB.yukle(ds, n, [], ek_kol=KOL)
        U = {k: np.concatenate([N[k][v].max(1) >= 0.5 for v in sorted(N[k])]) for k in var}
        r["olaysiz_dk"] = len(U["R0"]) / fps / 60
        r["bos_dk_saat"] = {k: 60 * float(x.mean()) for k, x in U.items()}
        r["bos_dk_saat"]["Ce ve S30e"] = 60 * float((U["Ce"] & U["S30e"]).mean())
        s = np.concatenate([N["R0"][v] for v in sorted(N["R0"])])
        r["R0_tur_bos_dk_saat"] = {t: 60 * float((s[:, i] >= 0.5).mean()) for i, t in enumerate(tur)}
    out[ds] = r
    print(ds, {k: x for k, x in r.items()}, flush=True)
L = list(out.values())
top = lambda f: sum(f(x) for x in L)  # noqa: E731
out["toplam"] = {"olay": top(lambda x: x["olay"]), "yakalanan": {k: top(lambda x: x["yakalanan"][k]) for k in L[0]["yakalanan"]}, "ikisi_de": top(lambda x: x["ikisi_de"]), "en_az_biri": top(lambda x: x["en_az_biri"])}
M = [x for x in L if "bos_dk_saat" in x]
if M:
    out["toplam"]["bos_dk_saat"] = {k: float(np.mean([x["bos_dk_saat"][k] for x in M])) for k in M[0]["bos_dk_saat"]}
print("toplam", out["toplam"])
if a.cikti:
    C.save_json(os.path.join(C.SONUC, "pc", a.cikti + ".json"), out)
