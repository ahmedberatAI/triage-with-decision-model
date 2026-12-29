# -*- coding: utf-8 -*-
"""Normal video testi: yanlis uyarilar hangi videolardan ve hangi turlerden geliyor? python3 normal_dokum.py [kume]"""
import os
import sys

import numpy as np

import common as C
import etiketsiz_kos as EK
import s0_kos as S0

ds = sys.argv[1] if len(sys.argv) > 1 else "shanghaitech"
fps, ch = C.get_dataset_cfg(ds)["fps"], C.get_dataset_cfg(ds)["cats"]
kol = {}
for k in ("R0", "C", "D", "R", "M"):
    z = np.load(os.path.join(EK.KOK, "%s_normal_%s.npz" % (ds, k)))
    kol[k] = {v: z[v] for v in z.files}
T = {v: len(s) for v, s in kol["R0"].items()}
kol["S0"], _ = S0.s0_skor(os.path.join(EK.KOK, "%s_normal_S0_secim.jsonl" % ds), T, int(round(1.098 * fps)), int(round(1.5 * fps)))


def sure(s):
    return np.bincount(s.argmax(1)[s.max(1) >= 0.5], minlength=len(ch)) / float(fps)


D = {k: {v: sure(s) for v, s in S.items()} for k, S in kol.items()}
for tur in ("car", "running", "loitering") if ds == "shanghaitech" else ("too_close", "running", "dancing"):
    j = ch.index(tur)
    V = sorted(T, key=lambda v: -D["S0"][v][j])[:8]
    print("\n%s: S0 toplam %.0f s; en cok veren videolar (sure s: video, S0, C, R0, D, R, M)" % (tur, sum(D["S0"][v][j] for v in T)))
    for v in V:
        if D["S0"][v][j] > 0:
            print("  %-12s %5.1f s  " % (v, T[v] / fps) + "  ".join("%s %.1f" % (k, D[k][v][j]) for k in ("S0", "C", "R0", "D", "R", "M")))
print("\nsahne basina yanlis uyari (dk/saat):")
sah = sorted({v.split("_")[0] for v in T})
for s in sah:
    V = [v for v in T if v.split("_")[0] == s]
    t = sum(T[v] for v in V) / fps
    print("  sahne %s  %4.1f dk  " % (s, t / 60) + "  ".join("%s %.1f" % (k, 60 * sum(D[k][v].sum() for v in V) / t) for k in ("S0", "C", "R0", "D", "R", "M")))
print("\nhic uyari vermeyen video orani: " + "  ".join("%s %.2f" % (k, np.mean([D[k][v].sum() == 0 for v in T])) for k in ("S0", "C", "R0", "D", "R", "M")))
if ds == "shanghaitech":  # aciklayici: 02 numarali sahnenin sag ust kosesinde gercek bir otopark var; hicbir kola bolge bilgisi verilmedi
    kol["KD"], _ = EK.kademeli(kol["C"], kol["S0"], fps)
    V = sorted(v for v in T if not v.startswith("02_"))
    pick = np.random.RandomState(0).randint(0, len(V), (2000, len(V)))
    n = {k: np.array([[(kol[k][v].max(1) >= 0.5).sum(), T[v]] for v in V], float) for k in ("R0", "C", "S0", "KD", "D", "R", "M")}
    dk = lambda x: 60 * x[..., 0] / x[..., 1]  # noqa: E731
    print("\n02 sahnesi disinda (%d video, %.1f dk), yanlis uyari dk/saat:" % (len(V), sum(T[v] for v in V) / fps / 60))
    for k in n:
        print("  %-3s %.1f [%.1f-%.1f]" % (k, dk(n[k].sum(0)), *np.percentile(dk(n[k][pick].sum(1)), [2.5, 97.5])))
    for a, b in (("S0", "C"), ("S0", "R0"), ("S0", "R"), ("KD", "C"), ("KD", "R")):
        f = lambda x, y: dk(x) - dk(y)  # noqa: E731
        print("  %s - %s %+.1f [%+.1f; %+.1f]" % (a, b, f(n[a].sum(0), n[b].sum(0)), *np.percentile(f(n[a][pick].sum(1), n[b][pick].sum(1)), [2.5, 97.5])))
