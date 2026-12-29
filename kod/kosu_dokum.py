# -*- coding: utf-8 -*-
"""Aciklama amacli (2. asamadan sonra): kosu olaylarinda izlerdeki hiz, iki ozetin yazdigi hiz ve modelin P(kosu) degeri."""
import contextlib
import io
import json
import os
import sys

import numpy as np

import common as C
import features as F
import labels as LB

ds = sys.argv[1]
fps = int(C.get_dataset_cfg(ds)["fps"])
E = os.path.join(C.SONUC, "etiketsiz")
adim = int(round(1.5 * fps))


def oku(kos, oz):
    O = {(d["vid"], d["f"]): json.loads(d["ozet"]) for d in map(json.loads, open(os.path.join(E, oz), encoding="utf-8"))}
    L = open(os.path.join(E, kos), encoding="utf-8").read().splitlines()
    t = json.loads(L[0])["turler"]
    return t, {(d["vid"], d["f"]): (d["p"], O[(d["vid"], d["f"])]) for d in map(json.loads, L[1:]) if (d["f"] + 1) % adim == 0}


T, A = oku("%s_S0_secim.jsonl" % ds, "%s_ozet.jsonl" % ds)
_, B = oku("%s_S0-P_secim.jsonl" % ds, "%s_ozetP.jsonl" % ds)
ay = C.load_json(os.path.join(E, "avenue_aktarim_ayar.json"))["R"]["cats"]["running"]
print("ayarli kosu kurali:", ay, "| 1 boy/s = 1.7 m/s")
k = T.index("running")
for v in sorted({x[0] for x in A}):
    with contextlib.redirect_stderr(io.StringIO()):
        y = LB.load_labels(ds, v)
    ev = C.runs(y["cats"][:, y["cat_names"].index("running")] > 0)
    if not ev:
        continue
    fr = F.load_jsonl(os.path.join(C.SONUC, "dumps", ds, v + ".jsonl"))
    X = F.compute_features(F.frames_dense(fr, len(y["anom"]), fps), fps=fps)
    s = X[:, F.fidx("spd_person_max")] * 1.7
    for b, e in ev[:40]:
        w = s[b:min(e + 1 + 2 * fps, len(s))]
        print("\n%s kosu %d-%d (%.1f s) | izlerdeki hiz: olayda en cok %.1f, >2.5 m/s %d kare, >3.2 m/s %d kare" % (v, b, e, (e - b + 1) / fps, s[b:e + 1].max(), (w > 2.5).sum(), (w > 3.2).sum()))
        for f in [f for f in range(adim - 1, len(s), adim) if b <= f <= e + 2 * fps]:
            for ad, D in (("S0  ", A), ("S0-P", B)):
                if (v, f) in D:
                    p, o = D[(v, f)]
                    i = int(np.argmax(p))
                    print("   f%5d %s hiz %-4s once %-18s kisi %2d | P(yok) %.2f P(kosu) %.2f en olasi %s %.2f" % (f, ad, o.get("fastest_person_m_s"), o.get("fastest_before_m_s"), o["people"], 1 - sum(p), p[k], T[i], p[i]))
