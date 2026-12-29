# -*- coding: utf-8 -*-
"""Dokum denetimi: (1) kare sayisi maske sayisiyla ayni mi, kare numaralari surekli mi; (2) kutular, ayni karelerde
resmi Ultralytics ciktisiyla (referans.json) uyusuyor mu. Etiket icerigi okunmaz (yalnizca maske dosyasinin uzunlugu)."""
import glob, json, os, sys
import numpy as np
P = os.path.expanduser("~/proje/")

def iou(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0]); h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0: return 0.0
    k = w * h
    return k / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - k)

def uzunluk(yol):
    with open(yol, "rb") as f:
        v = np.lib.format.read_magic(f); sh = (np.lib.format.read_array_header_1_0 if v == (1, 0) else np.lib.format.read_array_header_2_0)(f)[0]
    return sh[0]

def referans(d):
    R = json.load(open(P + "algi/referans.json")); top = es = sinif = 0; I = []
    for k, L in R.items():
        vid, kare = k.split("/"); y = os.path.join(d, vid + ".jsonl")
        if not os.path.exists(y): print("yok:", vid); continue
        fr = {}
        for l in open(y):
            r = json.loads(l); fr[r["f"]] = r
        o = [(x["c"], x["p"], (x["x"], x["y"], x["x"] + x["w"], x["y"] + x["h"])) for x in fr[int(kare[:-4])]["objs"]]
        for c, s, *b in L:
            top += 1; e = max(((iou(b, q[2]), q[0]) for q in o), default=(0, -1)); I.append(e[0]); es += e[0] >= 0.5; sinif += e[0] >= 0.5 and e[1] == c
        print(k, "referans", len(L), "hat", len(o), "IoU", [round(v, 2) for v in I[-len(L):]])
    print("eslesen %d/%d, sinifi ayni %d, ortalama IoU %.2f" % (es, top, sinif, float(np.mean(I)) if I else 0))

def sayilar(d, maske=None):
    n = kotu = 0; fps = []; uy = {}
    for y in sorted(glob.glob(d + "/*.jsonl")):
        f = [json.loads(l)["f"] for l in open(y)]; v = os.path.basename(y)[:-6]; m = json.load(open(y[:-6] + ".meta.json")); fps.append(m["fps_proc"] or 0)
        for k in m["pyds_warnings"]: uy[k] = uy.get(k, 0) + 1
        T = uzunluk(maske % v) if maske else None; n += len(f)
        if f != list(range(len(f))) or (T and T != len(f)): kotu += 1; print("SORUN", v, len(f), T, f[:3], f[-2:])
    print("%s: %d video, %d kare, sorunlu %d, isleme hizi ortanca %.0f kare/s, uyarilar %s" % (os.path.basename(d), len(fps), n, kotu, float(np.median(fps)) if fps else 0, uy))

if __name__ == "__main__":
    D = P + "sonuclar/dumps/"
    if "ref" in sys.argv[1:]: referans(sys.argv[2] if len(sys.argv) > 2 else D + "shanghaitech")
    else:
        sayilar(D + "shanghaitech", P + "veri/shanghaitech/testing/test_frame_mask/%s.npy"); sayilar(D + "avenue")
