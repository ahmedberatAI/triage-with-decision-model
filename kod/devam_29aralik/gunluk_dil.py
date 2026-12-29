# -*- coding: utf-8 -*-
"""D5: nesneye karsilik gelmeyen, gunluk dille soylenen durumlar. Pencereler gercek kayitlarin olcumleridir; metne hicbir sey eklenmez. Beklenen yanit
olcumden cikar (acikca var / acikca yok araliklari). Sozlesme: ShanghaiTech'in yalniz nesne turleri + yeni cumle (davranis turleri cumleyle cakismasin diye yok).
  python devam_29aralik/gunluk_dil.py --say | --sahte | (bos: kos)   -> sonuclar/pc/gunluk_dil.json"""
import argparse
import copy
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import common as C  # noqa: E402
import karar as K  # noqa: E402
import ozet2 as Z  # noqa: E402
import s1_kos as S1  # noqa: E402

N, ESIK = 40, 0.60
NESNE = ("bicycle", "car", "motorcycle", "skateboarding", "hand_truck")
TEKER = ("bicycle", "car", "truck", "bus", "motorcycle", "skateboard", "train")
#         ad        olcum alani                        var           yok         Ingilizce (ad, cumle)                                          Turkce (ad, cumle)
DURUM = [("acele", "fastest_person_m_s", (3.0, 9.0), (0.2, 1.3), ("person in a hurry", "somebody is rushing through; people should move calmly here"),
          ("telaşlı kişi", "biri telaşla koşturuyor; burada sakin yürünmeli")),
         ("kalabalik", "people", (10, 99), (1, 2), ("crowd", "a crowd has gathered on the walkway"), ("kalabalık", "yaya yolunda kalabalık oluşmuş")),
         ("yerde", "lowest_height_to_width", (0.0, 0.7), (2.2, 9.0), ("person on the ground", "somebody is lying down or has collapsed"), ("yerdeki kişi", "biri yerde yatıyor ya da yere yığılmış")),
         ("oyalanan", "staying_in_place_s", (30, 999), (0, 4), ("lingering person", "somebody has been hanging around the same spot for quite a while"),
          ("oyalanan kişi", "biri epeydir aynı yerde dolanıp duruyor")),
         ("yakin", "tallest_person_pct_of_picture", (75, 100), (5, 35), ("view blocked", "somebody stands so close to the camera that they block much of the view"),
          ("görüş kapandı", "biri kameraya o kadar yakın ki görüntünün büyük bölümünü kapatıyor")),
         ("yalniz", "people", (1, 1), (4, 99), ("lone person", "somebody is out here all alone; people should come in groups"), ("yalnız kişi", "burada tek başına biri var; buraya yalnız gelinmemeli"))]


def pencereler():
    W = [dict(w, kume=k) for k in ("shanghaitech", "shanghaitech_normal", "avenue", "avenue_normal") for w in S1.pencereler(k, 1.5) if not w["bos"]]
    return [w for w in W if not any(n["type"] in TEKER for n in w["o"]["j"]["objects"]) and w["o"]["j"].get("people", 0) > 0]


def sec(W, alan, ar, r):
    L = [w for w in W if alan in w["o"]["j"] and ar[0] <= w["o"]["j"][alan] <= ar[1]]
    return L, r.sample(L, min(N, len(L)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--say", action="store_true")
    ap.add_argument("--sahte", action="store_true")
    a = ap.parse_args()
    assert Z.SURUM == 0
    W, s = pencereler(), K.sozlesme_yukle("shanghaitech")
    s = dict(s, alerts={k: v for k, v in s["alerts"].items() if k in NESNE})
    m = None
    if not (a.say or a.sahte):
        import pc_kos as PK
        m = PK.ac(None)
    R = {"esik": ESIK, "havuz": len(W), "kosul": {}}
    for q, (ad, alan, var, yok, en, tr) in enumerate(DURUM):
        r = random.Random(500 + q)
        S = {"var": sec(W, alan, var, r), "yok": sec(W, alan, yok, r)}
        if a.say:
            print("%-10s %-30s var %5d  yok %5d" % (ad, alan, len(S["var"][0]), len(S["yok"][0])))
            continue
        for dil, (t, c) in (("en", en), ("tr", tr)):
            z = copy.deepcopy(s)
            z["alerts"][t] = c
            i = list(z["alerts"]).index(t)
            for kosul, (_, L) in S.items():
                M = [Z.metin(w["o"]) for w in L]
                lg = np.random.RandomState(q).randn(len(L), len(z["alerts"]) + 1) if a.sahte else S1.skorla(m, z, M, 1.5, "", "eski")
                p = S1.olasilik(np.asarray(lg, float))
                y = (1 - p[:, 0] >= ESIK) & (p[:, 1:].argmax(1) == i)
                R["kosul"]["%s/%s/%s" % (ad, dil, kosul)] = {"tur": t, "sira": i, "n": len(L), "uyan": int(y.sum() if kosul == "var" else (~y).sum()), "pencere": [[w["kume"], w["vid"], w["f"], w["o"]["j"][alan]] for w in L],
                                                             "p": [[round(float(v), 5) for v in x] for x in p]}
                if not a.sahte:
                    print("%-10s %s %-4s beklenene uyan %2d/%2d" % (ad, dil, kosul, R["kosul"]["%s/%s/%s" % (ad, dil, kosul)]["uyan"], len(L)), flush=True)
    if a.sahte:
        print("sahte kosu tamam", len(R["kosul"]))
    elif not a.say:
        for dil in ("en", "tr"):
            print(dil, {k: "%d/%d" % tuple(sum(v[x] for q, v in R["kosul"].items() if q.endswith("/%s/%s" % (dil, k))) for x in ("uyan", "n")) for k in ("var", "yok")})
        C.save_json(os.path.join(S1.PC, "gunluk_dil.json"), R)


if __name__ == "__main__":
    main()
