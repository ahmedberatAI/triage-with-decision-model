# -*- coding: utf-8 -*-
"""SC kolu: C kurallari ile bir karar modeli kolunun log-olasilik ortalamasi (ON_KAYIT.md, 24 Aralik 14.2x). Etiket okunmaz.
python sc_kol.py KOL YENI KUME...   -> pc/<kume>_YENI.npz (kare basina [T, K]; uyari puani en yuksek ortak puanli ture yazilir)"""
import os
import sys

import numpy as np

import common as C
import esit_butce as EB
from karma import lo


def birlestir(a, b):
    """a, b: [T, K] puanlar -> [T, K]"""
    m = 0.5 * (lo(a.max(1)) + lo(b.max(1)))
    j = (lo(a) + lo(b)).argmax(1)
    S = np.zeros(a.shape, np.float32)
    S[np.arange(len(a)), j] = 1 / (1 + np.exp(-m))
    return S


if __name__ == "__main__":
    kol, yeni = sys.argv[1:3]
    for k in sys.argv[3:]:
        ds = k.replace("_normal", "")
        A = EB.yukle(ds, k, [], ek_kol=[] if kol in ("S0", "S0+", "R0", "C-T", "KD") else ["%s=%s" % (kol, kol)])
        np.savez_compressed(os.path.join(C.SONUC, "pc", "%s_%s.npz" % (k, yeni)), **{v: birlestir(A["C"][v], A[kol][v]) for v in A["C"]})
        print(k, yeni, "video", len(A["C"]), flush=True)
