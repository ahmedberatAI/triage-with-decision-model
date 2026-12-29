# -*- coding: utf-8 -*-
"""Son canli kosunun ozeti (iki kol ayni olculerle). Sureler karenin kamerada olustugu andan baslar. Etiket okunmaz.  python canli_son_ozet.py KLASOR FPS"""
import glob
import json
import os
import sys

import numpy as np


def y(v, n=1):
    v = np.asarray(v, float)
    return [round(float(np.percentile(v, q)), n) for q in (50, 95, 100)] if v.size else None


d, FPS = os.path.expanduser(sys.argv[1]), float(sys.argv[2])
hat, kur, son, kare, geri, D, ara, bos, hata = [], [], [], 0, [], [], [], 0, []
V = [p for p in sorted(glob.glob(d + "/*.jsonl")) if "00_isinma" not in p]
for p in V:
    L = [json.loads(l) for l in open(p)]
    kare += len(L)
    L = L[int(FPS):]  # ilk saniye: hat dolar
    pl = np.array([x["pl_ms"] for x in L])
    hat += pl.tolist()
    lt = [(x.get("dec") or x).get("lat_ms", 0.0) for x in L]
    kur += lt
    son += (pl + np.array(lt)).tolist()
    geri.append(float(np.median(pl[-int(2 * FPS):]) - np.median(pl[:int(2 * FPS)])))
    q = p.replace(".jsonl", ".karar.json")
    if os.path.exists(q):
        r = json.load(open(q))
        D += r["karar"]
        bos += r["bos_pencere"]
        hata += [r["hata"]] if r.get("hata") else []
        ara += (np.diff([k["f"] for k in r["karar"]]) / FPS).tolist()
R = {"video": len(V), "kare": kare, "sure_dk": round(kare / FPS / 60, 1), "hata": hata, "hat_ms": y(hat), "kural_hesabi_ms": y(kur, 3), "kareden_kural_kararina_ms": y(son),
     "hat_gerileme_ms": y(geri), "model_karari": len(D), "bos_pencere": bos, "kareden_model_kararina_ms": y([k["kareden_karara_ms"] for k in D]),
     "yalniz_model_ms": y([k["model_ms"] for k in D]), "karar_araligi_s": y(ara, 2), "ozet_belirtec": y([k["ozet_tok"] for k in D], 0), "s2_asan": int(sum(k["kareden_karara_ms"] > 2000 for k in D))}
I = np.array([[float(v) for v in l.split()] for l in open(os.path.join(d, "izleme.txt")) if len(l.split()) == 6])
if len(I) > 10:
    m = I[8:, 1] / 10.0
    c = np.diff(I[:, 4:], axis=0)
    c = c[(c.sum(1) > 0) & (c >= 0).all(1)]
    R.update(gpu_yuk_ortanca=round(float(np.median(m[m > 1])), 1) if (m > 1).any() else 0.0, bellek_artisi_mb=round((I[:5, 2].mean() - I[:, 2].min()) / 1024), en_yuksek_sicaklik=round(I[:, 3].max() / 1000, 1),
             islemci_yuku=round(100 * float(np.median(c[:, 0] / c.sum(1))), 1))
print(json.dumps(R, indent=1))
json.dump(R, open(os.path.join(d, "ozet.json"), "w"), indent=1)
