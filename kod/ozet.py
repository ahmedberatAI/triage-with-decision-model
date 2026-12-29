# -*- coding: utf-8 -*-
"""Iz ozeti: DeepStream izlerinden karar modeline verilen kisa JSON (S0 / KD kollari).

* Girdi: ds_dump JSONL kareleri. Butun kollarla ayni 33 nedensel ozellik (features.py) + COCO sinif guvenleri.
* Nedensel: t anindaki ozet yalnizca <= t karelerini kullanir.
* Etiket kullanilmaz. Birimler gunluk birimlere cevrilir: kisi kutusunun yuksekligi 1.7 m sayilir.
* Bos/olculmemis alanlar yazilmaz (belirtec tasarrufu); okuma kilavuzu bunu modele soyler.
"""
import json
from collections import deque

import numpy as np

try:
    from . import common as C
    from . import features as F
except ImportError:
    import common as C
    import features as F

BOY_M = 1.7  # varsayilan insan boyu
COCO80 = ("person bicycle car motorcycle airplane bus train truck boat traffic_light fire_hydrant stop_sign "
          "parking_meter bench bird cat dog horse sheep cow elephant bear zebra giraffe backpack umbrella handbag tie "
          "suitcase frisbee skis snowboard sports_ball kite baseball_bat baseball_glove skateboard surfboard "
          "tennis_racket bottle wine_glass cup fork knife spoon bowl banana apple sandwich orange broccoli carrot "
          "hot_dog pizza donut cake chair couch potted_plant bed dining_table toilet tv laptop mouse remote keyboard "
          "cell_phone microwave oven toaster sink refrigerator book clock vase scissors teddy_bear hair_drier "
          "toothbrush").split()
assert len(COCO80) == 80


def _r(v, nd=1):
    v = round(float(v), nd)
    return int(v) if nd == 0 or v == int(v) else v


class Ozetleyici(object):
    """Kare kare beslenir (update); istenen anda summary() JSON metni dondurur."""

    def __init__(self, fps, win_s=1.0):
        self.fx = F.FeatureExtractor(fps=fps)
        self.win_s = win_s
        self.kare = deque()      # (t, {sinif: guven}, n_small_fast, n_throwable)
        self.gecmis = deque(maxlen=3)  # onceki pencerelerin en yuksek kisi hizi (m/s)
        self.x = None
        self.t = None

    def update(self, fr):
        self.x = self.fx.update(fr)
        self.t = self.fx.last_t
        g = {}
        for o in fr.get("objs") or []:
            c = int(o.get("c", -1))
            if 0 <= c < 80:
                g[c] = max(g.get(c, 0.0), float(o.get("p", 0.0)))
        self.kare.append((self.t, g, self.f("n_small_fast"), self.f("n_throwable")))
        while self.kare and self.kare[0][0] < self.t - self.win_s + 1e-9:
            self.kare.popleft()
        return self.x

    def f(self, ad):
        return float(self.x[F.fidx(ad)])

    def bos(self):
        """Son pencerede hic nesne yoksa model cagrilmaz."""
        return not any(g for _, g, _, _ in self.kare)

    def summary_dict(self):
        n = max(len(self.kare), 1)
        d = {"people": int(self.f("n_person"))}
        nes = {}
        for _, g, _, _ in self.kare:
            for c, p in g.items():
                if c != C.COCO_PERSON:
                    k = nes.setdefault(c, [0, 0.0])
                    k[0] += 1
                    k[1] = max(k[1], p)
        sirali = sorted(nes.items(), key=lambda kv: -kv[1][1] * kv[1][0])[:5]
        d["objects"] = [{"type": COCO80[c], "confidence": _r(v[1], 2), "seen_pct": int(round(100.0 * v[0] / n))}
                        for c, v in sirali]
        hiz = self.f("spd_person_max") * BOY_M
        if d["people"]:
            d["fastest_person_m_s"] = _r(hiz)
            if self.gecmis:
                d["fastest_before_m_s"] = [_r(v) for v in self.gecmis]
            d["longest_in_view_s"] = _r(self.f("age_person_max"), 0)
            d["staying_in_place_s"] = _r(self.f("loiter_dwell_s"), 0)
            d["lowest_height_to_width"] = _r(self.f("aspect_min"))
            d["sudden_height_drop_pct"] = int(round(100 * self.f("aspect_drop_max")))
            d["posture_change_per_s"] = _r(self.f("aspect_rate_max"))
            d["up_down_bounce_m"] = _r(self.f("vosc_max") * BOY_M, 2)
            d["tallest_person_pct_of_picture"] = int(round(100 * self.f("h_person_max")))
        if d["people"] >= 2 and self.f("pp_dist_min") < 10:
            d["closest_pair"] = {"distance_m": _r(self.f("pp_dist_min") * BOY_M),
                                 "relative_speed_m_s": _r(self.f("close_pair_relspd") * BOY_M)}
        d["small_fast_objects"] = int(max(k[2] for k in self.kare)) if self.kare else 0
        return d

    def summary(self):
        s = json.dumps(self.summary_dict(), separators=(", ", ": "))
        self.gecmis.append(self.f("spd_person_max") * BOY_M)
        return s


def karar_anlari(T, fps, adim_s=1.0):
    """Karar verilen kare numaralari: her adim_s saniyenin sonunda bir karar."""
    k = max(int(round(fps * adim_s)), 1)
    return list(range(k - 1, T, k)) or [T - 1]


def video_ozetleri(frames, fps, adim_s=1.0):
    """frames_dense ciktisi -> [(kare, bos_mu, ozet_json)]"""
    oz = Ozetleyici(fps)
    an = set(karar_anlari(len(frames), fps, adim_s))
    out = []
    for i, fr in enumerate(frames):
        oz.update(fr)
        if i in an:
            out.append((i, bool(oz.bos()), oz.summary()))
    return out
