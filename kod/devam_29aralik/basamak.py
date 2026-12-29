# -*- coding: utf-8 -*-
"""Karari hizlandiran adimlarin tek tek olcumu (kart; algilayici kapali; gercek ozetler).
  python3 basamak.py --yari 0|1 --out X.json     (0: dosyadaki 4 bit; 1: matrisler bellekte FP16)
Her yukleme icin: sabit onek {bellekte, her kararda yeniden} x {tur basina ayri soru (11), tek secim sorusu}. Sure: belirtecleme dahil duvar saati."""
import argparse
import json
import os
import time

import numpy as np

import karar as K

MODEL = "~/proje/model/openchoice-v2-compact-Q4_K_M.gguf"


def bos_mb():
    with open("/proc/meminfo") as f:
        return next(int(l.split()[1]) for l in f if l.startswith("MemAvailable")) / 1024.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yari", type=int, required=True)
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(os.path.expanduser("~/proje/sonuclar/etiketsiz/shanghaitech_ozet.jsonl"), encoding="utf-8") as f:
        W = [d for d in map(json.loads, f) if "ozet" in d and not d["bos"] and d["f"] % 36 == 35]
    W = [W[int(i)]["ozet"] for i in np.linspace(0, len(W) - 1, a.n)]
    b0, t0 = bos_mb(), time.time()
    m = K.KararMotoru(MODEL, yari=a.yari)
    yuk = time.time() - t0
    s = K.sozlesme_yukle("shanghaitech")
    onek, soru = K.eski_duzen(K.onek_metni2(s, 1.5))
    S = {"tek": m.sorular([soru], len(s["alerts"]) + 1), "on_bir": m.sorular([K.soru_metni(t) for t in s["alerts"]], 2)}
    m.onek(onek)
    for q in S.values():
        for _ in range(2):
            m.karar(W[0], q)
    R = {"yari": a.yari, "yukleme_s": round(yuk, 1), "bellek_mb": round(b0 - bos_mb()), "onek_tok": m.onek_tok, "olcum": {}}
    for ad, q in S.items():
        for onb in (1, 0):
            n = a.n if onb else max(a.n // 2, 6)
            L, o, bas = [], [], time.time()
            for w in W[:n]:
                t = time.perf_counter()
                if not onb:
                    m.onek(onek)
                    o.append(m.onek_ms)
                _, _, ms = m.karar(w, q)
                L.append(1000 * (time.perf_counter() - t))
            R["olcum"]["%s/%s" % (ad, "onek bellekte" if onb else "onek her kararda")] = {
                "n": n, "ortanca_ms": round(float(np.median(L)), 1), "p95_ms": round(float(np.percentile(L, 95)), 1), "onek_ms": round(float(np.median(o)), 1) if o else None,
                "ozet_tok": ms["ozet_tok"], "soru_tok": ms["soru_tok"], "bas": bas, "son": time.time()}
            print(a.yari, ad, "onek bellekte" if onb else "onek her kararda", R["olcum"]["%s/%s" % (ad, "onek bellekte" if onb else "onek her kararda")], flush=True)
            if onb == 0:
                m.onek(onek)
    m.close()
    with open(os.path.expanduser(a.out), "w") as f:
        json.dump(R, f, indent=1)


if __name__ == "__main__":
    main()
