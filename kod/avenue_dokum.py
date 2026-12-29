# -*- coding: utf-8 -*-
"""2. asama acildiktan sonra, aciklama amacli: Avenue'da S0 pencere duzeyinde nerede yaniliyor?"""
import contextlib
import io
import json
import os
import sys

import numpy as np

import common as C
import labels as LB

K = os.path.join(C.SONUC, "etiketsiz")
kos = sys.argv[1] if len(sys.argv) > 1 else os.path.join(K, "avenue_S0_secim.jsonl")
oz = {}
for l in open(os.path.join(K, "avenue_ozet.jsonl"), encoding="utf-8"):
    d = json.loads(l)
    oz[(d["vid"], d["f"])] = json.loads(d["ozet"])
L = open(kos, encoding="utf-8").read().splitlines()
T, D, Y = json.loads(L[0])["turler"], [json.loads(x) for x in L[1:]], {}
R = {}
for d in D:
    v, f = d["vid"], d["f"]
    if v not in Y:
        with contextlib.redirect_stdout(io.StringIO()):
            Y[v] = LB.load_labels("avenue", v)
    y = Y[v]
    c, an = y["cats"][max(f - 24, 0):f + 1].max(0), y["anom"][max(f - 24, 0):f + 1].max()
    g = [y["cat_names"][k] for k in np.nonzero(c)[0]] or (["(turu bilinmeyen)"] if an else ["(normal)"])
    for t in g:
        R.setdefault(t, []).append((d, oz[(v, f)]))
for t, S in sorted(R.items()):
    P = np.array([s[0]["p"] for s in S])
    n = {T[k]: int((P[:, k] >= .5).sum()) for k in range(len(T)) if (P[:, k] >= .5).any()}
    print("%-20s pencere %3d | uyarisiz %3.0f%% | %s | ort P %s" % (t, len(S), 100 * (P.max(1) < .5).mean(), n, dict(zip(T, P.mean(0).round(2)))))
for t in ("running", "throwing", "(normal)"):
    print("\n==", t)
    S = R[t]
    if t == "(normal)":
        S = sorted([s for s in S if max(s[0]["p"]) >= .5], key=lambda s: -max(s[0]["p"]))[::max(1, len([s for s in S if max(s[0]["p"]) >= .5]) // 14)]
    for d, o in S[:16]:
        p = d["p"]; i = int(np.argmax(p))
        print("%s f%4d P(yok) %.2f %s %.2f P(kosu) %.2f | kisi %s hiz %s once %s cift %s dusus %s titresim %s en-boy %s boy%% %s kucuk %s nesne %s" % (d["vid"], d["f"], 1 - sum(p), T[i], p[i], p[T.index("running")], o["people"], o.get("fastest_person_m_s"),
              o.get("fastest_before_m_s"), o.get("closest_pair"), o.get("sudden_height_drop_pct"), o.get("up_down_bounce_m"), o.get("lowest_height_to_width"), o.get("tallest_person_pct_of_picture"), o.get("small_fast_objects"), [(x["type"], x["confidence"]) for x in o["objects"][:3]]))
