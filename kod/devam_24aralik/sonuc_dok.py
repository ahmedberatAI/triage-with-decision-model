# -*- coding: utf-8 -*-
"""Temiz testin raporda kullanilacak sayilari, tek ekranda: kollar, farklar, kume basina yakalama ve bos uyari, tur dokumu.  python sonuc_dok.py [temiz|temiz_ucsd|gelistirme]"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
ad = sys.argv[1] if len(sys.argv) > 1 else "temiz"
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "sonuclar", "pc", ad + ".json"), encoding="utf-8"))
K = [k for k, v in d.items() if "f1_aralik" in v]
D = list(d[K[0]]["kume"])
print("%-7s %-24s %s | yakalama  kesinlik  yanlis dk/s | %s | %s" % ("kol", "F1 ort [%95]", " ".join("%-8s" % x[:8] for x in D), " ".join("olaysiz " + x[:6] for x in d[K[0]]["olaysiz"]), " ".join("AUC " + x[:6] for x in D)))
for k in sorted(K, key=lambda k: -d[k]["ortalama"][0]):
    x = d[k]
    print("%-7s %.3f [%.3f, %.3f]    %s | %.2f %.2f %5.1f | %s | %s" % (k, x["ortalama"][0], *x["f1_aralik"], " ".join("%.3f   " % x["kume"][a][0] for a in D), *x["ortalama"][1:], " ".join("%8.1f" % v for v in x["olaysiz"].values()), " ".join("%8.1f" % x["auc"][a] for a in D)))
print("\nkume basina [F1, yakalama, kesinlik, yanlis dk/saat]")
for k in ("R0", "R0A", "Ce", "S30e", "SC30e", "HEP"):
    if k in d:
        print("%-7s %s" % (k, "  ".join("%s: %.3f %.3f %.3f %5.1f" % ((a[:6],) + tuple(d[k]["kume"][a])) for a in D)))
print("\nfarklar")
for k, v in d.items():
    if "-" in k and "f1_aralik" not in v and "ortalama" in v:
        f, lo, hi = v["ortalama"]
        print("%-14s %+.3f [%+.3f, %+.3f] %s | %s" % (k, f, lo, hi, "USTUN" if lo > 0 else "GERIDE" if hi < 0 else "belirsiz", "  ".join("%s %+.3f [%+.3f, %+.3f]" % ((a[:6],) + tuple(v["kume"][a])) for a in D)))
print("\ntur dokumu: olay | kol: yakalanan (dogru turle) / o turden yanlis uyari (s)")
for a in D:
    t = d.get("tur_" + a)
    if t:
        for tur in t["R0"]:
            print("%-7s %-12s %3d | %s" % (a[:6], tur, t["R0"][tur][0], "  ".join("%s %d (%d) / %.0f" % ((k,) + tuple(t[k][tur][1:])) for k in ("R0", "Ce", "S30e", "SC30e") if k in t)))
