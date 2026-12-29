# -*- coding: utf-8 -*-
"""Egitilmis ek agirligi (.safetensors, s1_egit.py) karttaki motorun okudugu GGUF dosyasina cevirir.
  python ek_gguf.py ek_en_iyi.safetensors s1_ek.gguf --model openchoice-v2-compact-Q4_K_M.gguf
Dosyadaki birlesik tensorler (attn_qkv_gate = [qkv | z]) icin iki ek tek ekte birlestirilir."""
import argparse
import os

import gguf
import numpy as np
from safetensors import safe_open


def cevir(kaynak, hedef, model):
    var = {t.name: t for t in gguf.GGUFReader(os.path.expanduser(model)).tensors}
    with safe_open(os.path.expanduser(kaynak), "np") as f:
        d, bilgi = {k: f.get_tensor(k).astype(np.float32) for k in f.keys()}, f.metadata() or {}
    ad, w = sorted({k[:-2] for k in d}), gguf.GGUFWriter(os.path.expanduser(hedef), "karar-eki")
    for k, v in bilgi.items():
        w.add_string("karar.%s" % k, v)
    n, bitti = 0, set()
    for a in ad:
        if a in bitti:
            continue
        A, B, y = d[a + ".A"], d[a + ".B"], a
        if a not in var:  # birlesik tensor: attn_qkv + attn_gate
            kok = a.rsplit(".", 2)[0]
            y = kok + ".attn_qkv_gate.weight"
            assert y in var and a.split(".")[-2] in ("attn_qkv", "attn_gate"), "bilinmeyen tensor " + a
            cift = [kok + ".attn_qkv.weight", kok + ".attn_gate.weight"]
            r, satir = A.shape[0], [8192, 4096]
            P = [(d[c + ".A"], d[c + ".B"]) if c + ".A" in d else (np.zeros_like(A), np.zeros((s, r), np.float32)) for c, s in zip(cift, satir)]
            A = np.concatenate([p[0] for p in P])
            B = np.concatenate([np.concatenate([P[0][1], np.zeros((satir[0], r), np.float32)], 1), np.concatenate([np.zeros((satir[1], r), np.float32), P[1][1]], 1)])
            bitti |= set(cift)
        en, sat = int(var[y].shape[0]), int(var[y].shape[1])
        assert A.shape[1] == en and B.shape[0] == sat, (y, A.shape, B.shape, en, sat)
        w.add_tensor(y + ".A", np.ascontiguousarray(A))
        w.add_tensor(y + ".B", np.ascontiguousarray(B))
        n += 1
    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_tensors_to_file()
    w.close()
    print("matris", n, "boyut %.1f MB" % (os.path.getsize(os.path.expanduser(hedef)) / 1e6), bilgi)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("kaynak")
    ap.add_argument("hedef")
    ap.add_argument("--model", default="~/proje/model/openchoice-v2-compact-Q4_K_M.gguf")
    a = ap.parse_args()
    cevir(a.kaynak, a.hedef, a.model)
