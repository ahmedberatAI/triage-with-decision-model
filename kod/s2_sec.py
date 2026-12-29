# -*- coding: utf-8 -*-
"""S2 durak secimi, 24 Aralik 12.24 kaydindaki kural: iki gelistirme kumesinin test videolarinda bilesik F1 (esik 0,5) ortalamasi en yuksek durak;
en iyiyle farki 0,01'den kucuk duraklarin en erkeni alinir. Sonucu ON_KAYIT.md'ye ekler, secilen adimi ~/proje/egitim/s2_secim.txt'ye yazar.
  python s2_sec.py [--yazma]"""
import os
import sys
import time

import numpy as np

import common as C
import esit_butce as EB
import temiz_test as TT

if __name__ == "__main__":
    PC = os.path.join(C.SONUC, "pc")
    D = [d for d in range(100, 2500, 100) if all(os.path.exists(os.path.join(PC, "%s_S2k%d.jsonl" % (k, d))) for k in ("shanghaitech", "avenue"))]
    F = {}
    for ds in ("shanghaitech", "avenue"):
        fps = C.get_dataset_cfg(ds)["fps"]
        S = EB.yukle(ds, ds, [], ek_kol=["S2k%d=S2k%d" % (d, d) for d in D])
        E = TT.etiket(ds, {v: len(s) for v, s in S["R0"].items()})
        for d in D:
            F.setdefault(d, []).append(TT.olc(np.concatenate([TT.bolum_sayim(E[v]["anom"], E[v]["anom"], S["S2k%d" % d][v].max(1) >= 0.5, fps, E[v].get("belirsiz")) for v in sorted(E)]).sum(0)))
    o = {d: float(np.mean([x[0] for x in F[d]])) for d in D}
    en = max(o.values())
    sec = min(d for d in D if o[d] > en - 0.01)
    for d in D:
        print("%5d  F1 ShanghaiTech %.3f Avenue %.3f ortalama %.3f | yakalama %.2f / %.2f | yanlis uyari %.1f / %.1f dk/saat%s" % (d, F[d][0][0], F[d][1][0], o[d], F[d][0][1], F[d][1][1], F[d][0][3], F[d][1][3], "  <- secilen" if d == sec else ""))
    if "--yazma" not in sys.argv:
        with open(os.path.join(C.KOK, "kod", "ON_KAYIT.md") if hasattr(C, "KOK") else "ON_KAYIT.md", "a", encoding="utf-8", newline="\n") as f:
            f.write("- %s: **S2'nin durağı seçildi (12.24 kaydındaki kural): %d. adım.** F1 ShanghaiTech / Avenue / ortalama: %s.\n" % (
                time.strftime("%d Aralık, %H.%M"), sec, "; ".join(("%d. adım %.3f / %.3f / %.3f" % (d, F[d][0][0], F[d][1][0], o[d])).replace("0.", "0,") for d in D)))
        with open(os.path.expanduser("~/proje/egitim/s2_secim.txt"), "w") as f:
            f.write("%d\n" % sec)
