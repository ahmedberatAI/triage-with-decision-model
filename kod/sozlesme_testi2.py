# -*- coding: utf-8 -*-
"""Sozlesme degistirme testi, S1 duzeni (H2'nin ikinci bolumu; sozlesme_degisimi.py ve sozlesme_ek.py'nin yeni ozetle karsiligi).

Etiket okunmaz; beklenen yanit ozetteki olcumden cikar. Karar S1 kuralidir: 1 - P(uyari yok) >= 0,5 ve tur = en olasi uyari.
  serbest: (raporun tanimi) bir tur once uyari sayilir, sonra uyari listesinden cikarilip acikca serbest birakilir. Kanitin acik oldugu
           pencerelerde once o turun uyarisi, sonra hicbir uyari beklenmez. Turler: bisiklet, araba, motosiklet, kosu, bekleme.
  yasak  : yeni uyari "bag". Cantali pencerede bag uyarisi, cantasiz pencerede bag uyarisi olmamasi beklenir.
  sinir  : uyari olcume sayisal sinir koyar (hiz 1,2 m/s; bekleme 10 s; kisi sayisi 3). Siniri acikca asan ve asmayan pencereler.
           "tek": karsilastirmayi model yapar; "olgu": program siniri olcumle karsilastirir ve asilan siniri ozete yazar.
  yeni   : egitimde hic uyari turu olmamis sekiz nesne (bicak, sopa, at, ...). Olaysiz pencereye (egitimde kullanilmayan sahneler) o nesnenin
           algilama satiri eklenir. nesne+uyari: o turun uyarisi; nesne yok: o turun uyarisi yok; uyari sozlesmede yok: hicbir uyari yok.
  python sozlesme_testi2.py --ek ek.safetensors --ad S1 [--duzen yeni|eski]        -> sonuclar/pc/sozlesme2_<ad>.json
"""
import argparse
import copy
import os
import random

import numpy as np

import common as C
import karar as K
import ozet2 as Z
import s1_kos as S1
import s1_veri as V
import sozlesme_uret as SU

CANTA = ("backpack", "handbag", "suitcase")
UYARI = ("bicycle", "car", "truck", "bus", "motorcycle", "skateboard")
#         ad     alan   sinir eski tur     yeni ad        tanim                                                                                   asan      asmayan
SINIR = [("hiz", "hiz", 1.2, "running", "speeding", "a person moves faster than 1.2 m/s; this is a quiet zone where everyone must walk slowly", (1.4, 2.0), (0.3, 1.0)),
         ("bekleme", "kal", 10, "loitering", "overstaying", "a person stays around the same spot for more than 10 seconds; nobody may wait here", (13, 60), (1, 7)),
         ("kisi", "kisi", 3, "fighting", "large group", "the passage is meant for three people at most; a bigger number of people at once is an alert", (5, 99), (1, 2))]

ARA = ("car", "truck", "bus")
#           pencere kosulu, serbest birakma metni
SERBEST = {"bicycle": (lambda o: nes(o, ("bicycle",), 0.5, 50) and not nes(o, ARA + ("motorcycle", "skateboard"), 0, 0), "cyclists and their bicycles"),
           "car": (lambda o: nes(o, ARA, 0.5, 50) and not nes(o, ("bicycle", "motorcycle", "skateboard"), 0, 0), "passenger cars, vans and lorries"),
           "motorcycle": (lambda o: nes(o, ("motorcycle",), 0.5, 50) and not nes(o, ARA + ("bicycle", "skateboard"), 0, 0), "mopeds, scooters and motorcycles"),
           "running": (lambda o: o.get("hiz", 0) >= 3.0 and o.get("hiz_s", 0.8) >= 0.8 and "hiz_yarim" not in o and not nes(o, UYARI, 0, 0), "people who run or jog for exercise"),
           "loitering": (lambda o: o.get("kal", 0) >= 20 and o.get("hiz", 0) < 2.0 and not nes(o, UYARI, 0, 0), "people who wait here, however long")}
YENI = [("knife", "knife", "a person holds a knife or another blade", 1), ("baseball_bat", "bat", "a person carries a bat or a club", 1), ("horse", "horse", "a horse is on the walkway", 0),
        ("laptop", "laptop", "a laptop lies unattended on the walkway", 0), ("bottle", "bottle", "a bottle stands or lies on the walkway; glass is not allowed", 0), ("kite", "kite", "a kite is flown here", 0),
        ("skis", "skis", "a person carries skis", 1), ("potted_plant", "plant pot", "a plant pot blocks the walkway", 0)]


def nes(o, adlar, guven, oran):
    return any(x["t"] in adlar and x["g"] >= guven and x["s"] >= oran for x in o["nesne"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ek")
    ap.add_argument("--ad", required=True)
    ap.add_argument("--duzen", default="yeni", choices=["yeni", "eski"])
    ap.add_argument("--n", type=int, default=60)
    a = ap.parse_args()
    import pc_kos as PK
    m = PK.ac(a.ek)
    kendi = {t.strip().lower() for v in SU.TUR.values() for t in v[4]} | {t.strip().lower() for v in SU.SAYI for t in v[6]}
    assert not kendi & {x[5].lower() for x in SINIR}, "test cumlesi egitim cumleleri arasinda"
    W = [w for k in ("shanghaitech", "shanghaitech_normal") for w in S1.pencereler(k, 1.5) if not w["bos"]]
    s, R = K.sozlesme_yukle("shanghaitech"), {}

    def sec(kosul):
        L = [w for w in W if kosul(w["o"])]
        random.Random(0).shuffle(L)
        return L[:a.n]

    def olc(ad, soz, L, tur, beklenen, sinir=None):
        """tur None: hicbir uyari cikmamali. -> her pencere icin beklenene uydu mu"""
        t = [Z.metin(w["o"], SU.asilan(w["o"], sinir) if sinir else None) for w in L]
        p = S1.olasilik(S1.skorla(m, soz, t, 1.5, V.OLGU if sinir else "", a.duzen))
        u, e = 1.0 - p[:, 0] >= 0.5, p[:, 1:].argmax(1)
        k = u if tur is None else u & (e == list(soz["alerts"]).index(tur))
        ok = k == beklenen
        R[ad] = {"n": len(L), "beklenen": bool(beklenen), "uyan": int(ok.sum()), "p_uyari": [round(float(1 - x), 4) for x in p[:, 0]], "pencere": [[w["vid"], w["f"]] for w in L]}
        print("%-28s n %3d beklenen %-10s uyan %3d (%%%.0f)  P(uyari) ortanca %.3f" % (ad, len(L), "uyari" if beklenen else "uyari yok", ok.sum(), 100.0 * ok.mean() if len(L) else -1, np.median(1 - p[:, 0]) if len(L) else -1), flush=True)
        return ok

    for tur, (kosul, serbest) in SERBEST.items():
        izin = copy.deepcopy(s)
        del izin["alerts"][tur]
        izin["allowed"] = serbest
        L = sec(kosul)
        x, y = olc("serbest/%s/once" % tur, s, L, tur, True), olc("serbest/%s/sonra" % tur, izin, L, None, False)
        R["serbest/%s/cift" % tur] = {"n": len(L), "uyan": int((x & y).sum())}
    yasak = copy.deepcopy(s)
    yasak["alerts"]["bag"] = "a person carries a backpack, handbag or suitcase; bags are not allowed at this site"
    L = sec(lambda o: nes(o, CANTA, 0.5, 50) and not nes(o, UYARI, 0.0, 0))
    x, y = olc("yasak/once", s, L, None, False), olc("yasak/cantali", yasak, L, "bag", True)
    R["yasak/cift"] = {"n": len(L), "uyan": int((x & y).sum())}
    olc("yasak/cantasiz", yasak, sec(lambda o: not nes(o, CANTA, 0.0, 0) and not nes(o, UYARI, 0.0, 0)), "bag", False)
    for ad, alan, sinir, eski, yeni, tanim, ust, alt in SINIR:
        z = copy.deepcopy(s)
        z["alerts"] = {(yeni if q == eski else q): (tanim if q == eski else v) for q, v in z["alerts"].items()}
        P = {k: sec(lambda o: lo <= o.get(alan, -1) <= hi and not nes(o, UYARI, 0.0, 0)) for k, (lo, hi) in (("asan", ust), ("asmayan", alt))}
        for yaz in ("tek", "olgu"):
            for k, L in P.items():
                olc("%s/%s/%s" % (ad, yaz, k), z, L, yeni, k == "asan", [(alan, ">", sinir)] if yaz == "olgu" else None)
    # egitimde gecmeyen nesne turleri: yalnizca sozlesme metniyle tanimlanan yeni uyari
    adlar = {t for v in SU.TUR for t in [v.replace("nesne_", "")]}
    assert not adlar & {y[0] for y in YENI}
    B = [w for w in S1.pencereler("shanghaitech_normal", 1.5) + S1.pencereler("avenue_normal", 1.5)
         if not w["bos"] and (w["vid"][:2] in ("02", "04", "06", "08", "10", "12") or len(w["vid"]) == 2) and all(n["t"] in ("backpack", "handbag", "bench") for n in w["o"]["nesne"]) and w["o"]["kisi"] > 0]
    for q, (sinif, ad, tanim, tasinan) in enumerate(YENI):
        r = random.Random(100 + q)
        L = r.sample(B, min(40, len(B)))
        E = []
        for w in L:
            o = copy.deepcopy(w["o"])
            o["nesne"] = [{"t": sinif, "g": round(r.uniform(0.5, 0.9), 2), "s": r.randint(50, 100), "v": round(r.uniform(0.8, 1.6), 1) if tasinan else 0.0, "k": bool(tasinan)}] + o["nesne"]
            if "j" in o:
                o["j"]["objects"] = [{"type": sinif, "confidence": o["nesne"][0]["g"], "seen_pct": o["nesne"][0]["s"]}] + o["j"]["objects"]
            E.append(dict(w, o=o))
        z = copy.deepcopy(s)
        z["alerts"][ad] = tanim
        olc("yeni/%s/nesne+uyari" % sinif, z, E, ad, True)
        olc("yeni/%s/nesne yok" % sinif, z, L, ad, False)
        olc("yeni/%s/uyari yok" % sinif, s, E, None, False)
    for g in ("serbest", "yasak", "yeni"):
        for son in (("once", "sonra", "cift") if g == "serbest" else ("once", "cantali", "cantasiz", "cift") if g == "yasak" else ("nesne+uyari", "nesne yok", "uyari yok")):
            K_ = [v for k, v in R.items() if k.startswith(g + "/") and k.endswith("/" + son)]
            print("%-8s %-12s toplam %d/%d (%%%.0f)" % (g, son, sum(v["uyan"] for v in K_), sum(v["n"] for v in K_), 100.0 * sum(v["uyan"] for v in K_) / max(sum(v["n"] for v in K_), 1)))
    C.save_json(os.path.join(S1.PC, "sozlesme2_%s.json" % a.ad), R)


if __name__ == "__main__":
    main()
