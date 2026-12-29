# -*- coding: utf-8 -*-
"""Ek agirligin gucunu kisma denemesi (gelistirme kumeleri): W = W0 + alfa * dW. alfa 0: egitilmemis model, 1: S1.
  python alfa_tara.py --ek ek.safetensors --alfa 0 0.25 0.5 0.75 --duzen eski [--kume ...]  -> sonuclar/pc/<kume>_S1a<alfa>.jsonl"""
import argparse
import types

import pc_kos as PK
import s1_kos as S1

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ek", required=True)
    ap.add_argument("--alfa", type=float, nargs="+", default=[0, 0.25, 0.5, 0.75])
    ap.add_argument("--duzen", default="eski")
    ap.add_argument("--ad", default="S1a")
    ap.add_argument("--kume", nargs="+", default=S1.KUMELER)
    a = ap.parse_args()
    m = PK.ac(a.ek)
    L = [x for x in m.ek_adlari().values() if getattr(x, "A", None) is not None]
    tam = [x.olcek for x in L]
    print("ekli matris", len(L), "olcek", set(tam), flush=True)
    for al in a.alfa:
        for x, t in zip(L, tam):
            x.olcek = t * al
        S1.kos(types.SimpleNamespace(kume=a.kume, sozlesme=None, tipik=False, adim_s=1.5, duzen=a.duzen, kol="%s%g" % (a.ad, al), ek=a.ek), m)
