# -*- coding: utf-8 -*-
"""Puanlamadan ONCE, yalniz etiketler: birbirinden bagimsiz yazilmis iki okuyucu (labels_yeni.py, bagimsiz_denetim2.py) gercek dosyalarda ayni kareleri mi isaretliyor? Hicbir kolun puani okunmaz.
  python devam_24aralik/etiket_uyum.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bagimsiz_denetim2 as B  # noqa: E402
import common as C  # noqa: E402
import labels_yeni as LY  # noqa: E402

for ds in ("ucsd", "behave", "caviar"):
    fps = C.get_dataset_cfg(ds)["fps"]
    with np.load(os.path.join(C.SONUC, "etiketsiz", ds + "_R0.npz")) as z:
        T = {v: z[v].shape[0] for v in z.files}  # yalniz kare sayisi
    D, soz, olay, fark, tur, sure = B.dogruluk(ds, T), {}, 0, 0, {}, [0, 0, 0]
    bos = []
    for v in sorted(T):
        E = LY.caviar(v, T[v], sozluk=soz) if ds == "caviar" else LY.yukle(ds, v, T[v])
        fark += int(((E["anom"] > 0) != D[v][0]).sum() + (E["belirsiz"] != D[v][1]).sum())
        r = C.runs(E["anom"] > 0)
        olay += len(r)
        if not len(r):
            bos.append(v)
        for j, ad in enumerate(E["cat_names"]):
            q = C.runs(E["cats"][:, j] > 0)
            if len(q):
                x = tur.setdefault(ad, [0, 0.0])
                x[0] += len(q)
                x[1] += float(E["cats"][:, j].sum()) / fps
        sure[0] += T[v]
        sure[1] += int((E["anom"] > 0).sum())
        sure[2] += int(E["belirsiz"].sum())
    print("%s: %d klip, %.1f dk, %d olay, olayli %.1f dk, sayilmayan %.1f dk | iki okuyucu arasinda farkli kare %d | tur %s" % (ds, len(T), sure[0] / fps / 60, olay, sure[1] / fps / 60, sure[2] / fps / 60, fark, {k: (a, round(b, 1)) for k, (a, b) in tur.items()}))
    print("   olaysiz klip:", len(bos), bos[:30])
    if ds == "caviar":  # hiza: XML'deki kare sayisi ile videonun kare sayisi
        import glob
        import xml.etree.ElementTree as ET
        son = {v: max(int(f.get("number")) for y in glob.glob(os.path.join(LY.VERI, ds, "dogruluk", v, "*.xml")) for f in ET.parse(y).getroot().iter("frame")) + 1 for v in T}
        print("   video - etiket kare farki:", {v: T[v] - son[v] for v in T if T[v] != son[v]} or "yok")
    if ds == "ucsd":
        print("   etiketin videodan tasan karesi:", sum(b > T[v] for v in T for L in [LY.ucsd_oku(open(__import__("glob").glob(os.path.join(LY.VERI, "ucsd", "dogruluk", "**", "UCSD%s.m" % v[:4]), recursive=True)[0], encoding="latin-1").read())] for a, b in L[int(v[-3:]) - 1]))
        print("   klip basina en uzun etiketsiz bas:", max(int(np.argmax(D[v][0])) for v in T), "kare")
    if soz:
        for i, ad in enumerate(("kutu", "hareket", "rol", "baglam", "durum")):
            s = {}
            for k, n in soz.items():
                s[k[i]] = s.get(k[i], 0) + n
            print("  ", ad, s)
