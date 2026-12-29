# -*- coding: utf-8 -*-
"""Sozlesme degistirme testi (rapor H2, ikinci bolum): yalnizca metin degisince karar beklenen yonde degisiyor mu?

Etiket okunmaz. Beklenen yanit, ozetteki olcumden dogrudan cikar (or. algilayici bisikleti gordu; hiz 1.4-2.0 m/s).
Pencereler skorlar gorulmeden belirlenmis kosullarla ve sabit tohumla secilir. Karar: P >= 0.5. Iki duzende de olculur:
"secim" (butun turler tek soruda, turun secenek olasiligi) ve "soru" (o tur icin evet/hayir sorusu).
  izin     : bisiklet uyarisi kaldirilir, bisiklete acikca izin verilir. Bisikletli pencerede Evet -> Hayir beklenir.
  yasak    : yeni uyari "bag" (canta tasimak). Cantali pencerede Evet, cantasiz pencerede Hayir beklenir.
  hiz      : kosu uyarisi "1.2 m/s ustu hareket" olur. 1.4-2.0 m/s pencerede Hayir -> Evet beklenir.
python3 sozlesme_degisimi.py --model X.gguf --ozetler ozetler.jsonl --out sonuc.json
"""
import argparse
import copy
import json
import os
import random

import common as C
import karar as K

CANTA = ("backpack", "handbag", "suitcase")


def nes(o, adlar, guven, oran):
    return any(x["type"] in adlar and x["confidence"] >= guven and x["seen_pct"] >= oran for x in o["objects"])


def testler(s):
    izin = copy.deepcopy(s)
    del izin["alerts"]["bicycle"]
    izin["allowed"] = "bicycles, ridden or pushed"
    yasak = copy.deepcopy(s)
    yasak["alerts"]["bag"] = "a person carries a backpack, handbag or suitcase; bags are not allowed at this site"
    hiz = copy.deepcopy(s)
    hiz["alerts"]["running"] = "a person moves faster than 1.2 m/s; this is a quiet zone where everyone must walk slowly"
    bis = lambda o: nes(o, ("bicycle",), 0.5, 50)  # noqa: E731
    orta = lambda o: 1.4 <= o.get("fastest_person_m_s", 0) <= 2.0 and not o["objects"]  # noqa: E731
    # (ad, sozlesme, soru turu, pencere kosulu, beklenen yanit, karsilastirma)
    return [("izin/once", s, "bicycle", bis, True), ("izin/sonra", izin, "bicycle", bis, False),
            ("yasak/cantali", yasak, "bag", lambda o: nes(o, CANTA, 0.5, 50), True),
            ("yasak/cantasiz", yasak, "bag", lambda o: not nes(o, CANTA, 0.0, 0), False),
            ("hiz/once", s, "running", orta, False), ("hiz/sonra", hiz, "running", orta, True)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--ozetler", required=True)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(os.path.expanduser(a.ozetler), encoding="utf-8") as f:
        W = [json.loads(l) for l in f]
    W = [(w["vid"], w["f"], w["ozet"], json.loads(w["ozet"])) for w in W if not w["bos"]]
    km = K.KararMotoru(a.model)
    s = K.sozlesme_yukle("shanghaitech")
    R, once = {}, None
    for ad, soz, tur, kosul, bek in testler(s):
        sec = [w for w in W if kosul(w[3])]
        random.Random(0).shuffle(sec)
        sec = sec[:a.n]
        m = K.onek_metni(soz)
        if m != once:
            km.onek(m)
            once = m
        turler = list(soz["alerts"])
        E = km.sorular([K.soru_metni(tur)])
        S = km.sorular([K.secim_metni(turler)], len(turler) + 1) if tur in turler else None
        for duzen, Q in (("secim", S), ("soru", E)):
            if Q is None:  # tur sozlesmeden cikti: secim sorusunda hic secenek degil
                continue
            P = []
            for w in sec:
                lg = km.karar(w[2], Q)[0]
                P.append(float(K.p_secim(lg, km.sicaklik)[0][1 + turler.index(tur)] if duzen == "secim" else K.p_evet(lg, km.sicaklik)[0]))
            ok = sum((p >= 0.5) == bek for p in P)
            R[ad + "/" + duzen] = {"n": len(P), "beklenen": "Evet" if bek else "Hayir", "uyan": ok, "oran": round(ok / max(len(P), 1), 3),
                                   "p": [round(p, 4) for p in P], "pencere": [[w[0], w[1]] for w in sec]}
            print(ad, duzen, "n", len(P), "beklenen", "Evet" if bek else "Hayir", "uyan %d (%.0f%%)" % (ok, 100.0 * ok / max(len(P), 1)), flush=True)
    for t, d in (("izin", "soru"), ("hiz", "soru"), ("hiz", "secim")):  # ayni pencerelerde olasiligin beklenen yonde degisme orani
        x, y = R["%s/once/%s" % (t, d)]["p"], R["%s/sonra/%s" % (t, d)]["p"]
        yon = sum((v < u) if t == "izin" else (v > u) for u, v in zip(x, y))
        R["%s/yon/%s" % (t, d)] = {"n": len(x), "dogru_yon": yon, "oran": round(yon / max(len(x), 1), 3)}
        print(t, d, "dogru yonde degisen", yon, "/", len(x), flush=True)
    km.close()
    C.save_json(os.path.expanduser(a.out), R)


if __name__ == "__main__":
    main()
