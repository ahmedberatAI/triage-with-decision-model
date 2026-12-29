# -*- coding: utf-8 -*-
"""Kucuk rakipler, kavram_metin.py'nin ayni (kavram, nesne) ciftlerinde: ad eslestirme ve cumle gomme modeli (sozlesme maddesi ile sinif adinin kosinusu).
Gomme modelinin esigi AYNI veride dengeli dogrulugu en yuksek yapan degerdir (rakibin lehine; sahada bu bilgi yoktur).
  python devam_29aralik/gomme_rakibi.py -> sonuclar/pc/gomme_rakibi.json"""
import os
import sys

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import common as C  # noqa: E402
from devam_29aralik import kavram as KV  # noqa: E402

N = 40
MODEL = {"MiniLM-L6 (22 milyon parametre)": ("all-MiniLM-L6-v2", "", ""), "E5-small, cok dilli (118 milyon parametre)": ("multilingual-e5-small", "query: ", "query: ")}


def main():
    R = {}
    for ad, (d, on1, on2) in MODEL.items():
        y = os.path.expanduser("~/proje/model/gomme/" + d)
        t, m = AutoTokenizer.from_pretrained(y), AutoModel.from_pretrained(y).eval()

        def gom(L):
            x = t(L, padding=True, return_tensors="pt")
            with torch.inference_mode():
                h, k = m(**x).last_hidden_state, x["attention_mask"][..., None].float()
            v = (h * k).sum(1) / k.sum(1)
            return torch.nn.functional.normalize(v, dim=1).numpy()
        for dil, i in (("en", 1), ("tr", 2)):
            pz, nz, ayr = [], [], {}
            for q in KV.KAVRAM:
                u, g = list(q[3]), list(KV.UYE[q[4]])
                v = gom([on1 + "%s: %s" % q[i]] + [on2 + x.replace("_", " ") for x in u + g])
                k = v[1:] @ v[0]
                pz += [k[j % len(u)] for j in range(N)]
                nz += [k[len(u) + j % len(g)] for j in range(N)]
                ayr[q[0]] = {x: round(float(c), 3) for x, c in zip(u + g, k)}
            pz, nz = np.array(pz), np.array(nz)
            es = np.unique(np.r_[pz, nz])
            bd = [((pz >= e).mean() + (nz < e).mean()) / 2 for e in es]
            e = es[int(np.argmax(bd))]
            R["%s/%s" % (ad, dil)] = {"esik": float(e), "uye": int((pz >= e).sum()), "ilgisiz": int((nz < e).sum()), "n": len(pz), "kosinus": ayr}
            print("%-45s %s  uye %d/%d  ilgisiz %d/%d  (en iyi esik %.3f)" % (ad, dil, (pz >= e).sum(), len(pz), (nz < e).sum(), len(nz), e), flush=True)
    for dil, i in (("en", 1), ("tr", 2)):
        u = sum(KV.ad_eslestir([q[3][j % len(q[3])]], {q[i][0]: q[i][1]}) is not None for q in KV.KAVRAM for j in range(N))
        g = sum(KV.ad_eslestir([KV.UYE[q[4]][j % len(KV.UYE[q[4]])]], {q[i][0]: q[i][1]}) is None for q in KV.KAVRAM for j in range(N))
        R["ad eslestirme/" + dil] = {"uye": u, "ilgisiz": g, "n": N * len(KV.KAVRAM)}
        print("ad eslestirme", dil, "uye", u, "ilgisiz", g, flush=True)
    C.save_json(os.path.join(C.SONUC, "pc", "gomme_rakibi.json"), R)


if __name__ == "__main__":
    main()
