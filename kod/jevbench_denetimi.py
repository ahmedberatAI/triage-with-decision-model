# -*- coding: utf-8 -*-
"""Acik karar sinavi (JevBench'in 231 acik sorusu, github.com/fstandhartinger/jevbench, bb05a33): motor denetimi ve genel karar
becerisi kontrolu. Yayincinin bu GGUF icin bildirdigi: 202/231 (suffix_nc, fast2, islemci). Kamera verisiyle ilgisi yoktur.
  python3 jevbench_denetimi.py --model X.gguf [--cikti f.json]
"""
import argparse
import hashlib
import json
import math
import os
import time
import urllib.request

import numpy as np

import karar as K

KOK = os.path.expanduser("~/proje/veri/jevbench")
TABAN = "https://raw.githubusercontent.com/fstandhartinger/jevbench/bb05a335bc809e61b20c0f745d25499a82b326fc/datasets/public/"
OZET = {"easy.jsonl": "231df3c2c8e88a1a8c137ebe85de96ba70fabd330849098ac7b3c52c70b7172b",
        "original.jsonl": "5c2414edb3006b8bfcb70fda433f0f9ca015759433849f8d3104328a1f7c4180",
        "hard.jsonl": "89e9e6becb33ed88c1de7d42dcc87531b2fb64cfaef4e1986faf7c37b3f80ebb"}


def yukle():
    os.makedirs(KOK, exist_ok=True)
    L = []
    for f, h in OZET.items():
        y = os.path.join(KOK, f)
        if not os.path.exists(y):
            b = urllib.request.urlopen(TABAN + f, timeout=60).read()
            assert hashlib.sha256(b).hexdigest() == h, f
            open(y, "wb").write(b)
        b = open(y, "rb").read()
        assert hashlib.sha256(b).hexdigest() == h, f
        L += [dict(json.loads(x), dosya=f) for x in b.decode("utf-8").splitlines() if x.strip()]
    assert len(L) == 231
    return L


def kanonik(o):
    return o if isinstance(o, str) else json.dumps(o, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def metin(v):
    return v if isinstance(v, str) else json.dumps(v, sort_keys=True)


def blok(bas, soru, sec):
    h = K.HARF[:len(sec)]
    s = []
    for a, (ad, ac) in zip(h, sec):
        ac = ac.strip()
        s.append("%s. %s" % (a, ac or ad) if ac == ad else "%s. %s: %s" % (a, ad, ac) if ac else "%s. %s" % (a, ad))
    return "%s %s\n\nOptions:\n%s\n\nAnswer with one letter: %s." % (bas, soru.strip(), "\n".join(s), ", ".join(h)) + K.SON


def gorunumler(q):
    """-> (anahtarlar, [(soru metni, sira)]) ; sira[j]: j. secenegin ozgun yeri"""
    t, ac = q["type"], str(q.get("instructions") or "")
    k = q.get("criteria")
    if t == "choice":
        sec = [(str(a), str(a) if v is None else metin(v)) for a, v in k.items()]
        n = list(range(len(sec)))
        ac = ac or "Which option applies to the state?"
        return [a for a, _ in sec], [(blok("Question:", ac, sec), n), (blok("Question:", ac, sec[::-1]), n[::-1])]
    if t == "score":
        sec = [("level %d" % i, metin(v)) for i, v in enumerate(k)]
        return [str(i) for i in range(len(sec))], [(blok("Rate the state:", ac or "Which level describes the state?", sec), list(range(len(sec))))]
    d = k if isinstance(k, dict) else {}
    ev = str(d["true"]) if d.get("true") is not None else "Yes / True"
    ha = str(d["false"]) if d.get("false") is not None else "No / False"
    ac = ac or "The statement in the state is true."
    sec = [("yes", ev), ("no", ha)]
    return ["yes", "no"], [(blok("Question:", ac, sec), [0, 1]), (blok("Question:", ac, sec[::-1]), [1, 0])]


def lsm(z):
    z = np.asarray(z, float)
    return z - (z.max() + math.log(np.exp(z - z.max()).sum()))


def sina(sor, L, yaz=None):
    """sor(durum, [soru metinleri], n_secenek) -> logitler [gorunum, secenek]. -> {'tek': dogru sayisi, 'iki': ..., 'satir': [...]}"""
    R, tek, iki = [], 0, 0
    for i, d in enumerate(L):
        A, G = gorunumler(d["question"])
        lg = sor(kanonik(d["state"]), [g for g, _ in G], len(A))
        z = np.zeros((len(G), len(A)))
        for j, (_, s) in enumerate(G):
            z[j, s] = lsm(lg[j])
        p1, p2 = z[0], z.mean(0)
        c = [A[int(np.argmax(p))] for p in (p1, p2)]
        tek += c[0] == str(d["expected"])
        iki += c[1] == str(d["expected"])
        R.append({"id": d["id"], "tur": d["question"]["type"], "aile": d["family"], "beklenen": str(d["expected"]), "tek": c[0], "iki": c[1], "z": np.round(p2, 3).tolist()})
        if yaz and i % 50 == 49:
            yaz("%d/231 tek %d iki %d" % (i + 1, tek, iki))
    return {"tek": tek, "iki": iki, "satir": R}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--yari", type=int, default=1)
    ap.add_argument("--cikti")
    a = ap.parse_args()
    L = yukle()
    km = K.KararMotoru(a.model, yari=a.yari, n_ctx=8192, n_ubatch=2048)
    km.onek(K.BAS)
    t0 = time.time()

    def sor(durum, sorular, n):
        return np.concatenate([km.karar(durum, km.sorular([s], n))[0] for s in sorular])
    r = sina(sor, L, lambda s: print(s, flush=True))
    tur = {t: "%d/%d" % (sum(x["iki"] == x["beklenen"] for x in r["satir"] if x["tur"] == t), sum(x["tur"] == t for x in r["satir"])) for t in ("choice", "noul", "score")}
    print("JevBench-231: iki gorunum %d/231 (yayinci 202: secim 121, evet/hayir 66, puan 15), tek gorunum %d/231; tur basina %s; %.0f s" % (r["iki"], r["tek"], tur, time.time() - t0))
    if a.cikti:
        json.dump(r, open(os.path.expanduser(a.cikti), "w"))
    km.close()
