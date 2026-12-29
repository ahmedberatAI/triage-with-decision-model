# -*- coding: utf-8 -*-
"""Puanlamadan ONCE: CAVIAR'da etiket kutulari ile algilayici kutulari zaman icinde hizali mi? Kayma, ortalama en iyi IoU'yu en buyuk yapan kare farkidir. Kol puani okunmaz."""
import glob
import json
import os
import sys
import xml.etree.ElementTree as ET

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common as C  # noqa: E402

K = os.path.expanduser("~/proje/veri/caviar/dogruluk")


def iou(a, b):
    x, y = np.maximum(a[:, None, :2], b[None, :, :2]), np.minimum(a[:, None, 2:], b[None, :, 2:])
    i = np.clip(y - x, 0, None).prod(2)
    s = lambda q: (q[:, 2:] - q[:, :2]).prod(1)  # noqa: E731
    return i / (s(a)[:, None] + s(b)[None] - i + 1e-9)


W = [int(x) for x in sys.argv[1:3]] or [384, 288]
for v in sorted(os.listdir(K)):
    G = {}
    for y in glob.glob(os.path.join(K, v, "*.xml")):
        for fr in ET.parse(y).getroot().iter("frame"):
            L = G.setdefault(int(fr.get("number")), [])
            for o in fr.iter("object"):
                b = o.find("box")
                w, h, x, z = (float(b.get(k)) for k in ("w", "h", "xc", "yc"))
                if h > 20:
                    L.append([(x - w / 2) / W[0], (z - h / 2) / W[1], (x + w / 2) / W[0], (z + h / 2) / W[1]])
    D = {}
    for l in open(os.path.join(C.SONUC, "dumps", "caviar", v + ".jsonl"), encoding="utf-8"):
        d = json.loads(l)
        B = [[o["x"] / d["W"], o["y"] / d["H"], (o["x"] + o["w"]) / d["W"], (o["y"] + o["h"]) / d["H"]] for o in d.get("objs") or [] if int(o.get("c", -1)) == 0]
        if B:
            D[int(d["f"])] = np.array(B, float)
    M = max(x.max() for x in D.values()) if D else 0
    r = {}
    for k in range(-120, 121, 2):
        s = [iou(np.array(G[t]), D[t + k]).max(1).mean() for t in range(0, max(G) + 1, 3) if G.get(t) and t + k in D]
        if len(s) > 20:
            r[k] = float(np.mean(s))
    e = max(r, key=r.get) if r else None
    print("%-24s etiket kare %4d-%4d | kutu olcegi en buyuk %.2f | en iyi kayma %s, IoU %.2f | kaymasiz %.2f" % (v, min(G), max(G), M, e, r.get(e, 0), r.get(0, 0)), flush=True)
