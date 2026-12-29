# -*- coding: utf-8 -*-
"""29 Aralik kart kosularinin ozeti (tanimlar canli_son_ozet.py ile ayni; ek: guc ve sozlesme degisikligi). Etiket okunmaz.
  python c29_ozet.py KLASOR FPS"""
import glob
import json
import os
import sys

import numpy as np


def y(v, n=1):
    v = np.asarray(v, float)
    return [round(float(np.percentile(v, q)), n) for q in (50, 95, 100)] if v.size else None


def ozet(d, FPS):
    hat, kur, son, kare, D, ara, bos, hata, G = [], [], [], 0, [], [], 0, [], []
    V = [p for p in sorted(glob.glob(d + "/*.jsonl")) if "00_isinma" not in p]
    for p in V:
        L = [json.loads(l) for l in open(p)]
        kare += len(L)
        r = json.load(open(p.replace(".jsonl", ".karar.json")))
        m = json.load(open(p.replace(".jsonl", ".meta.json")))
        G += [dict(g, video=os.path.basename(p)[:-6]) for g in r.get("degisim", [])]
        L = L[int(FPS):]  # ilk saniye: hat dolar
        pl, lt = np.array([x["pl_ms"] for x in L]), np.array([x["dec"]["lat_ms"] for x in L])
        hat += pl.tolist()
        kur += lt.tolist()
        son += (pl + lt).tolist()
        D += r["karar"]
        bos += r["bos_pencere"]
        hata += [r["hata"]] if r.get("hata") else []
        ara += (np.diff([k["f"] for k in r["karar"]]) / FPS).tolist()
        assert m["ok"], p
    R = {"video": len(V), "kare": kare, "sure_dk": round(kare / FPS / 60, 1), "hata": hata, "hat_ms": y(hat), "kural_hesabi_ms": y(kur, 3), "kareden_kural_kararina_ms": y(son), "model_karari": len(D), "bos_pencere": bos,
         "kareden_model_kararina_ms": y([k["kareden_karara_ms"] for k in D]), "yalniz_model_ms": y([k["model_ms"] for k in D]), "karar_araligi_s": y(ara, 2), "s2_asan": int(sum(k["kareden_karara_ms"] > 2000 for k in D))}
    if G:
        R["degisim"] = {"n": len(G), "ilk_kararli": sum("ilk_karar_ms" in g for g in G), "onek_tok": y([g["onek_tok"] for g in G], 0), "onek_ms": y([g["onek_ms"] for g in G]), "hazir_ms": y([g["hazir_ms"] for g in G]), "ilk_karar_ms": y([g["ilk_karar_ms"] for g in G if "ilk_karar_ms" in g])}
    I = np.array([[float(v) for v in l.split()] for l in open(os.path.join(d, "izleme.txt")) if len(l.split()) == 8])
    if len(I) > 10:
        m = I[8:, 1] / 10.0
        c = np.diff(I[:, 4:6], axis=0)
        c = c[(c.sum(1) > 0) & (c >= 0).all(1)]
        dolu = I[:, 1] > 10
        R.update(gpu_yuk_ortanca=round(float(np.median(m[m > 1])), 1) if (m > 1).any() else 0.0, bellek_artisi_mb=round((I[:5, 2].mean() - I[:, 2].min()) / 1024), en_yuksek_sicaklik=round(I[:, 3].max() / 1000, 1), islemci_yuku=round(100 * float(np.median(c[:, 0] / c.sum(1))), 1))
        if (I[:, 6] > 0).any():
            P = I[I[:, 6] > 0]
            a = P[P[:, 1] > 10]
            R.update(guc_w=round(float(np.median(a[:, 6])) / 1000, 1), guc_bosta_w=round(float(np.median(P[:6, 6])) / 1000, 1), guc_en_yuksek_w=round(float(a[:, 6].max()) / 1000, 1))
    return R


if __name__ == "__main__":
    d = os.path.expanduser(sys.argv[1])
    R = ozet(d, float(sys.argv[2]))
    print(json.dumps(R, ensure_ascii=False))
    json.dump(R, open(os.path.join(d, "ozet.json"), "w"), indent=1)
