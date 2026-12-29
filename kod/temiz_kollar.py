# -*- coding: utf-8 -*-
"""Son test icin kollar (ON_KAYIT.md, 24 Aralik): etiketsiz esigi olan kollar 0,5'e kaydirilir, C ile karar modelinin birlesimleri kurulur. Etiket OKUNMAZ.
Esikler: kurallar/son_esikler.json (gelistirme kumelerinin olaysiz kayitlarinda ortalama 10 dk/saat; dondurulmus).
  python temiz_kollar.py KUME...   -> sonuclar/pc/<kume>[_normal]_<KOL>e.npz   (e: etiketsiz esik)"""
import os
import sys

import numpy as np

import common as C
import esit_butce as EB
from esik_etiketsiz import PC, kaydir
from sc_kol import birlestir

ESIK = C.load_json(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kurallar", "son_esikler.json"))
BIRLESIM = {"SC0": "S0+", "SC30": "S30", "SC4": "S4"}


def var(onek, k):
    return any(os.path.exists(os.path.join(PC, "%s_%s%s" % (onek, k, u))) for u in (".npz", ".jsonl"))


def yaz(onek, ds):
    ek = [k for k in ("S30", "S4", "S1", "NK", "H", "OK", "Msd") if var(onek, k)]
    A = EB.yukle(ds, onek, [], ek_kol=["%s=%s" % (k, k) for k in ek])
    for y, k in BIRLESIM.items():
        if k in A:
            A[y] = {v: birlestir(A["C"][v], A[k][v]) for v in A["C"]}
    for k, e in ESIK.items():
        if k in A:
            np.savez_compressed(os.path.join(PC, "%s_%se.npz" % (onek, k)), **{v: kaydir(s, e).astype(np.float32) for v, s in A[k].items()})
    print(onek, "kollar:", " ".join(k + "e" for k in ESIK if k in A), "| eksik:", " ".join(k for k in ESIK if k not in A) or "yok", flush=True)


if __name__ == "__main__":
    for d in sys.argv[1:]:
        yaz(d, d)
        if os.path.isdir(os.path.join(C.SONUC, "dumps", d + "_normal")):
            yaz(d + "_normal", d)
