# -*- coding: utf-8 -*-
"""Puanlama: etiketler YALNIZ burada okunur.  python puanla.py CIKTI KUME..."""
import os, sys
import kural_bilen_pc_kos as KB
import temiz_test as TT
YENI = ["U0", "U1", "U2", "U3", "T1", "T2"]; ESKI = ["R0A", "Ce", "S30e", "SC30e", "Msde"]
C_ = [(x, y) for x in YENI for y in ("Ce", "R0A", "S30e")] + [("U1", "U0"), ("U1", "U2"), ("U1", "U3"), ("T2", "T1"), ("U1", "T1"), ("T2", "U0"), ("U1", "Msde"), ("T1", "Msde"), ("T2", "Msde")]
sys.argv = ["temiz_test.py", "--kume"] + sys.argv[2:] + ["--boot", "2000", "--cikti", "../../deney_kural_bilen/" + sys.argv[1], "--kol"] + ["%s=%s" % (k, k) for k in YENI + ESKI] + ["--cift"] + ["%s:%s" % c for c in C_]
TT.main()
