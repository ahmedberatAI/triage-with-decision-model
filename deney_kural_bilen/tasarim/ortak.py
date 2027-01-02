# -*- coding: utf-8 -*-
"""Ortak yollar. Etiket dosyasi okunmaz; kod/ ve sonuclar/ altina yazilmaz (bayt kodu da yazilmaz)."""
import json
import os
import sys

sys.dont_write_bytecode = True
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
BU = os.path.dirname(os.path.abspath(__file__))
DENEY = os.path.dirname(BU)
KOK = os.path.dirname(DENEY)
sys.path.insert(0, os.path.join(KOK, "kod"))
import common as C  # noqa: E402
import karar as K  # noqa: E402

SON = os.path.join(KOK, "sonuclar")
PC = os.path.join(SON, "pc")
GIRDI, ARA, LOJIT, KARAR = (os.path.join(BU, "girdi"), os.path.join(BU, "ara"), os.path.join(BU, "lojit"), os.path.join(DENEY, "karar"))
KUMELER = ["shanghaitech", "avenue", "ucsd", "behave", "caviar", "shanghaitech_normal", "avenue_normal", "ucsd_normal", "caviar_normal"]
OLAYSIZ = ["shanghaitech_normal", "avenue_normal"]  # butun sinir ve esiklerin tek kaynagi
PENCERE_S, GECIKME_S = 1.5, 1.098


def ds(k):
    return k.replace("_normal", "")


def fps(k):
    return float(C.get_dataset_cfg(ds(k))["fps"])


def turler(k):
    return list(K.sozlesme_yukle(ds(k))["alerts"])


def satirlar(y):
    with open(y, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]
