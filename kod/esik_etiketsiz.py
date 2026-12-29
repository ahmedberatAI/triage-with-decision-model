# -*- coding: utf-8 -*-
"""S4/SH4 icin etiketsiz esik (ON_KAYIT.md, 24 Aralik 14.2x): gelistirme kameralarinin olaysiz kayitlarinda ortalama yanlis uyari en cok 10 dk/saat.
python esik_etiketsiz.py bul KOL              -> esik (0,01 adim); ~/proje/egitim/esik_KOL.txt
python esik_etiketsiz.py tasi KOL YENI KUME.. -> pc/<kume>_KOL.(jsonl|npz) puanlarinin log-olasiligi kaydirilir, pc/<kume>_YENI yazilir (esik 0,5'e denk gelir)"""
import json
import os
import sys

import numpy as np

import common as C
import esit_butce as EB

PC, BUTCE = os.path.join(C.SONUC, "pc"), 10.0


def dakika(kol, ds, e):
    N = _N.setdefault((kol, ds), EB.yukle(ds, ds + "_normal", [], ek_kol=["%s=%s" % (kol, kol)])[kol])
    m = np.concatenate([s.max(1) for s in N.values()])
    return 60.0 * float((m >= e).mean())


_N = {}


def bul(kol):
    for i in range(1, 100):
        e = i / 100.0
        d = [dakika(kol, ds, e) for ds in ("shanghaitech", "avenue")]
        if np.mean(d) <= BUTCE:
            print("%s: esik %.2f, olaysiz kayitta %.1f / %.1f dk/saat" % (kol, e, d[0], d[1]), flush=True)
            open(os.path.expanduser("~/proje/egitim/esik_%s.txt" % kol), "w").write("%.2f\n" % e)
            return e
    raise SystemExit("esik bulunamadi: " + kol)


def kaydir(p, e):
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    x = np.log(p / (1 - p)) - np.log(e / (1 - e))
    return 1 / (1 + np.exp(-x))


def tasi(kol, yeni, kumeler):
    e = float(open(os.path.expanduser("~/proje/egitim/esik_%s.txt" % kol)).read())
    for k in kumeler:
        y = os.path.join(PC, "%s_%s" % (k, kol))
        if os.path.exists(y + ".jsonl"):
            with open(y + ".jsonl", encoding="utf-8") as f, open(os.path.join(PC, "%s_%s.jsonl" % (k, yeni)), "w", encoding="utf-8") as g:
                for l in f:
                    d = json.loads(l)
                    if "p" in d and "vid" in d:
                        d["p"] = [round(float(v), 5) for v in kaydir(d["p"], e)]
                    elif "turler" in d:
                        d["esik_kaydirma"] = e
                    g.write(json.dumps(d, ensure_ascii=False) + "\n")
        elif os.path.exists(y + ".npz"):
            z = np.load(y + ".npz")
            np.savez_compressed(os.path.join(PC, "%s_%s.npz" % (k, yeni)), **{v: kaydir(z[v], e).astype(np.float32) for v in z.files})
        else:
            raise SystemExit("yok: " + y)
        print(k, yeni, "yazildi (esik %.2f)" % e, flush=True)


if __name__ == "__main__":
    bul(sys.argv[2]) if sys.argv[1] == "bul" else tasi(sys.argv[2], sys.argv[3], sys.argv[4:])
