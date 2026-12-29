# -*- coding: utf-8 -*-
"""Kamera basina izinli turler. Bir kameranin olaysiz kayitlarinda zaten gorulen turler (bisiklet, arac, kopek) o kameranin sozlesmesinden cikar:
sozlesme/<kume>_izin.json = {"kamera": {"D001": ["car", ...], ...}}. Dosyasi olmayan kumelerde hicbir sey degismez. Etiket kullanilmaz.

Butun kollara ayni izin uygulanir: kurallar ve kucuk aglar icin izinli turun skoru sifirlanir; karar modeline izinli turu icermeyen, o turun
burada olagan oldugunu soyleyen sozlesme okutulur.
"""
import os

import numpy as np

import common as C

COGUL = {"bicycle": "bicycles", "car": "motor vehicles", "dog": "dogs"}
_ON = {}


def tablo(ds):
    if ds not in _ON:
        y = os.path.join(C.KOD, "sozlesme", ds + "_izin.json")
        _ON[ds] = {k: tuple(sorted(v)) for k, v in C.load_json(y)["kamera"].items()} if os.path.exists(y) else {}
    return _ON[ds]


def turler(ds, vid):
    """-> videonun kamerasinda izinli turler"""
    return tablo(ds).get(vid.split("_")[0], ())


def _sutun(ds, vid):
    c = list(C.get_dataset_cfg(ds)["cats"])
    return [c.index(t) for t in turler(ds, vid)]


def skor(ds, vid, S):
    """[T, K] uyari skoru: izinli turler susar"""
    k = _sutun(ds, vid)
    if k:
        S = np.array(S)
        S[:, k] = 0
    return S


def olasilik(ds, vid, P):
    """[T, 1 + K] olasilik: izinli turlerin olasiligi 'uyari yok'a gecer"""
    k = _sutun(ds, vid)
    if k:
        P = np.array(P)
        k = np.array(k) + 1
        P[:, 0] += P[:, k].sum(1)
        P[:, k] = 0
    return P


def gruplar(ds, vidler):
    """-> {izinli turler: [sira numaralari]}; tek sozlesmeli kumede tek grup"""
    g = {}
    for i, v in enumerate(vidler):
        g.setdefault(turler(ds, v), []).append(i)
    return g


def sozlesme(s, izinli):
    """-> izinli turleri cikarilmis sozlesme ve kalan turlerin tam listedeki sirasi"""
    if not izinli:
        return s, list(range(len(s["alerts"])))
    ad = [COGUL[t] for t in izinli]
    y = dict(s, alerts={k: v for k, v in s["alerts"].items() if k not in izinli})
    c = " and ".join([", ".join(ad[:-1]), ad[-1]] if len(ad) > 1 else ad)
    y["scene"] = s["scene"] + " " + c[0].upper() + c[1:] + " regularly pass here and are normal as well."
    return y, [i for i, k in enumerate(s["alerts"]) if k not in izinli]
