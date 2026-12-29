# -*- coding: utf-8 -*-
"""Sayisal sinir denemesi: sozlesme_degisimi.py'nin devami, sonradan eklendi. Etiket okunmaz.

Kayitli testte 1.2 m/s siniri asildigi halde uyari cikmadi. Iki sinir (hiz 1.2 m/s, bekleme 10 s) uc yazimla sorulur:
  eski : uyarinin eski adi kalir, yalnizca tanimi sinir icerir (kayitli testteki yazim)
  ad   : uyarinin adi da sinira gore degisir ("speeding", "overstaying")
  olgu : ayrica ozet, siniri kodla karsilastirip sonucu yazar ("limits_passed")
Siniri asan pencerede Evet, asmayan pencerede Hayir beklenir; karar P >= 0.5. Pencereler sabit tohumla secilir.
python3 sozlesme_ek.py --model X.gguf --ozetler ozetler.jsonl --out sonuc.json
"""
import argparse
import copy
import json
import os
import random

import common as C
import karar as K

OLGU = "\n- limits_passed: numeric limits of the site contract that a measurement has passed. The comparison is made by the program and is exact."
#        alan, sinir, eski ad, yeni ad, tanim, asan aralik, asmayan aralik
SINIR = [("fastest_person_m_s", 1.2, "running", "speeding", "a person moves faster than 1.2 m/s; this is a quiet zone where everyone must walk slowly", (1.4, 2.0), (0.3, 1.0)),
         ("staying_in_place_s", 10, "loitering", "overstaying", "a person stays around the same spot for more than 10 seconds; nobody may wait here", (13, 60), (1, 7))]


def olgulu(ozet, alan, sinir):
    d = json.loads(ozet)
    v = d.get(alan, 0)
    d["limits_passed"] = ["%s %s > %s" % (alan, v, sinir)] if v > sinir else []
    return json.dumps(d, separators=(", ", ": "))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--ozetler", required=True)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(os.path.expanduser(a.ozetler), encoding="utf-8") as f:
        W = [json.loads(l) for l in f]
    W = [(w["vid"], w["f"], w["ozet"], json.loads(w["ozet"])) for w in W if not w["bos"]]
    s = K.sozlesme_yukle("shanghaitech")
    km, R = K.KararMotoru(os.path.expanduser(a.model)), {}
    for alan, sinir, eski, yeni, tanim, ust, alt in SINIR:
        P = {}
        for ad, (lo, hi) in (("asan", ust), ("asmayan", alt)):
            sec = [w for w in W if lo <= w[3].get(alan, -1) <= hi and not w[3]["objects"]]
            random.Random(0).shuffle(sec)
            P[ad] = sec[:a.n]
        for yaz in ("eski", "ad", "olgu"):
            z, tur = copy.deepcopy(s), eski if yaz == "eski" else yeni
            z["alerts"] = {(tur if k == eski else k): (tanim if k == eski else v) for k, v in z["alerts"].items()}
            if yaz == "olgu":
                z["guide"] += OLGU
            km.onek(K.onek_metni(z))
            turler = list(z["alerts"])
            for duzen, Q in (("secim", km.sorular([K.secim_metni(turler)], len(turler) + 1)), ("soru", km.sorular([K.soru_metni(tur)]))):
                for ad, sec in P.items():
                    p = []
                    for w in sec:
                        lg = km.karar(olgulu(w[2], alan, sinir) if yaz == "olgu" else w[2], Q)[0]
                        p.append(float(K.p_secim(lg, km.sicaklik)[0][1 + turler.index(tur)] if duzen == "secim" else K.p_evet(lg, km.sicaklik)[0]))
                    uyan = sum((x >= 0.5) == (ad == "asan") for x in p)
                    R["%s/%s/%s/%s" % (alan, yaz, duzen, ad)] = {"n": len(p), "uyan": uyan, "p": [round(x, 4) for x in p], "pencere": [[w[0], w[1]] for w in sec]}
                    print(alan, sinir, yaz, duzen, ad, "n", len(p), "beklenen", "Evet" if ad == "asan" else "Hayir", "uyan %d (%.0f%%)" % (uyan, 100.0 * uyan / max(len(p), 1)), "ortanca P %.3f" % (sorted(p)[len(p) // 2] if p else -1), flush=True)
    km.close()
    C.save_json(os.path.expanduser(a.out), R)


if __name__ == "__main__":
    main()
