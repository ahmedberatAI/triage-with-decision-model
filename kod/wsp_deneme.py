# -*- coding: utf-8 -*-
"""WSP tezgahinin denetimi (yalnizca elle yazilmis ornekler). python3 wsp_deneme.py --model X.gguf"""
import argparse
import json
import os
import time

import numpy as np

import saglamlik as SG
import wsp_tezgah as W

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--fp16", help="saglamlik.py --yari 1 --kayit dosyasi: asil motorun logitleri")
a = ap.parse_args()
t = W.Tezgah(a.model)
t.sozlesme("shanghaitech")
O = [m for _, m, _ in SG.ORNEKLER]
A = np.stack([t.sor(m)[1] for m in O])
if a.fp16:
    B = np.array(json.load(open(os.path.expanduser(a.fp16)))["secim"])[:, 0]
    print("asil motorla en buyuk logit farki %.4f" % np.abs(A - B).max())
ad = "blk.20.ffn_down.weight"
print(ad, t.tensor(ad), "| cikis", t.tensor("output.weight"))
t0 = time.time()
p0, l0, h0 = t.sor(O[0], [19, 20, 31], ["ffn_out-20"])
print("ara deger okuma %.0f ms; normlar" % ((time.time() - t0) * 1000), {k: round(float(np.linalg.norm(v)), 2) for k, v in h0.items()})
rng = np.random.RandomState(0)
u = rng.randn(4096).astype(np.float32)
u /= np.linalg.norm(u)
v = rng.randn(12288).astype(np.float32) / 100
t.ekle(ad, u, v, 5.0)
t.yenile()
p1, l1, h1 = t.sor(O[0], [19, 20, 31], ["ffn_out-20"])
d = h1["ffn_out-20"] - h0["ffn_out-20"]
print("onceki katman degismedi mi: %.5f; ffn cikisindaki degisimin u yonuyle kosinusu %.3f; logit degisimi %.3f" % (
    np.abs(h1["l_out-19"] - h0["l_out-19"]).max(), abs(float(d @ u) / max(np.linalg.norm(d), 1e-9)), np.abs(l1 - l0).max()))
t.kaydet("/tmp/wsp_deneme.npz", not_="deneme")
print("geri alinan tensor", t.geri())
t.yenile()
C = np.stack([t.sor(m)[1] for m in O])
print("geri alinca en buyuk logit farki %.5f" % np.abs(C - A).max())
print("dosyadan uygulanan", t.uygula("/tmp/wsp_deneme.npz"))
t.yenile()
print("yeniden uygulaninca ayni sonuc: %.5f" % np.abs(t.sor(O[0])[1] - l1).max())
os.remove("/tmp/wsp_deneme.npz")
t.close()
