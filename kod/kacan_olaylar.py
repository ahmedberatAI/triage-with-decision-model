# -*- coding: utf-8 -*-
"""S0'in kacirdigi olaylar: ne kadar kisa, izlerde bilgi var mi, diger kollar yakaliyor mu. YALNIZCA gelistirme bolmesi."""
import contextlib
import io
import json
import os
import sys

import numpy as np

import common as C
import etiketsiz_deger as D
import labels as LB
import s0_kos as S0

K = os.path.join(C.SONUC, "etiketsiz")
b = C.load_json(os.path.join(K, "shanghaitech_bolme.json"))
V = sorted(set(b["train"]) | set(b["val"]))
assert not set(V) & set(b["test"])
fps, gk = 24, 26
kos = sys.argv[1] if len(sys.argv) > 1 else os.path.join(K, "shanghaitech_S0_secim.jsonl")
z = {k: np.load(os.path.join(K, "shanghaitech_%s.npz" % y)) for k, y in (("R0", "R0"), ("C", "C"), ("R", "R_capraz"), ("M", "M_capraz"), ("D", "D_capraz"))}
T = {v: len(z["R0"][v]) for v in V}
S, bas = S0.s0_skor(kos, T, gk, 36)
S_, _ = S0.s0_skor(kos, T, 0, 36)
tur = bas["turler"]
oz = {}
for l in open(os.path.join(K, "shanghaitech_ozet.jsonl"), encoding="utf-8"):
    d = json.loads(l)
    if d["vid"] in T:
        oz[(d["vid"], d["f"])] = d
P = {}
for l in open(kos, encoding="utf-8").read().splitlines()[1:]:
    d = json.loads(l)
    P[(d["vid"], d["f"])] = d["p"]
o, q = D.pay(fps)
say = {}
print("kacan olaylar: video baslangic-bitis (sure s) tur | yakalayan diger kollar | pencerelerde S0'in en yuksek 2 olasiligi")
for v in V:
    with contextlib.redirect_stdout(io.StringIO()):
        y = LB.load_labels("shanghaitech", v)
    for s, e in C.runs(y["anom"] > 0):
        t = [y["cat_names"][k] for k in np.nonzero(y["cats"][s:e + 1].max(0))[0]] or ["?"]
        w = slice(max(s - o, 0), e + 1 + q)
        hit = S[v][w].max() >= .5
        gecikmesiz = S_[v][w].max() >= .5
        dig = [k for k in z if z[k][v][w].max() >= .5]
        for g in t:
            say.setdefault(g, [0, 0, 0, 0]); say[g][0] += 1; say[g][1] += hit; say[g][2] += gecikmesiz
        if hit:
            continue
        # olayla kesisen karar pencereleri (f-23..f)
        W = [f for f in range(35, T[v], 36) if f - 23 <= e and f >= s]
        print("%s %d-%d (%.1f) %s | %s | %d pencere%s" % (v, s, e, (e - s + 1) / fps, ",".join(t), ",".join(dig) or "hicbiri", len(W), "" if not gecikmesiz else " (gecikmesiz yakalardi)"))
        for f in W[:3]:
            p = np.array(P.get((v, f), [0] * len(tur))); i = np.argsort(-p)[:2]
            m = json.loads(oz[(v, f)]["ozet"])
            print("     f=%d P(hicbiri)=%.2f %s | hiz %s once %s nesne %s boy/en %s dusus %s titresim %s cift %s" % (f, 1 - p.sum(), ", ".join("%s %.2f" % (tur[k], p[k]) for k in i), m.get("fastest_person_m_s"),
                  m.get("fastest_before_m_s"), [(x["type"], x["confidence"], x["seen_pct"]) for x in m["objects"]], m.get("lowest_height_to_width"), m.get("sudden_height_drop_pct"), m.get("up_down_bounce_m"), m.get("closest_pair")))
print("\ntur: olay / yakalanan / gecikme olmasaydi", say)
