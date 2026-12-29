# -*- coding: utf-8 -*-
"""Etiketsiz denetim: uyari kararlari okuma sicakligina ne kadar bagli?  python3 sicaklik_denetimi.py KOSU.jsonl [...]"""
import json
import os
import sys

import numpy as np

for y in sys.argv[1:]:
    with open(os.path.expanduser(y), encoding="utf-8") as f:
        b = json.loads(f.readline())
        D = [json.loads(l) for l in f if l.rstrip().endswith("}")]
    Z = np.array([d["lg"] for d in D if d.get("lg")], float)
    if b.get("ters"):
        Z = Z[:, ::-1]

    def p(T):
        q = np.exp((Z - Z.max(1, keepdims=True)) / T)
        return (q / q.sum(1, keepdims=True))[:, 1:]
    a = (p(1.0) >= 0.5).any(1)
    print(os.path.basename(y), "pencere", len(Z), "uyari orani %.3f" % a.mean(), "|", "; ".join(
        "T=%.1f: uyari %.3f, degisen karar %.1f%%" % (T, (p(T) >= 0.5).any(1).mean(), 100 * ((p(T) >= 0.5).any(1) != a).mean()) for T in (0.6, 0.8, 1.25, 1.5)))
