# -*- coding: utf-8 -*-
"""Ek denetim (sonuclar goruldukten sonra eklendi): kucuk gomme modelleri D1'in gercek videolarinda.
Kavram cumlesine kosinusu, D2'de en iyi bulunan esigi asan COCO siniflari secilir; o siniflardan biri guven >= 0,40 ile 0,25 s gorulurse uyari (bulut modelinin CK
kuralindaki ilk maddenin olcutu). Ayrica D2'de kavram disarida birakilarak (biri haric) esik secimi.   -> sonuclar/pc/gomme_video.json"""
import glob
import json
import os
import sys

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import common as C  # noqa: E402
import features as F  # noqa: E402
import karar as K  # noqa: E402
import kurallar_c as KC  # noqa: E402
import ozet as O  # noqa: E402
import temiz_test as TT  # noqa: E402
from devam_29aralik import kavram as KV  # noqa: E402
from devam_29aralik import kavram_deger as KD  # noqa: E402

M = {"MiniLM-L6": ("all-MiniLM-L6-v2", ""), "E5-small": ("multilingual-e5-small", "query: ")}
N = 40


def main():
    D2 = C.load_json(os.path.join(KD.PC, "gomme_rakibi.json"))
    R, Gv = {}, {}
    for ds in ("shanghaitech", "ucsd"):
        for kume in (ds, ds + "_normal"):
            for p in sorted(glob.glob(os.path.join(C.SONUC, "dumps", kume, "*.jsonl"))):
                fr = F.load_jsonl(p)
                Gv[kume, os.path.splitext(os.path.basename(p))[0]] = KC.sinif_guvenleri(F.frames_dense(fr, max(int(d["f"]) for d in fr) + 1, C.get_dataset_cfg(ds)["fps"]))
    for ad, (d, on) in M.items():
        y = os.path.expanduser("~/proje/model/gomme/" + d)
        t, m = AutoTokenizer.from_pretrained(y), AutoModel.from_pretrained(y).eval()

        def gom(L):
            x = t(L, padding=True, return_tensors="pt")
            with torch.inference_mode():
                h, k = m(**x).last_hidden_state, x["attention_mask"][..., None].float()
            return torch.nn.functional.normalize((h * k).sum(1) / k.sum(1), dim=1).numpy()
        for dil, i, soz in (("en", 1, "tekerlek"), ("tr", 2, "tekerlek_tr")):
            q = next(v for k, v in D2.items() if k.startswith(ad) and k.endswith("/" + dil))
            # biri haric esik: her kavram, oteki yedi kavramda bulunan en iyi esikle
            u = g = 0
            for a in KV.KAVRAM:
                pz, nz = [], []
                for b in KV.KAVRAM:
                    if b[0] != a[0]:
                        c = q["kosinus"][b[0]]
                        pz += [c[b[3][j % len(b[3])]] for j in range(N)]
                        nz += [c[KV.UYE[b[4]][j % len(KV.UYE[b[4]])]] for j in range(N)]
                pz, nz = np.array(pz), np.array(nz)
                es = np.unique(np.r_[pz, nz])
                e = es[int(np.argmax([((pz >= x).mean() + (nz < x).mean()) / 2 for x in es]))]
                c = q["kosinus"][a[0]]
                u += sum(c[a[3][j % len(a[3])]] >= e for j in range(N))
                g += sum(c[KV.UYE[a[4]][j % len(KV.UYE[a[4]])]] < e for j in range(N))
            tur, cumle = list(K.sozlesme_yukle("shanghaitech_" + soz)["alerts"].items())[-1]
            v = gom([on + "%s: %s" % (tur, cumle)] + [on + s.replace("_", " ") for s in O.COCO80])
            cs = v[1:] @ v[0]
            sec = [s for s, x in zip(O.COCO80, cs) if x >= q["esik"] and s != "person"]
            r = {"biri_haric": [int(u), int(g)], "secilen": sec, "kosinus": {s: round(float(x), 3) for s, x in sorted(zip(O.COCO80, cs), key=lambda z: -z[1])[:14]}}
            ix = [O.COCO80.index(s) for s in sec]
            for ds, sut in (("shanghaitech", KD.TEK), ("ucsd", None)):
                fps, ct = C.get_dataset_cfg(ds)["fps"], list(C.get_dataset_cfg(ds)["cats"])
                h = max(int(round(0.25 * fps)), 1)

                def uyari(P):
                    o = (P[:, ix].max(1) >= 0.40) if ix else np.zeros(len(P), bool)
                    return KC.R.run_length(o, C.segment_starts(np.array(["v"] * len(o)))) >= h
                T = KD.boy(ds)
                E = TT.etiket(ds, T)
                B = np.concatenate([TT.bolum_sayim(E[x]["anom"] if sut is None else E[x]["cats"][:, [ct.index(z) for z in sut]].max(1), E[x]["anom"], uyari(Gv[ds, x])[:T[x]], fps) for x in sorted(T)])
                o = TT.olc(B.sum(0))
                nn = np.concatenate([uyari(P) for (k, _), P in Gv.items() if k == ds + "_normal"])
                r[ds] = {"yakalanan": int(B[:, 1].sum()), "olay": int(B[:, 0].sum()), "f1": float(o[0]), "olaysiz_dk_saat": 60 * float(nn.mean())}
            R["%s/%s" % (ad, dil)] = r
            print(ad, dil, "biri haric esikle uye %d ilgisiz %d /320 |" % (u, g), "secilen", sec, "|", {k: r[k] for k in ("shanghaitech", "ucsd")}, flush=True)
    C.save_json(os.path.join(KD.PC, "gomme_video.json"), R)


if __name__ == "__main__":
    main()
