# -*- coding: utf-8 -*-
"""Etiketsiz saha istatistigi: sahadaki tipik degerler. S0-T'nin okuma kilavuzuna ve C-T'nin kural istemine eklenir.

python3 saha_istatistigi.py --dataset shanghaitech   -> sozlesme/<veri>_t.json (S0-T) ve sonuclar/etiketsiz/<veri>_tipik.txt (C-T istemi icin)
Etiket okunmaz. Kaynak: izlerin kendisi (1 s araliklarla; en az bir kisi gorulen pencereler / kareler).
"""
import argparse
import glob
import json
import multiprocessing as mp
import os

import numpy as np

import common as C
import etiketli_kos as EL
import features as F
import karar as K

YUKSEK = ["fastest_person_m_s", "staying_in_place_s", "sudden_height_drop_pct", "posture_change_per_s", "up_down_bounce_m",
          "tallest_person_pct_of_picture"]
KURAL_YUKSEK = ["spd_person_max", "loiter_dwell_s", "aspect_drop_max", "aspect_rate_max", "vosc_max", "h_person_max", "close_pair_relspd"]
KURAL_DUSUK = ["aspect_min", "loiter_ratio_min", "pp_dist_min"]
SON = "Values near the middle are normal movement and measurement noise, not evidence of an alert."


def s(x):
    return "%g" % float("%.2g" % x) if abs(x) < 10 else "%.0f" % x


def q(v, y):
    return s(np.percentile(np.asarray(v, float), y))


def ozet_paragrafi(O):
    O = [o for o in O if o["people"] > 0]
    c = [o["closest_pair"] for o in O if o.get("closest_pair")]
    L = ["Typical values at this site, from unlabeled recordings (middle value; exceeded in 1 of 20 observations):"]
    L += ["- %s: %s; %s" % (k, q([o[k] for o in O if k in o], 50), q([o[k] for o in O if k in o], 95)) for k in YUKSEK]
    L += ["- closest_pair relative_speed_m_s: %s; %s" % (q([x["relative_speed_m_s"] for x in c], 50), q([x["relative_speed_m_s"] for x in c], 95))]
    h, d = [o["lowest_height_to_width"] for o in O if "lowest_height_to_width" in o], [x["distance_m"] for x in c]
    L += ["- lowest_height_to_width: middle value %s; below %s in 1 of 20 observations" % (q(h, 50), q(h, 5)),
          "- closest_pair distance_m: middle value %s; below %s in 1 of 20 observations" % (q(d, 50), q(d, 5)), SON]
    return "\n".join(L)


def kural_paragrafi(X):
    X = X[X[:, F.fidx("n_person")] >= 1]
    L = ["The same site in rule variables, per frame with at least one person (middle value; exceeded in 1 of 20 frames; exceeded in 1 of 100 frames):"]
    L += ["- %s: %s; %s; %s" % ((k,) + tuple(q(X[:, F.fidx(k)], y) for y in (50, 95, 99))) for k in KURAL_YUKSEK]
    L += ["For these the low side matters (middle value; below in 1 of 20 frames; below in 1 of 100 frames):"]
    L += ["- %s: %s; %s; %s" % ((k,) + tuple(q(X[:, F.fidx(k)], y) for y in (50, 5, 1))) for k in KURAL_DUSUK]
    return "\n".join(L)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    a = ap.parse_args()
    fps = C.get_dataset_cfg(a.dataset)["fps"]
    n = int(round(fps))
    with open(os.path.join(C.SONUC, "etiketsiz", a.dataset + "_ozet.jsonl"), encoding="utf-8") as f:
        W = [json.loads(l) for l in f]
    p1 = ozet_paragrafi([json.loads(w["ozet"]) for w in W if not w["bos"] and w["f"] % n == n - 1])
    with mp.Pool(6) as pool:
        X = np.concatenate([x for _, x in pool.map(EL._ozellik, [(p, fps) for p in sorted(glob.glob(os.path.join(C.SONUC, "dumps", a.dataset, "*.jsonl")))])])
    p2 = kural_paragrafi(X)
    d = K.sozlesme_yukle(a.dataset)
    d.update(ad=a.dataset + "_t", guide=d["guide"] + "\n" + p1, kaynak=d.get("kaynak", "") + " Tipik degerler etiketsiz izlerden (saha_istatistigi.py).")
    C.save_json(os.path.join(C.KOD, "sozlesme", a.dataset + "_t.json"), d)
    with open(os.path.join(C.SONUC, "etiketsiz", a.dataset + "_tipik.txt"), "w", encoding="utf-8") as f:
        f.write(p1 + "\n\n" + p2 + "\n")
    print(p1 + "\n\n" + p2)
