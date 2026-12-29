# -*- coding: utf-8 -*-
"""Degerlendirme ciktilarindan (<veri>_sonuc<ek>.json) okunakli tablolar uretir; sayilar elle aktarilmaz.
python3 sonuc_tablosu.py ana|fark|tur|esit DOSYA.json [--kol S0 KD ...] [--grup hepsi varlik+kinematik] [--taban R0 C R]
"""
import argparse
import json
import os

ACIK = {"R0": "Ayarsız kurallar", "C": "Dil modelinin bir kez yazdığı kurallar", "C-T": "C + sahanın tipik değerleri", "S0": "**Karar modeli (asıl kol)**",
        "S0+": "S0, toplam uyarı olasılığıyla", "S0-P": "S0, düzeltilmiş özetle (sonradan)", "S0-P+": "S0-P, toplam uyarı olasılığıyla (sonradan)", "S0-T": "S0 + sahanın tipik değerleri",
        "S0-2G": "S0, seçenekler iki sırayla sorulur", "S0-canlı": "S0, kamera hızında canlı koşu", "S0-ideal": "S0, saniyede bir karar, gecikmesiz", "S0-11": "S0, tür başına ayrı soru (gecikmesiz)",
        "KD": "Kademeli: C, kararsız kalırsa S0", "KD-P": "Kademeli: C, kararsız kalırsa S0-P (sonradan)", "D": "Yalnız algılayıcı eşikleri", "R": "Etiketle ayarlanmış kurallar",
        "Rortak": "R, yalnız ortak türler", "M": "Etiketle eğitilmiş küçük ağ", "M10": "Aynı ağ, etiketlerin %10'u", "Hep uyarı": "Başvuru: hiç susmayan kol"}
ETIKETLI = {"D", "R", "Rortak", "M", "M10"}


def s(v, n=3):
    return ("%.*f" % (n, v)).replace(".", ",").replace("-", "−")


def f1(g):
    return "%s [%s–%s]" % (s(g["f1"]), s(g["ci"]["f1"][0]), s(g["ci"]["f1"][1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ne", choices=["ana", "fark", "tur", "esit"])
    ap.add_argument("dosya")
    ap.add_argument("--kol", nargs="*")
    ap.add_argument("--grup", nargs="*", default=["hepsi", "varlik+kinematik"])
    ap.add_argument("--taban", nargs="*", default=["R0", "C", "R"])
    a = ap.parse_args()
    d = json.load(open(os.path.expanduser(a.dosya), encoding="utf-8"))
    R = d["sonuc"]
    kol = [k for k in (a.kol or R) if k in R]
    if a.ne == "ana":
        print("| Kol | Açıklama | Etiket | Olay F1, bütün olaylar | Olay F1, varlık + kinematik | Yakalama | Yanlış uyarı (dk/saat) |\n|---|---|---|---|---|---|---|")
        for k in kol:
            h, v = R[k]["grup"]["hepsi"], R[k]["grup"]["varlik+kinematik"]
            print("| %s | %s | %s | %s | %s | %s | %s |" % (k, ACIK.get(k, ""), "–" if k == "Hep uyarı" else "var" if k in ETIKETLI else "yok", f1(h), f1(v), s(h["yakalama"], 2), s(h["ya_dk"], 1)))
    elif a.ne == "fark":
        AD = {"hepsi": "bütün olaylar", "varlik+kinematik": "varlık + kinematik", "turlu": "türü belli olaylar"}
        print("| Fark | " + " | ".join(AD.get(g, g) for g in a.grup) + " |\n|---" * 1 + "|---" * len(a.grup) + "|")
        for k in kol:
            for b in a.taban:
                h = [d["fark"].get("%s-%s %s" % (k, b, g)) for g in a.grup]
                if all(h):
                    print("| %s − %s | " % (k, b) + " | ".join("%s%s [%s; %s]" % ("+" if x[0] >= 0 else "", s(x[0]), s(x[1][0]), s(x[1][1])) for x in h) + " |")
    elif a.ne == "tur":
        T = d["tur_dokumu"]
        kol = [k for k in kol if k in T]
        print("| Tür | Olay | " + " | ".join(kol) + " |\n|---|---" + "|---" * len(kol) + "|")
        for t in T[kol[0]]:
            print("| %s | %d | " % (t, T[kol[0]][t][0]) + " | ".join("%d" % T[k][t][1] for k in kol) + " |")
    else:
        print("| Kol | Yakalama | Yanlış uyarı (dk/saat) |\n|---|---|---|")
        for k in kol:
            e = d["esit_yakalama"].get(k)
            if e:
                print("| %s | – | hedefe ulaşamıyor (en çok %s) |" % (k, s(e["en_yuksek_yakalama"], 2)) if e["esik"] is None else
                      "| %s | %s | %s [%s–%s] |" % (k, s(e["yakalama"], 2), s(e["ya_dk"], 1), s(e["ci"]["ya_dk"][0], 1), s(e["ci"]["ya_dk"][1], 1)))


if __name__ == "__main__":
    main()
