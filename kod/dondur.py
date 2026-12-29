# -*- coding: utf-8 -*-
"""Dondurma: temiz testte kullanilan butun dosyalarin SHA-256 ozetleri (ON_KAYIT.md). Etiket okunmaz.
  python dondur.py yaz                -> kurallar/dondurma_ozetleri.txt
  python dondur.py denetle            -> listedeki dosyalar degismis mi?"""
import glob
import hashlib
import os
import sys

import common as C

BU = os.path.dirname(os.path.abspath(__file__))
LISTE = os.path.join(BU, "kurallar", "dondurma_ozetleri.txt")
KUME = ("ucsd", "behave", "caviar")


def h(y):
    s = hashlib.sha256()
    with open(y, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            s.update(b)
    return s.hexdigest()


def dosyalar():
    K = ["temiz_test.py", "temiz_kollar.py", "labels_yeni.py", "esit_butce.py", "etiketsiz_deger.py", "esik_etiketsiz.py", "sc_kol.py", "kare_auc.py", "common.py", "features.py",
         "rules.py", "kurallar_c.py", "ozet.py", "izin.py", "pc_kos.py", "s1_kos.py", "karar.py", "yaygin_rakipler.py", "yaygin_oto.py", "gecikme.py", "etiket_aktar.py",
         "yanlis_uyari.py", "s0_kos.py", "etiketsiz_kos.py", "etiketli_kos.py", "ozet2.py", "karma.py", "s1_kucuk.py", "mlp_np.py", "temiz_gpu_son.sh", "bagimsiz_denetim2.py", "canli_f1.py",
         "devam_24aralik/temiz_son.sh", "devam_24aralik/kollar.sh", "devam_24aralik/denetim2.sh", "devam_24aralik/butce_duyarlik.py", "devam_24aralik/ek_sayilar.py"]
    L = [os.path.join(BU, k) for k in K if os.path.exists(os.path.join(BU, k))]
    L += sorted(glob.glob(os.path.join(BU, "kurallar", "*.json"))) + sorted(glob.glob(os.path.join(BU, "sozlesme", "*.*")))
    for d in KUME:
        for a in (d, d + "_normal"):
            L += sorted(glob.glob(os.path.join(C.SONUC, "pc", a + "_*.npz")) + glob.glob(os.path.join(C.SONUC, "pc", a + "_*.jsonl")) + glob.glob(os.path.join(C.SONUC, "etiketsiz", a + "_*")))
            L += sorted(glob.glob(os.path.join(C.SONUC, "dumps", a, "*.jsonl")))
    # "ucsd_*" kalibi "ucsd_normal_*" dosyalarini da getirir: tekrar edenler atilir
    return [y for y in dict.fromkeys(os.path.abspath(y) for y in L) if y != os.path.abspath(LISTE)]


if __name__ == "__main__":
    kok = os.path.dirname(BU)
    if sys.argv[1] == "yaz":
        assert not os.path.exists(LISTE), "liste var: dondurma bir kez yapilir"
        L = dosyalar()
        with open(LISTE, "w", encoding="utf-8", newline="\n") as f:
            f.writelines("%s  %s\n" % (h(y), os.path.relpath(y, kok).replace(os.sep, "/")) for y in L)
        print(len(L), "dosya; listenin ozeti", h(LISTE))
    else:
        kotu = 0
        for s in open(LISTE, encoding="utf-8"):
            o, y = s.rstrip("\n").split("  ", 1)
            t = os.path.join(kok, y)
            if not os.path.exists(t) or h(t) != o:
                kotu += 1
                print("DEGISMIS:", y)
        print("listenin ozeti", h(LISTE), "| degisen dosya", kotu)
