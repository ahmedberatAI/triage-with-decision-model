# -*- coding: utf-8 -*-
"""Kare tahmini kolunun kare duzeyi AUC'si, yayimlanan degerle karsilastirma icin (Liu ve ark. 2018: Avenue 85,1; ShanghaiTech 72,8).  python ok_auc.py avenue"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common as C  # noqa: E402
import labels as LB  # noqa: E402
from kare_auc import auc, yum  # noqa: E402

for ds in sys.argv[1:]:
    assert ds in ("avenue", "shanghaitech")  # yalnizca gelistirme kumeleri
    z = np.load(os.path.join(C.SONUC, "pc", ds + "_OK.npz"))
    fps = C.get_dataset_cfg(ds)["fps"]
    Y, P, N = [], [], []
    for v in sorted(z.files):
        y, p = np.asarray(LB.load_labels(ds, v)["anom"]) > 0, yum(np.asarray(z[v], float).max(1), 0.5 * fps)
        Y.append(y), P.append(p), N.append((p - p.min()) / max(p.max() - p.min(), 1e-9))  # N: makaledeki gibi video basina 0-1 olcekleme
    y = np.concatenate(Y)
    M = [100 * auc(a, b) for a, b in zip(Y, P) if 0 < a.mean() < 1]
    print(ds, "video", len(Y), "| kare AUC, butun kareler birlikte: %.1f | video basina olcekli: %.1f | video ortalamasi: %.1f" % (100 * auc(y, np.concatenate(P)), 100 * auc(y, np.concatenate(N)), np.mean(M)))
