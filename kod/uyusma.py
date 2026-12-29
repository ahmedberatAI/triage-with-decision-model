# -*- coding: utf-8 -*-
"""Iki S0 kosusunun ayni pencerelerdeki uyusmasi (ifade ve secenek sirasi duyarliligi). Etiket okunmaz.
python3 uyusma.py ana.jsonl digeri.jsonl [...]"""
import json
import os
import sys

import numpy as np


def oku(y):
    with open(os.path.expanduser(y), encoding="utf-8") as f:
        b = json.loads(f.readline())
        return b, {(d["vid"], d["f"]): np.array(d["p"]) for d in map(json.loads, f) if d["ms"] is not None or d.get("lg") is not None}


_, A = oku(sys.argv[1])
for y in sys.argv[2:]:
    _, B = oku(y)
    k = sorted(set(A) & set(B))
    a, b = np.stack([A[i] for i in k]), np.stack([B[i] for i in k])
    ua, ub = a.max(1) >= 0.5, b.max(1) >= 0.5
    po = float((ua == ub).mean())
    pe = ua.mean() * ub.mean() + (1 - ua.mean()) * (1 - ub.mean())
    iki = ua & ub
    print("%s: %d pencere; uyari/uyari yok karari ayni %%%.1f (kappa %.2f); uyari orani %%%.1f -> %%%.1f; ikisi de uyari verdiginde tur ayni %%%.1f; |dP| ortalama %.3f" % (
        os.path.basename(y), len(k), 100 * po, (po - pe) / (1 - pe) if pe < 1 else 1.0, 100 * ua.mean(), 100 * ub.mean(),
        100 * float((a.argmax(1) == b.argmax(1))[iki].mean()) if iki.any() else float("nan"), float(np.abs(a - b).mean())))
