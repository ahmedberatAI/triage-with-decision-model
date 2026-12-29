# -*- coding: utf-8 -*-
"""NWPU: hangi kamerada bisiklet, arac ve kopek olagan? Yalnizca olaysiz egitim videolarindan, kartla ayni algilayici agirligiyla (YOLO11s).
  1) WSL:     bash nwpu_kare.sh                         -> her egitim videosundan saniyede bir kare (jpg)
  2) Windows: python nwpu_izin.py KARE_KLASORU          -> kod/sozlesme/nwpu_izin.json
Kural (veriye bakilmadan yazildi): tur, kameranin orneklenen karelerinin en az 3'unde 0,40 ve ustu guvenle goruluyorsa olagandir."""
import collections
import glob
import json
import os
import sys

GRUP = {"bicycle": (1,), "car": (2, 5, 7), "dog": (16,)}
ESIK, EN_AZ = 0.40, 3


def main():
    from ultralytics import YOLO
    kok, agirlik = sys.argv[1], sys.argv[2]
    P = sorted(glob.glob(os.path.join(kok, "*.jpg")))
    m, say, n = YOLO(agirlik), collections.defaultdict(collections.Counter), collections.Counter()
    for i in range(0, len(P), 32):
        for p, r in zip(P[i:i + 32], m.predict(P[i:i + 32], imgsz=640, conf=ESIK, verbose=False)):
            k, c = os.path.basename(p).split("_")[0], set(int(x) for x in r.boxes.cls.tolist())
            n[k] += 1
            for g, s in GRUP.items():
                say[k][g] += bool(c & set(s))
        if i % 640 == 0:
            print(i, "/", len(P), flush=True)
    d = {"kural": "olaysiz egitim videolarindan saniyede bir kare; tur en az %d karede %.2f ve ustu guvenle gorulurse olagan" % (EN_AZ, ESIK), "kare": dict(n), "sayim": {k: dict(v) for k, v in say.items()},
         "kamera": {k: sorted(g for g in GRUP if say[k][g] >= EN_AZ) for k in sorted(n)}}
    y = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sozlesme", "nwpu_izin.json")
    with open(y, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    print(collections.Counter(tuple(v) for v in d["kamera"].values()))


if __name__ == "__main__":
    main()
