# -*- coding: utf-8 -*-
"""S0-2G: ayni pencerenin duz ve ters secenek sirali yanitlarini yayincinin 'fast2' okumasiyla birlestirir
(openchoice/readout.py: her gorunumun log-olasiliklari ozgun siraya cevrilir, ortalamasi alinir, yeniden normalize edilir).
python3 iki_gorunum.py duz.jsonl ters.jsonl cikti.jsonl"""
import json
import sys

import numpy as np


def oku(y):
    with open(y, encoding="utf-8") as f:
        return json.loads(f.readline()), {(d["vid"], d["f"]): d for d in map(json.loads, f)}


def lsm(z):
    z = np.asarray(z, float)
    z = z - z.max()
    return z - np.log(np.exp(z).sum())


def birlestir(duz, ters):
    """duz: [yok, tur1..turK] logitleri; ters: ayni soru, secenekler ters sirada -> P(tur1..turK)"""
    m = (lsm(duz) + lsm(ters)[::-1]) / 2
    p = np.exp(lsm(m))
    return p[1:]


if __name__ == "__main__":
    (ba, A), (bt, B) = oku(sys.argv[1]), oku(sys.argv[2])
    assert ba["duzen"] == bt["duzen"] == "secim" and not ba["ters"] and bt["ters"]
    assert ba["turler"] == bt["turler"] and ba["sozlesme"] == bt["sozlesme"] and ba["model"] == bt["model"]
    n = 0
    with open(sys.argv[3], "w", encoding="utf-8") as f:
        f.write(json.dumps(dict(ba, gorunum=2)) + "\n")
        for k in A:
            if k not in B:
                continue
            a, b = A[k], B[k]
            if a["lg"] is not None:  # bos pencerede model cagrilmaz
                a = dict(a, p=[round(float(x), 5) for x in birlestir(a["lg"], b["lg"])], lg=None)
            f.write(json.dumps(a) + "\n")
            n += 1
    print("birlesen pencere", n, "->", sys.argv[3])
