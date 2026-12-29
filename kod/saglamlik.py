# -*- coding: utf-8 -*-
"""Gercek modelle saglamlik denetimi: elle yazilmis, yaniti belli ozetler (veri setinden hicbir sey yok).

python3 saglamlik.py --model X.gguf [--yari 0|1] [--kayit dosya.json] [--karsilastir dosya.json]
 1) her ornekte beklenen tur P >= 0.5 mi, normal orneklerde hicbiri >= 0.5 degil mi (iki duzen de)
 2) sorular birlikte ve tek tek islenince ayni logit cikiyor mu
 3) --karsilastir: onceki kosunun logitleriyle en buyuk fark (4 bit ile FP16 yolu ayni karari vermeli)
"""
import argparse
import json
import os

import numpy as np

import common as C
import karar as K


def oz(people=3, obj=(), v=1.3, onceki=(1.2, 1.4, 1.3), sure=9, yerinde=0, hw=2.5, dusus=5, durus=0.7, ziplama=0.05, boy=28, cift=None, ucan=0):
    d = {"people": people, "objects": [{"type": t, "confidence": c, "seen_pct": s} for t, c, s in obj]}
    if people:
        d.update({"fastest_person_m_s": v, "fastest_before_m_s": list(onceki), "longest_in_view_s": sure, "staying_in_place_s": yerinde,
                  "lowest_height_to_width": hw, "sudden_height_drop_pct": dusus, "posture_change_per_s": durus, "up_down_bounce_m": ziplama,
                  "tallest_person_pct_of_picture": boy})
    if cift:
        d["closest_pair"] = {"distance_m": cift[0], "relative_speed_m_s": cift[1]}
    d["small_fast_objects"] = ucan
    return json.dumps(d, separators=(", ", ": "))


ORNEKLER = [  # (ad, ozet, beklenen tur ya da None)
    ("normal: 3 kisi yuruyor", oz(), None),
    ("normal: tek kisi", oz(1, v=1.1, onceki=(1.1, 1.2, 1.1)), None),
    ("normal: kalabalik, canta", oz(9, [("backpack", 0.55, 80), ("handbag", 0.4, 45)], v=1.6, onceki=(1.5, 1.6, 1.5), cift=(0.6, 0.2)), None),
    ("normal: kisa duraklama", oz(2, v=0.2, onceki=(1.2, 0.8, 0.3), yerinde=3, cift=(0.8, 0.1)), None),
    ("bisiklet", oz(3, [("bicycle", 0.85, 100)], v=3.8, onceki=(1.3, 3.5, 3.9)), "bicycle"),
    ("bisiklet yaninda yuruyor", oz(2, [("bicycle", 0.78, 95)], v=1.2), "bicycle"),
    ("araba", oz(1, [("car", 0.9, 100)]), "car"),
    ("kamyonet", oz(2, [("truck", 0.83, 100)]), "car"),
    ("motosiklet", oz(2, [("motorcycle", 0.86, 100)], v=4.5, onceki=(1.2, 4.1, 4.4)), "motorcycle"),
    ("kaykay", oz(3, [("skateboard", 0.72, 90)], v=2.9, onceki=(1.4, 2.8, 3.0)), "skateboarding"),
    ("kosu", oz(2, v=4.6, onceki=(4.1, 4.5, 4.7), durus=2.4, ziplama=0.12), "running"),
    ("bekleme (90 s)", oz(1, v=0.4, onceki=(0.3, 0.5, 0.4), sure=95, yerinde=90), "loitering"),
    ("yerde yatan", oz(2, v=0.3, onceki=(1.3, 1.1, 0.4), hw=0.4, dusus=68, durus=3.0, cift=(1.9, 0.4)), "falling"),
    ("ziplama", oz(1, v=0.8, onceki=(1.2, 1.1, 0.9), ziplama=0.55, durus=1.5), "jumping"),
    ("firlatma", oz(2, [("sports_ball", 0.7, 60)], v=1.0, ucan=2, durus=2.0), "throwing"),
    ("kavga", oz(2, v=1.4, onceki=(1.2, 1.5, 1.6), durus=5.5, dusus=22, cift=(0.3, 3.8)), "fighting"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--yari", type=int)
    ap.add_argument("--sozlesme", default="shanghaitech")
    ap.add_argument("--yalniz-secim", action="store_true", help="11 soruluk duzeni atla (hizli denetim)")
    ap.add_argument("--kayit")
    ap.add_argument("--karsilastir")
    a = ap.parse_args()
    km = K.KararMotoru(a.model, yari=a.yari)
    s = K.sozlesme_yukle(a.sozlesme)
    T = list(s["alerts"])
    km.onek(K.onek_metni(s))
    print("yari", km.yari, "onek", km.onek_tok, "belirtec, %.0f ms" % km.onek_ms, flush=True)
    S11 = km.sorular([K.soru_metni(t) for t in T])
    SEC = km.sorular([K.secim_metni(T)], len(T) + 1)
    L11, LS, d11, ds, fark, ms = [], [], 0, 0, 0.0, [[], []]
    for i, (ad, m, bek) in enumerate(ORNEKLER):
        ls, _, t2 = km.karar(m, SEC)
        lg, lz, t = (np.zeros((len(T), 2)), None, {"toplam_ms": 0.0}) if a.yalniz_secim else km.karar(m, S11)
        ms[0].append(t["toplam_ms"])
        ms[1].append(t2["toplam_ms"])
        L11.append(lg.tolist())
        LS.append(ls.tolist())
        if i < 3 and not a.yalniz_secim:  # tek tek sorulunca ayni mi
            for j in range(len(T)):
                tek = km.karar(m, km.sorular([K.soru_metni(T[j])]))[0]
                fark = max(fark, float(np.abs(tek[0] - lg[j]).max()))
        p, q = K.p_evet(lg), K.p_secim(ls)[0]
        ev = [T[j] for j in np.argsort(-p) if p[j] >= 0.5]
        o1 = (not ev) if bek is None else bek in ev
        o2 = (q[1:].max() < 0.5) if bek is None else q[1 + T.index(bek)] >= 0.5
        d11 += o1
        ds += o2
        j = int(np.argmax(q))
        print("%-26s beklenen %-13s | 11 soru: %s %-44s | secim: %s %s %.2f" % (
            ad, bek or "-", "OK " if o1 else "XX ", ", ".join("%s %.2f" % (t, p[T.index(t)]) for t in ev[:3]) or "(yok, en cok %s %.2f)" % (T[int(p.argmax())], p.max()),
            "OK " if o2 else "XX ", (["yok"] + T)[j], q[j]), flush=True)
    n = len(ORNEKLER)
    if a.yalniz_secim:
        d11 = -1
    print("11 soru %d/%d, secim %d/%d; birlikte/tek tek en buyuk logit farki %.4f; ortanca sure %.0f / %.0f ms" % (d11, n, ds, n, fark, np.median(ms[0]), np.median(ms[1])))
    if a.kayit:
        C.save_json(os.path.expanduser(a.kayit), {"soru11": L11, "secim": LS})
    if a.karsilastir:
        e = C.load_json(os.path.expanduser(a.karsilastir))
        for k, y in (("soru11", L11), ("secim", LS)):
            x, y = np.array(e[k]), np.array(y)
            dx, dy = x - x.mean(-1, keepdims=True), y - y.mean(-1, keepdims=True)
            print(k, "onceki kosuya gore en buyuk (ortalamasi alinmis) logit farki %.3f, ortalama %.3f" % (np.abs(dx - dy).max(), np.abs(dx - dy).mean()))
    km.close()


if __name__ == "__main__":
    main()
