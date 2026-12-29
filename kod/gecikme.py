# -*- coding: utf-8 -*-
"""Karar gecikmesi olcumu (rapor M1 / H4). Yaklasik bir dakika surer.

python3 gecikme.py --model ~/proje/model/X.gguf [--ozetler dosya.jsonl] [--n 25] [--out sonuc.json]
Ozet verilmezse elle yazilmis tipik ozetler kullanilir (yalnizca hiz icin; dogruluk olcmez).
"""
import argparse
import glob
import json
import os
import time

import numpy as np

import common as C
import karar as K

ORNEK = [
    '{"people": 4, "objects": [{"type": "backpack", "confidence": 0.41, "seen_pct": 72}], "fastest_person_m_s": 1.4, "fastest_before_m_s": [1.3, 1.5, 1.4], "longest_in_view_s": 9, "staying_in_place_s": 0, "lowest_height_to_width": 2.4, "sudden_height_drop_pct": 6, "posture_change_per_s": 0.8, "up_down_bounce_m": 0.05, "tallest_person_pct_of_picture": 31, "closest_pair": {"distance_m": 0.8, "relative_speed_m_s": 0.3}, "small_fast_objects": 0}',
    '{"people": 3, "objects": [{"type": "bicycle", "confidence": 0.82, "seen_pct": 100}], "fastest_person_m_s": 3.6, "fastest_before_m_s": [1.2, 3.1, 3.5], "longest_in_view_s": 6, "staying_in_place_s": 0, "lowest_height_to_width": 1.9, "sudden_height_drop_pct": 9, "posture_change_per_s": 1.1, "up_down_bounce_m": 0.08, "tallest_person_pct_of_picture": 28, "closest_pair": {"distance_m": 2.1, "relative_speed_m_s": 2.9}, "small_fast_objects": 0}',
]


def bellek_mb():
    d = {}
    with open("/proc/meminfo") as f:
        for l in f:
            k, v = l.split(":")
            d[k] = int(v.split()[0]) / 1024.0
    return d["MemTotal"] - d["MemAvailable"]


def guc_yollari():
    """INA3221 hat gucleri (mW)."""
    out = {}
    for ad in glob.glob("/sys/bus/i2c/drivers/ina3221x/*/iio:device*/rail_name_*"):
        i = ad[-1]
        p = os.path.join(os.path.dirname(ad), "in_power%s_input" % i)
        if os.path.exists(p):
            with open(ad) as f:
                out[f.read().strip()] = p
    return out


def guc_oku(yol):
    s = {}
    for k, p in yol.items():
        try:
            with open(p) as f:
                s[k] = int(f.read())
        except (OSError, ValueError):
            pass
    return s


def ozetle(v):
    v = np.asarray(v, float)
    return {"n": int(v.size), "ortanca": round(float(np.median(v)), 1), "p95": round(float(np.percentile(v, 95)), 1),
            "en_az": round(float(v.min()), 1), "en_cok": round(float(v.max()), 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--sozlesme", default="shanghaitech")
    ap.add_argument("--ozetler")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--ngl", type=int, default=99)
    ap.add_argument("--ub", type=int, default=512)
    ap.add_argument("--duzen", nargs="+", default=["soru11_nc", "soru11_nedensel", "secim"])
    ap.add_argument("--out")
    a = ap.parse_args()
    m0 = bellek_mb()
    t0 = time.time()
    km = K.KararMotoru(a.model, ngl=a.ngl, n_ubatch=a.ub)
    yuk = time.time() - t0
    s = K.sozlesme_yukle(a.sozlesme)
    turler = list(s["alerts"])
    km.onek(K.onek_metni(s))
    oz = ORNEK
    if a.ozetler:
        with open(os.path.expanduser(a.ozetler), encoding="utf-8") as f:
            oz = [json.loads(l)["ozet"] for l in f][: a.n]
    Q = {"soru11": km.sorular([K.soru_metni(t) for t in turler]), "secim": km.sorular([K.secim_metni(turler)], len(turler) + 1)}
    assert km.sinir_denetimi(oz[0], K.soru_metni(turler[0])), "belirtec siniri kayiyor"
    R = {"model": os.path.basename(a.model), "yukleme_s": round(yuk, 1), "bellek_mb": round(bellek_mb() - m0),
         "onek_tok": km.onek_tok, "onek_ms": round(km.onek_ms, 1), "sicaklik": km.sicaklik, "turler": turler, "duzen": {}}
    gy = guc_yollari()
    for d in a.duzen:
        S = Q["secim"] if d.startswith("secim") else Q["soru11"]
        ned = d.endswith("nedensel")
        km.karar(oz[0], S, ned)  # isinma
        T, g, P = [], [], []
        for i in range(a.n):
            lg, lz, ms = km.karar(oz[i % len(oz)], S, ned)
            T.append(ms)
            g.append(guc_oku(gy))
            if i < len(oz) and len(P) < 4:
                P.append(np.round((K.p_secim(lg, km.sicaklik)[0] if S["nq"] == 1 else K.p_evet(lg, km.sicaklik)), 3).tolist())
        R["duzen"][d] = {"toplam_ms": ozetle([t["toplam_ms"] for t in T]), "ozet_ms": ozetle([t["ozet_ms"] for t in T]),
                         "soru_ms": ozetle([t["soru_ms"] for t in T]), "ozet_tok": ozetle([t["ozet_tok"] for t in T]),
                         "soru_tok": S["tok"], "soru_uzunluk": S["uz"], "guc_mw": {k: int(np.median([x[k] for x in g if k in x])) for k in (g[0] if g else {})},
                         "ornek_p": P}
    km.close()
    print(json.dumps(R, indent=1, ensure_ascii=False))
    if a.out:
        C.save_json(os.path.expanduser(a.out), R)


if __name__ == "__main__":
    main()
