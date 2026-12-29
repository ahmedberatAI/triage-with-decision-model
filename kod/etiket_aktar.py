# -*- coding: utf-8 -*-
"""Kare etiketlerini tek npz'e yazar (PC'de h5py/scipy olmadan degerlendirme icin). python3 etiket_aktar.py cikti_klasoru"""
import os
import sys

import numpy as np

import labels as LB

for ds in ("shanghaitech", "avenue"):
    o = {}
    for v in LB.list_videos(ds):
        L = LB.load_labels(ds, v)
        o[v + "_anom"], o[v + "_cats"] = np.asarray(L["anom"], np.int8), np.asarray(L["cats"], np.int8)
    np.savez_compressed(os.path.join(sys.argv[1], ds + "_etiket.npz"), **o)
    print(ds, len(o) // 2)
