# -*- coding: utf-8 -*-
"""ds_dump.py'yi degistirmeden T1 ile calistirir; iitb kumesini tanitir."""
import json, os, sys
import common as C
C.DATASETS.setdefault("iitb", {"cats": ["bicycle", "running", "loitering", "fighting", "throwing", "left_bag"], "fps": 25.0, "cat_prefix": None, "cat_dir": None})
import canli2, canli_t1, ds_dump
canli2.Motor2, canli2.Karar2 = canli_t1.MotorT1, canli_t1.KararT1
import gi
gi.require_version("Gst", "1.0")
from gi.repository import GLib
_Dongu = GLib.MainLoop
class Dongu(_Dongu):
    def run(self):
        try:
            return super(Dongu, self).run()
        finally:  # hat (TensorRT) kapatilmadan once suren model karari biter
            if canli_t1.SON[0] is not None:
                canli_t1.SON[0].sustur()
GLib.MainLoop = Dongu
if __name__ == "__main__": sys.exit(ds_dump.main())
