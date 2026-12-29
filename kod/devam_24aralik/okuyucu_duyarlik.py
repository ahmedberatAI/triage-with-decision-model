# -*- coding: utf-8 -*-
"""Duyarlik: temiz test, etiket okuyucusunun DONDURULMUS (duzeltilmemis) haliyle verilseydi hukum degisir miydi? Puanlar ayni; yalnizca etiketi okuyan dosya degisir.
Dondurulmus okuyucu: donmus_okuyucu/labels_yeni.py (SHA-256'si dondurma listesindekiyle ayni olmali)."""
import hashlib
import os
import runpy
import sys

B = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(B, "donmus_okuyucu")
o = hashlib.sha256(open(os.path.join(D, "labels_yeni.py"), "rb").read()).hexdigest()
L = {s.split()[1]: s.split()[0] for s in open(os.path.join(os.path.dirname(B), "kurallar", "dondurma_ozetleri.txt"), encoding="utf-8") if len(s.split()) == 2}
assert L["kod/labels_yeni.py"] == o, "dondurulmus okuyucu degil"
sys.path[:0] = [D, os.path.dirname(B)]
import labels_yeni  # noqa: E402

assert os.path.dirname(os.path.abspath(labels_yeni.__file__)) == D
sys.argv = ["temiz_test.py"] + sys.argv[1:]
runpy.run_path(os.path.join(os.path.dirname(B), "temiz_test.py"), run_name="__main__")
