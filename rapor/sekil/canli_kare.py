# -*- coding: utf-8 -*-
"""Raporun ilk sekli: kartta canli kosulan gosterim akisindan kareler (kisi baslari bulanik) ve zaman seridi verisi.
  python canli_kare.py GOSTERIM.mp4 KLASOR(c29_gosterim_tr) BITIS_EPOCH  -> sekil/canli_*.jpg, sonuclar/pc/c29_gosterim.json"""
import json
import os
import sys

import cv2
import numpy as np

BU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BU, "..", "..", "kod"))
import canli2  # noqa: E402
import common as C  # noqa: E402

FPS, KLIP = 24.0, [("01_0014", 265), ("01_0015", 433), ("01_0016", 337), ("01_0130", 337)]
mp4, d, bitis = sys.argv[1], sys.argv[2], float(sys.argv[3])
L = [json.loads(l) for l in open(os.path.join(d, "gosterim01.jsonl"), encoding="utf-8")]
k = json.load(open(os.path.join(d, "gosterim01.karar.json"), encoding="utf-8"))
j = k["turler"].index("tekerlekli")
S = canli2.canli_skor(L, len(k["turler"]), FPS)
uy = lambda m: [[round(a / FPS, 2), round((b + 1) / FPS, 2)] for a, b in C.runs(m)]  # noqa: E731
import temiz_test as TT  # noqa: E402
E, o, bas = [], 0, []
for v, n in KLIP:
    y = TT.etiket("shanghaitech", {v: n})[v]
    ct = list(y["cat_names"])
    m = y["cats"][:, [ct.index(x) for x in ("bicycle", "car", "motorcycle", "skateboarding", "hand_truck")]].max(1) > 0
    E += [[a + o / FPS, b + o / FPS] for a, b in uy(m)]
    bas.append(o / FPS)
    o += n
I = np.array([[float(x) for x in l.split()] for l in open(os.path.join(d, "izleme.txt")) if len(l.split()) == 8])
t0 = bitis - len(L) / FPS - L[-1]["pl_ms"] / 1000.0
G = [[round(float(a - t0), 1), round(float(b) / 10, 1), round(float(c) / 1000, 1)] for a, b, c in I[:, [0, 1, 3]] if -1 <= a - t0 <= len(L) / FPS + 1]
g = k["degisim"][0]
KS = [float(x) for x in sys.argv[4:]] or [7.9, 24.9, 39.5, 48.15]
R = {"kare_s": KS, "sure": len(L) / FPS, "klip": bas, "olay": [[round(a, 2), round(b, 2)] for a, b in E], "uyari": uy(S[:, j] >= 0.5), "eklendi": g["kare"] / FPS, "hazir": g["kare"] / FPS + g["hazir_ms"] / 1000, "ilk_karar": g["kare"] / FPS + g["ilk_karar_ms"] / 1000, "gpu": G,
     "karar": [[round(x["f"] / FPS + x["kareden_karara_ms"] / 1000, 2), round(x["p"][1 + x["turler"].index("tekerlekli")], 3)] for x in k["karar"]]}
json.dump(R, open(os.path.join(BU, "..", "..", "sonuclar", "pc", "c29_gosterim.json"), "w"), indent=1)
print({a: b for a, b in R.items() if a not in ("gpu",)})
c = cv2.VideoCapture(mp4)
K = []
while True:
    ok, im = c.read()
    if not ok:
        break
    K.append(im)
for n, t in enumerate(KS):
    i = int(round(t * FPS))
    im, r = K[i].copy(), L[i]
    s = im.shape[1] / float(r["W"])
    O = [(q["c"], [int(q[z] * s) for z in ("x", "y", "w", "h")], q["p"]) for q in r["objs"] if q["p"] >= 0.3]
    for cl, (x, y, w, h), p in O:
        if cl == 0:
            a, b, e, f = max(x, 0), max(int(y - .05 * h), 0), min(x + w, im.shape[1]), min(int(y + .27 * h), im.shape[0])
            if e - a > 2 and f - b > 2:
                q = max(int(w * .7) | 1, 7)
                im[b:f, a:e] = cv2.GaussianBlur(im[b:f, a:e], (q, q), 0)
    for cl, (x, y, w, h), p in O:  # buyuk aracta surucu camlari
        if cl in (2, 5, 7) and w > 90:
            a, b, e, f = int(x + .45 * w), int(y + .18 * h), int(x + .93 * w), int(y + .56 * h)
            im[b:f, a:e] = cv2.GaussianBlur(im[b:f, a:e], (31, 31), 0)
    G_, Y_ = im.shape[1], im.shape[0]
    T = [q for q in O if q[0] in (1, 2, 3, 5, 7, 36)]
    kg = int(G_ * 0.68)
    ky = int(kg * 0.56)
    mx, my = (T[0][1][0] + T[0][1][2] / 2, T[0][1][1] + T[0][1][3] / 2) if T else (G_ / 2, Y_ / 2)
    x0, y0 = int(min(max(mx - kg * .5, 0), G_ - kg)), int(min(max(my - ky * .55, 0), Y_ - ky))  # konuya yakin kirpma
    im = cv2.resize(im[y0:y0 + ky, x0:x0 + kg], (1120, 627), interpolation=cv2.INTER_CUBIC)
    z_ = 1120.0 / kg
    for cl, (x, y, w, h), p in T:
        cv2.rectangle(im, (int(z_ * (x - x0 - 3)), int(z_ * (y - y0 - 3))), (int(z_ * (x + w - x0 + 3)), int(z_ * (y + h - y0 + 3))), (224, 125, 37), 6, cv2.LINE_AA)
    cv2.imwrite(os.path.join(BU, "canli_%d.jpg" % (n + 1)), im, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(n + 1, t, [(C_, round(p, 2)) for C_, _, p in O if C_ != 0], "uyari", round(float(S[i, j]), 2))
