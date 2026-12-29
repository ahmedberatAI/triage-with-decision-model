# -*- coding: utf-8 -*-
"""Canli kosunun (ds_dump.py --canli --decision s0) kararlarini, gercekten verildikleri anlarda, kare skoruna cevirir.

Karar, penceresinin son karesi kamerada olustuktan 'kareden_karara_ms' sonra gecerli olur ve sonraki karara kadar tutulur.
Bos pencerede model calismaz; "uyari yok" karari hat gecikmesi kadar sonra gecerlidir. Etiket okunmaz.
  python3 canli_skor.py --klasor DIR --dataset shanghaitech --out shanghaitech_S0-canli.npz
"""
import argparse
import glob
import json
import math
import os

import numpy as np

import common as C


def skor(karar, kareler, n_tur, fps):
    """karar: [{'f','kareden_karara_ms','p'}], kareler: [{'f','pl_ms','dec':{'kf','score'}}] (kare sirasiyla) -> S[T, K]"""
    T = len(kareler)
    ol = {d["f"]: (d["f"] + int(math.ceil(d["kareden_karara_ms"] * fps / 1000.0)), d["p"]) for d in karar}
    for kf in sorted({r["dec"]["kf"] for r in kareler}):  # modele gitmeyen (bos) pencereler
        if kf >= 0 and kf not in ol:
            ol[kf] = (kf + int(math.ceil(max(kareler[kf]["pl_ms"], 0.0) * fps / 1000.0)), [0.0] * n_tur)
    S = np.zeros((T, n_tur), np.float32)
    for f in sorted(ol):
        a, p = ol[f]
        S[min(a, T):] = p
    return S


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--klasor", required=True)
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    fps, out, hata = C.get_dataset_cfg(a.dataset)["fps"], {}, 0
    for p in sorted(glob.glob(os.path.join(os.path.expanduser(a.klasor), "*.karar.json"))):
        r = json.load(open(p))
        hata += bool(r.get("hata"))
        L = [json.loads(l) for l in open(p.replace(".karar.json", ".jsonl"))]
        if r.get("kip"):  # canli2.py (S1, SH): skor kare kare kayitli
            import canli2
            out[os.path.basename(p)[:-len(".karar.json")]] = canli2.canli_skor(L, len(r["turler"]), fps)
            continue
        out[os.path.basename(p)[:-len(".karar.json")]] = skor(r["karar"], L, len(r["turler"]), fps)
    np.savez_compressed(os.path.expanduser(a.out), **out)
    print("canli skor: video %d, kare %d, hatali video %d, uyarili kare orani %.3f" % (
        len(out), sum(len(s) for s in out.values()), hata, np.concatenate([s.max(1) for s in out.values()]).__ge__(0.5).mean()))
