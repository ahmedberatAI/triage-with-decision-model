# -*- coding: utf-8 -*-
"""S0-P'nin iz ozeti: pencerenin BUTUN karelerini kapsar (ozet.py yalnizca son karenin olcumlerini verir).

Fark: (1) pencere 1.5 s, yani iki karar arasinda ozetlenmeyen kare kalmaz; (2) her olcum, pencerede en az 0.25 s suren en
yuksek (boy/en ve kisi arasi uzaklikta en dusuk) degerdir; tek karelik kutu titremesi sayilmaz. Alan adlari ozet.py ile aynidir.
"""
from collections import deque

import numpy as np

import features as F
import ozet as O

DUSUK = {"aspect_min", "pp_dist_min", "loiter_ratio_min"}


def suren_uc(v, k, dusuk=False):
    """v dizisinde en az k ardisik karede korunan en yuksek (dusuk=True: en dusuk) deger."""
    v = np.asarray(v, float)
    k = min(max(int(k), 1), len(v))
    w = np.lib.stride_tricks.as_strided(v, (len(v) - k + 1, k), (v.strides[0], v.strides[0]))
    return float(w.max(1).min() if dusuk else w.min(1).max())


class OzetleyiciP(O.Ozetleyici):
    def __init__(self, fps, win_s=1.5, tut_s=0.25):
        super(OzetleyiciP, self).__init__(fps, win_s)
        self.tut = max(int(round(fps * tut_s)), 1)
        self.X = deque()
        self._ozette = False

    def update(self, fr):
        x = super(OzetleyiciP, self).update(fr)
        self.X.append(np.array(x, float))
        while len(self.X) > len(self.kare):
            self.X.popleft()
        return x

    def f(self, ad):
        if not self._ozette:
            return super(OzetleyiciP, self).f(ad)
        i = F.fidx(ad)
        return suren_uc(np.array([x[i] for x in self.X]), self.tut, ad in DUSUK)

    def summary(self):
        self._ozette = True
        try:
            return super(OzetleyiciP, self).summary()
        finally:
            self._ozette = False


def video_ozetleri(frames, fps, adim_s=1.5):
    oz, an, out = OzetleyiciP(fps), set(O.karar_anlari(len(frames), fps, adim_s)), []
    for i, fr in enumerate(frames):
        oz.update(fr)
        if i in an:
            out.append((i, bool(oz.bos()), oz.summary()))
    return out
