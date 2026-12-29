# -*- coding: utf-8 -*-
"""S0 kolu (cevrimdisi yeniden oynatma): iz ozetleri -> karar modeli -> uyari turu basina P(evet). Etiket okumaz.

1) python3 s0_kos.py ozet --dataset shanghaitech --dumps DIR --out ozetler.jsonl
2) python3 s0_kos.py model --dataset shanghaitech --model X.gguf --ozetler ozetler.jsonl --out s0.jsonl [--sozlesme ad] [--ters]
Ikinci adim yarida kesilirse kaldigi yerden surer (cikti satir satir yazilir).
"""
import argparse
import glob
import hashlib
import json
import multiprocessing as mp
import os
import random
import time

import numpy as np

import common as C
import features as F
import ozet as O
import ozet_p as OP


def _bir(a):
    p, fps, adimlar, tepe = a
    fr = F.load_jsonl(p)
    n = max(int(d["f"]) for d in fr) + 1
    fr = F.frames_dense(fr, n, fps)
    L = {}
    for ad in adimlar:  # butun ritimlerin pencereleri tek dosyada; ayni kareyle biten pencere bir kez yazilir
        L.update({w[0]: w for w in (OP if tepe else O).video_ozetleri(fr, fps, ad)})
    return os.path.splitext(os.path.basename(p))[0], n, [L[k] for k in sorted(L)]


def ozet_yaz(a):
    fps = C.get_dataset_cfg(a.dataset)["fps"]
    ps = sorted(glob.glob(os.path.join(os.path.expanduser(a.dumps), "*.jsonl")))
    with mp.Pool(a.jobs) as pool, open(a.out + ".part", "w", encoding="utf-8") as f:
        for vid, n, L in pool.imap(_bir, [(p, fps, a.adim, getattr(a, "tepe", False)) for p in ps]):
            for kare, bos, oz in L:
                f.write(json.dumps({"vid": vid, "f": kare, "T": n, "bos": bos, "ozet": oz}) + "\n")
    os.replace(a.out + ".part", a.out)
    print("ozet yazildi:", a.out, sum(1 for _ in open(a.out)))


def model_kos(a):
    import karar as K
    s = K.sozlesme_yukle(a.sozlesme or a.dataset)
    turler = list(s["alerts"])
    onek = K.onek_metni(s)
    kim = {"model": os.path.basename(a.model), "sozlesme": a.sozlesme or a.dataset, "ters": a.ters, "duzen": a.duzen,
           "nedensel": a.nedensel, "turler": turler, "onek_sha": hashlib.sha256((onek + K.soru_metni("X", a.ters)).encode()).hexdigest()[:16]}
    bitti = set()
    if os.path.exists(a.out):
        with open(a.out, "rb+") as f:  # kart kapanirsa son satir yarim kalabilir: at
            b = f.read()
            if b and not b.endswith(b"\n"):
                f.truncate(b.rfind(b"\n") + 1)
    if os.path.exists(a.out) and os.path.getsize(a.out):
        with open(a.out, encoding="utf-8") as f:
            b = json.loads(f.readline())
            if b != kim:
                raise SystemExit("cikti dosyasi baska bir ayarla yazilmis: %s" % a.out)
            for l in f:
                d = json.loads(l)
                bitti.add((d["vid"], d["f"]))
    with open(a.ozetler, encoding="utf-8") as f:
        W = [json.loads(l) for l in f]
    if a.video:
        W = [w for w in W if w["vid"] in set(a.video)]
    if a.ritim:
        n = int(round(a.ritim * C.get_dataset_cfg(a.dataset)["fps"]))
        W = [w for w in W if w["f"] % n == n - 1]
    if a.ornek:  # sabit tohumla secilen pencereler (duyarlilik testleri icin); siralama korunur
        dolu = [i for i, w in enumerate(W) if not w["bos"]]
        W = [W[i] for i in sorted(random.Random(0).sample(dolu, min(a.ornek, len(dolu))))]
    is_ = [w for w in W if (w["vid"], w["f"]) not in bitti]
    print("pencere", len(W), "kalan", len(is_), "bos (model cagrilmaz)", sum(w["bos"] for w in is_), flush=True)
    if not is_ and bitti:
        print("BITTI (yapilacak pencere yok)", a.out, flush=True)
        return
    km = K.KararMotoru(a.model)
    km.onek(onek)
    S = (km.sorular([K.secim_metni(turler, a.ters)], len(turler) + 1) if a.duzen == "secim"
         else km.sorular([K.soru_metni(t, a.ters) for t in turler]))
    t0 = time.time()
    with open(a.out, "a", encoding="utf-8") as f:
        if not bitti and f.tell() == 0:
            f.write(json.dumps(kim) + "\n")
        for i, w in enumerate(is_):
            if w["bos"]:
                p, ms, ham = [0.0] * len(turler), None, None
            else:
                lg, lz, t = km.karar(w["ozet"], S, a.nedensel)
                if a.duzen == "secim":
                    p = K.p_secim(lg, km.sicaklik)[0]
                    p = (p[::-1] if a.ters else p)[1:]
                else:
                    p = K.p_evet(lg, km.sicaklik, a.ters)
                p, ms, ham = [round(float(v), 5) for v in p], round(t["toplam_ms"], 1), [round(float(v), 3) for v in lg.ravel()]
            f.write(json.dumps({"vid": w["vid"], "f": w["f"], "T": w["T"], "p": p, "ms": ms, "lg": ham}) + "\n")
            if i % 50 == 49:
                f.flush()
                print("%d/%d  %.2f karar/s" % (i + 1, len(is_), (i + 1) / (time.time() - t0)), flush=True)
    km.close()
    print("BITTI", a.out, "sure %.0f s" % (time.time() - t0), flush=True)


def s0_skor(yol, vids_T, gecikme_kare=0, adim=None):
    """S0 ciktisi -> {vid: S[T, K]}: her karara kadar 0, sonra son karar tutulur (nedensel). adim: yalnizca bu araliktaki (kare)
    pencereler kullanilir; None: dosyadaki butun pencereler."""
    out = {}
    with open(yol, encoding="utf-8") as f:
        b = json.loads(f.readline())
        K_ = len(b["turler"])
        L = {}
        for l in f:
            d = json.loads(l)
            if adim is None or d["f"] % adim == adim - 1:
                L.setdefault(d["vid"], []).append((d["f"], d["p"]))
    for v, T in vids_T.items():
        S = np.zeros((T, K_), np.float32)
        for fr, p in sorted(L.get(v, [])):
            S[min(fr + gecikme_kare, T):] = p
        out[v] = S
    return out, b


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="k")
    o = sp.add_parser("ozet")
    m = sp.add_parser("model")
    for q in (o, m):
        q.add_argument("--dataset", required=True)
        q.add_argument("--out", required=True, type=os.path.expanduser)
    o.add_argument("--dumps", required=True)
    o.add_argument("--jobs", type=int, default=6)
    o.add_argument("--adim", type=float, nargs="+", default=[1.0, 1.5], help="pencere araliklari (s)")
    o.add_argument("--tepe", action="store_true", help="S0-P: pencerenin butun karelerini kapsayan ozet (ozet_p.py)")
    m.add_argument("--model", required=True, type=os.path.expanduser)
    m.add_argument("--ozetler", required=True, type=os.path.expanduser)
    m.add_argument("--sozlesme")
    m.add_argument("--video", nargs="+")
    m.add_argument("--ritim", type=float, help="yalnizca bu araliktaki (s) pencereler")
    m.add_argument("--ornek", type=int, help="yalnizca sabit tohumla secilen N dolu pencere")
    m.add_argument("--ters", action="store_true")
    m.add_argument("--nedensel", action="store_true")
    m.add_argument("--duzen", default="soru11", choices=["soru11", "secim"])
    a = ap.parse_args()
    {"ozet": ozet_yaz, "model": model_kos}[a.k](a)
