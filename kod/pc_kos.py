# -*- coding: utf-8 -*-
"""s0_kos.py "model" adiminin PC'deki toplu karsiligi (pc_model.py ile). Cikti bicimi aynidir; butun degerlendirme betikleri calisir.

python pc_kos.py kos --dataset shanghaitech --ozetler o.jsonl --out s0.jsonl --duzen secim --ritim 1.5 [--sozlesme ad] [--ters] [--ek ek.safetensors]
python pc_kos.py denk --ref kart.jsonl --out pc.jsonl      # karttaki logitlerle karsilastirma
"""
import argparse
import hashlib
import json
import os
import random
import time

import numpy as np

import common as C
import izin as IZ
import karar as K

MODEL = "~/proje/model/openchoice-v2-compact-Q4_K_M.gguf"
BELIRTEC = "~/proje/model/processor/tokenizer.json"


def ac(ek=None, tur="float16", cihaz="cuda"):
    """tur: matris carpimlarinin turu; float16 karttaki motorla ayni."""
    import torch
    import pc_model as M
    torch.backends.cuda.matmul.allow_tf32 = True
    m = M.KararModeli(MODEL, os.path.expanduser(BELIRTEC), cihaz, getattr(torch, tur))
    if ek:
        m.ek_yukle(os.path.expanduser(ek))
    return m


def logitler(m, onek_metni, isler, na, jeton_butcesi=9000, ilerleme=None):
    """isler: [(ozet_metni, soru_metni)] -> [N, na] logit. Benzer uzunluktakiler ayni partide islenir; sonuc sirasi korunur."""
    import torch
    onb = {}

    def bel(s):
        if s not in onb:
            onb[s] = m.belirtec(s)
        return onb[s]
    D = [(m.belirtec(o + "\n</state>\n\n"), bel(s)) for o, s in isler]
    sira = sorted(range(len(D)), key=lambda i: len(D[i][0]) + len(D[i][1]))
    out = np.zeros((len(D), na), np.float32)
    with torch.inference_mode():
        P = m.onek(m.belirtec(onek_metni))
        i, t0 = 0, time.time()
        while i < len(sira):
            j = i + 1
            while j < len(sira) and (j - i + 1) * (len(D[sira[j]][0]) + len(D[sira[j]][1])) <= jeton_butcesi:
                j += 1
            out[sira[i:j]] = m.dal(P, [D[q] for q in sira[i:j]])[:, :na].float().cpu().numpy()
            i = j
            if ilerleme and (i == len(sira) or i // 200 != (i - 1) // 200):
                ilerleme(i, len(sira), time.time() - t0)
    return out


def kos(a, m=None):
    s = K.sozlesme_yukle(a.sozlesme or a.dataset)
    turler = list(s["alerts"])
    onek = K.onek_metni(s)
    kim = {"model": os.path.basename(MODEL), "sozlesme": a.sozlesme or a.dataset, "ters": a.ters, "duzen": a.duzen, "nedensel": False, "turler": turler,
           "onek_sha": hashlib.sha256((onek + K.soru_metni("X", a.ters)).encode()).hexdigest()[:16], "nerede": "PC", "ek": os.path.basename(a.ek) if a.ek else None}
    with open(os.path.expanduser(a.ozetler), encoding="utf-8") as f:
        W = [json.loads(l) for l in f]
    if a.ritim:
        n = int(round(a.ritim * C.get_dataset_cfg(a.dataset)["fps"]))
        W = [w for w in W if w["f"] % n == n - 1]
    if a.ornek:
        dolu = [i for i, w in enumerate(W) if not w["bos"]]
        W = [W[i] for i in sorted(random.Random(0).sample(dolu, min(a.ornek, len(dolu))))]
    dolu = [w for w in W if not w["bos"]]
    m = m or ac(a.ek)
    t0 = time.time()
    if a.duzen == "secim":
        q, na = [K.secim_metni(turler, a.ters)], len(turler) + 1
    else:
        q, na = [K.soru_metni(t, a.ters) for t in turler], 2
    L = {}
    for iz, sr in IZ.gruplar(a.dataset, [w["vid"] for w in dolu]).items():  # kamera basina izinli turler; cogu kumede tek grup
        si, yer = IZ.sozlesme(s, iz)
        if iz:
            assert a.duzen == "secim" and not a.ters
            onek, q, na = K.onek_metni(si), [K.secim_metni(list(si["alerts"]), a.ters)], len(si["alerts"]) + 1
        lg = logitler(m, onek, [(dolu[i]["ozet"], x) for i in sr for x in q], na).reshape(len(sr), len(q), na)
        for i, l in zip(sr, lg):
            w = dolu[i]
            if a.duzen == "secim":
                p = K.p_secim(l)[0]
                p = (p[::-1] if a.ters else p)[1:]
            else:
                p = K.p_evet(l, 1.0, a.ters)
            if iz:
                t, tl = np.zeros(len(turler)), np.full(len(turler) + 1, -99.0)
                t[yer], tl[0], tl[np.array(yer) + 1] = p, l[0, 0], l[0, 1:]
                p, l = t, tl
            L[(w["vid"], w["f"])] = ([round(float(v), 5) for v in p], [round(float(v), 3) for v in l.ravel()])
        if iz or len(sr) < len(dolu):
            print("izinli", iz, "pencere", len(sr), flush=True)
    out = os.path.expanduser(a.out)
    with open(out + ".part", "w", encoding="utf-8") as f:
        f.write(json.dumps(kim) + "\n")
        for w in W:
            p, h = L.get((w["vid"], w["f"]), ([0.0] * len(turler), None))
            f.write(json.dumps({"vid": w["vid"], "f": w["f"], "T": w["T"], "p": p, "ms": None, "lg": h}) + "\n")
    os.replace(out + ".part", out)
    print("BITTI", a.out, "pencere", len(W), "dolu", len(dolu), "sure %.0f s" % (time.time() - t0), flush=True)
    return m


class PCMotor(object):
    """karar.KararMotoru ile ayni arayuz; boylece kart icin yazilmis kucuk deneyler (sozlesme_ek.py, sozlesme_degisimi.py,
    jevbench_denetimi.py) PC'de degismeden calisir: python pc_kos.py betik sozlesme_ek.py --model X --ozetler ... --out ..."""
    ek = None

    def __init__(self, gguf=None, **_):
        self.m, self.sicaklik = ac(self.ek), 1.0

    def meta(self, key):
        return None

    def onek(self, metin):
        import torch
        with torch.inference_mode():
            self.P = self.m.onek(self.m.belirtec(metin))
        return self.P[1]

    def sorular(self, metinler, harf_sayisi=2):
        return {"T": [self.m.belirtec(x) for x in metinler], "nq": len(metinler), "na": harf_sayisi}

    def karar(self, ozet, S, nedensel_soru=False):
        import torch
        assert not nedensel_soru
        o, t = self.m.belirtec(ozet + "\n</state>\n\n"), time.time()
        with torch.inference_mode():
            lg = self.m.dal(self.P, [(o, q) for q in S["T"]])[:, :S["na"]].float().cpu().numpy()
        return lg, np.zeros(S["nq"], np.float32), {"toplam_ms": 1000 * (time.time() - t), "ozet_tok": len(o)}

    def close(self):
        self.m = None


def betik(ad, arg):
    import runpy
    import sys
    K.KararMotoru = PCMotor
    sys.argv = [ad] + arg
    runpy.run_path(ad, run_name="__main__")


def oku(yol):
    with open(os.path.expanduser(yol), encoding="utf-8") as f:
        b, L = json.loads(f.readline()), f.read().split("\n")
    if L and L[-1]:  # yarida kesilmis son satir (kartin cokmesi) atilir
        L.pop()
    return b, {(d["vid"], d["f"]): d for d in (json.loads(x) for x in L if x)}


def denk(ref, yeni):
    """Karttaki ve PC'deki ciktiyi karsilastirir."""
    ba, A = oku(ref)
    bb, B = oku(yeni)
    assert ba["turler"] == bb["turler"] and ba["duzen"] == bb["duzen"] and ba["onek_sha"] == bb["onek_sha"], "ayarlar farkli"
    k = [x for x in A if x in B and A[x]["lg"] is not None]
    a, b = np.array([A[x]["lg"] for x in k]), np.array([B[x]["lg"] for x in k])
    if ba["duzen"] == "secim":
        a, b = a - a.mean(1, keepdims=True), b - b.mean(1, keepdims=True)
    else:
        a, b = a[:, 0::2] - a[:, 1::2], b[:, 0::2] - b[:, 1::2]
    pa, pb = np.array([A[x]["p"] for x in k]), np.array([B[x]["p"] for x in k])
    bos = sum(1 for x in A if x in B and (A[x]["lg"] is None) != (B[x]["lg"] is None))
    r = {"pencere": len(k), "eksik": len(set(A) - set(B)), "bos_farki": bos, "logit_fark_ort": float(np.abs(a - b).mean()), "logit_fark_p99": float(np.percentile(np.abs(a - b), 99)),
         "logit_fark_max": float(np.abs(a - b).max()), "p_fark_ort": float(np.abs(pa - pb).mean()), "p_fark_max": float(np.abs(pa - pb).max()),
         "ayni_secim": float((a.argmax(1) == b.argmax(1)).mean()) if ba["duzen"] == "secim" else None,
         "ayni_uyari_karari": float(((pa >= 0.5) == (pb >= 0.5)).mean()), "farkli_uyari_karari": int(((pa >= 0.5) != (pb >= 0.5)).any(1).sum())}
    print(json.dumps(r, indent=1))
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="k", required=True)
    q = sp.add_parser("kos")
    q.add_argument("--dataset", required=True)
    q.add_argument("--ozetler", required=True)
    q.add_argument("--out", required=True)
    q.add_argument("--sozlesme")
    q.add_argument("--ritim", type=float)
    q.add_argument("--ornek", type=int)
    q.add_argument("--ters", action="store_true")
    q.add_argument("--duzen", default="secim", choices=["secim", "soru11"])
    q.add_argument("--ek")
    d = sp.add_parser("denk")
    d.add_argument("--ref", required=True)
    d.add_argument("--out", required=True)
    b = sp.add_parser("betik")
    b.add_argument("--ek")
    b.add_argument("ad")
    b.add_argument("arg", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    if a.k == "betik":
        PCMotor.ek = a.ek
        betik(a.ad, a.arg)
    else:
        kos(a) if a.k == "kos" else denk(a.ref, a.out)
