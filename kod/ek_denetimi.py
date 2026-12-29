# -*- coding: utf-8 -*-
"""Kart motoru (llama.cpp + ek agirlik) ile PC'deki PyTorch ayni karari veriyor mu? Ayni pencerelerin ham logitleri karsilastirilir.
  python ek_denetimi.py sec --n 80 --out p.json                          (PC: iki gelistirme kumesinden esit araliklarla pencere)
  python ek_denetimi.py kart --pencere p.json --model X.gguf --ek ek.gguf --out kart.json      (kart ya da PC islemcisi: --cpu lib)
  python ek_denetimi.py pc --pencere p.json --ek ek.safetensors --out pc.json                  (PC, PyTorch)
  python ek_denetimi.py denk kart.json pc.json
"""
import argparse
import json
import os
import time

import numpy as np

import common as C
import karar as K


def sec(a):
    L = []
    for ds in ("shanghaitech", "avenue"):
        with open(os.path.join(C.SONUC, "pc", "%s_ozet2_1.5.jsonl" % ds), encoding="utf-8") as f:
            W = [w for w in map(json.loads, f) if not w["bos"]]
        n = a.n // 2
        L += [{"ds": ds, "vid": w["vid"], "f": w["f"], "ozet": w["ozet"]} for w in [W[int((i + 0.5) * len(W) / n)] for i in range(n)]]
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(L, f)
    print(len(L), "pencere")


def oku(y):
    with open(os.path.expanduser(y), encoding="utf-8") as f:
        return json.load(f)


def kart(a):
    W, t = oku(a.pencere), time.time()
    ek = {} if not a.cpu else dict(lib=os.path.expanduser(a.cpu), ngl=0, n_ctx=2048, n_seq=4, threads=8)
    km = K.KararMotoru(a.model, yari=1, ek=None if a.ek == "yok" else a.ek, **ek)
    print("yukleme %.0f s" % (time.time() - t), flush=True)
    R, on = [], None
    for w in W:
        if w["ds"] != on:
            on = w["ds"]
            s = K.sozlesme_yukle(on)
            o, soru = K.eski_duzen(K.onek_metni2(s, 1.5))
            km.onek(o)
            S = km.sorular([soru], len(s["alerts"]) + 1)
            for _ in range(2):
                km.karar("Nobody is in view.", S)
            print(on, "onek", km.onek_tok, "belirtec %.0f ms" % km.onek_ms, flush=True)
        lg, _, ms = km.karar(w["ozet"], S)
        R.append(dict(ds=w["ds"], vid=w["vid"], f=w["f"], lg=[float(v) for v in lg[0]], ms=ms["toplam_ms"], tok=ms.get("ozet_tok"), ayrinti={k: v for k, v in ms.items()}))
    km.close()
    with open(os.path.expanduser(a.out), "w") as f:
        json.dump(R, f)
    m, n = np.array([r["ms"] for r in R]), np.array([r["tok"] or 0 for r in R])
    print("karar", len(R), "sure ms: ortanca %.0f, p95 %.0f, en cok %.0f" % (np.median(m), np.percentile(m, 95), m.max()), "| ozet belirteci ortanca %.0f, en cok %d" % (np.median(n), n.max()), "| dogru: %.0f + %.2f x belirtec" % tuple(np.polyfit(n, m, 1)[::-1]))


def pc(a):
    import pc_kos as PK
    import s1_kos as S1
    W, m, R = oku(a.pencere), PK.ac(None if a.ek == "yok" else a.ek), []
    for ds in ("shanghaitech", "avenue"):
        w = [x for x in W if x["ds"] == ds]
        lg = S1.skorla(m, K.sozlesme_yukle(ds), [x["ozet"] for x in w], 1.5, "", "eski")
        R += [dict(ds=ds, vid=x["vid"], f=x["f"], lg=[float(v) for v in l]) for x, l in zip(w, lg)]
    with open(os.path.expanduser(a.out), "w") as f:
        json.dump(R, f)


def denk(a):
    A, B = oku(a.a), {(r["ds"], r["vid"], r["f"]): r for r in oku(a.b)}
    d, p, tur, uy = [], [], 0, 0
    for r in A:
        x, y = np.array(r["lg"]), np.array(B[r["ds"], r["vid"], r["f"]]["lg"])
        x, y = x - x.mean(), y - y.mean()
        px, py = np.exp(x - x.max()), np.exp(y - y.max())
        px, py = px / px.sum(), py / py.sum()
        d.append(np.abs(x - y).max()), p.append(abs(px[0] - py[0]))
        uy += (px[0] <= 0.5) != (py[0] <= 0.5)
        tur += px[1:].argmax() != py[1:].argmax()
    print("pencere %d | logit farki: ortalama %.3f, en cok %.3f | uyari olasiligi farki: ortalama %.4f, en cok %.4f | farkli uyari karari %d, farkli en olasi tur %d" % (len(A), np.mean(d), np.max(d), np.mean(p), np.max(p), uy, tur))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="k", required=True)
    q = sp.add_parser("sec"); q.add_argument("--n", type=int, default=80); q.add_argument("--out", required=True)  # noqa: E702
    for ad in ("kart", "pc"):
        q = sp.add_parser(ad)
        q.add_argument("--pencere", required=True), q.add_argument("--ek", required=True), q.add_argument("--out", required=True)
        q.add_argument("--model"), q.add_argument("--cpu")
    q = sp.add_parser("denk"); q.add_argument("a"); q.add_argument("b")  # noqa: E702
    a = ap.parse_args()
    {"sec": sec, "kart": kart, "pc": pc, "denk": denk}[a.k](a)
