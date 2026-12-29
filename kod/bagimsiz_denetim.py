# -*- coding: utf-8 -*-
"""Ana sayilarin bagimsiz denetimi: proje modullerinden hicbirini kullanmaz, etiketleri ham dosyalardan okur.
python3 bagimsiz_denetim.py [yineleme]"""
import glob
import json
import os
import re
import sys

import h5py
import numpy as np
from scipy.io import loadmat

P = os.path.expanduser("~/proje/")
E = P + "sonuclar/etiketsiz/"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
SHT = ["bicycle", "car", "motorcycle", "skateboarding", "hand_truck", "running", "loitering", "falling", "fighting", "throwing", "jumping"]
AVE = ["bicycle", "dancing", "running", "throwing", "too_close"]
VK = {"shanghaitech": ["bicycle", "car", "motorcycle", "skateboarding", "running", "loitering"], "avenue": ["bicycle", "running"]}


def etiket(ds):
    A = {}
    if ds == "shanghaitech":
        for p in glob.glob(P + "veri/shanghaitech/testing/test_frame_mask/*.npy"):
            A[os.path.basename(p)[:-4]] = np.load(p).ravel() > 0
    else:
        for p in glob.glob(P + "veri/avenue/ground_truth_demo/testing_label_mask/*_label.mat"):
            L = loadmat(p)["volLabel"].ravel()
            A["%02d" % int(re.match(r"(\d+)_", os.path.basename(p)).group(1))] = np.array([bool(np.asarray(f).any()) for f in L])
    tur, on, kl = (SHT, "shtech", "c-shtech_labels") if ds == "shanghaitech" else (AVE, "avenue", "c-avenue_labels")
    Y = {v: np.zeros((len(a), len(tur)), bool) for v, a in A.items()}
    for j, t in enumerate(tur):
        with h5py.File(P + "veri/etiketler/%s/%s_%s_label.h5" % (kl, on, t), "r") as f:
            for v in f:
                x = np.asarray(f[v]).ravel() > 0
                assert v in Y and len(x) == len(Y[v]), (ds, t, v, len(x))
                Y[v][:, j] = x
    return tur, A, Y


def parcalar(m):
    L, bas = [], None
    for i, x in enumerate(list(m) + [False]):
        if x and bas is None:
            bas = i
        elif not x and bas is not None:
            L.append((bas, i))  # [bas, i)
            bas = None
    return L


def s0(dosya, T, K, adim, gec):
    S = {v: np.zeros((n, K)) for v, n in T.items()}
    for l in open(dosya, encoding="utf-8").read().splitlines()[1:]:
        d = json.loads(l)
        if (d["f"] + 1) % adim == 0:
            S[d["vid"]][d["f"] + gec:] = d["p"]
    return S


def say(olay_maskesi, anormal, uyari, once, sonra):
    ev = parcalar(olay_maskesi)
    yakin = np.zeros(len(anormal), bool)
    for b, e in parcalar(anormal):
        yakin[max(0, b - once):e + sonra] = True
    yak = 0
    for b, e in ev:
        yak += int(np.any(uyari[max(0, b - once):e + sonra]))
    return [len(ev), yak, np.count_nonzero(uyari & olay_maskesi), np.count_nonzero(uyari & ~yakin), np.count_nonzero(~yakin)]


def F(c):
    c = np.asarray(c, float)
    r, p = c[..., 1] / c[..., 0], c[..., 2] / np.maximum(c[..., 2] + c[..., 3], 1e-9)
    return 2 * r * p / np.maximum(r + p, 1e-9)


for ds, fps, gec, kollar in (("shanghaitech", 24, 26, ["R0", "C", "S0", "R", "M", "D"]), ("avenue", 25, 27, ["R0", "C", "S0", "R", "Rortak", "M"])):
    tur, A, Y = etiket(ds)
    T = {v: len(a) for v, a in A.items()}
    V = sorted(T)
    once, sonra = 12, 2 * fps
    k = [tur.index(t) for t in VK[ds]]
    son = "_capraz" if ds == "shanghaitech" else "_aktarim"
    C = {}
    for kol in kollar:
        if kol == "S0":
            S = Sv = s0(E + ds + "_S0_secim.jsonl", T, len(tur), int(round(1.5 * fps + 1e-9)), gec)
        elif kol in ("R0", "C"):
            z = np.load(E + "%s_%s.npz" % (ds, kol)); S = Sv = {v: z[v] for v in V}
        else:
            z, w = np.load(E + "%s_%s%s.npz" % (ds, kol, son)), np.load(E + "%s_%s%s_vk.npz" % (ds, kol, son))
            S, Sv = {v: z[v] for v in V}, {v: w[v] for v in V}
        C[kol] = (np.array([say(A[v], A[v], (S[v] >= 0.5).any(1), once, sonra) for v in V]),
                  np.array([say(Y[v][:, k].any(1), A[v], (Sv[v][:, k] >= 0.5).any(1), once, sonra) for v in V]))
        print("%-12s %-7s F1 hepsi %.3f  v+k %.3f  yanlis uyari %.1f dk/saat  olay %d / %d" % (
            ds, kol, F(C[kol][0].sum(0)), F(C[kol][1].sum(0)), 60.0 * C[kol][0][:, 3].sum() / C[kol][0][:, 4].sum(), C[kol][0][:, 0].sum(), C[kol][1][:, 0].sum()))
    r = np.random.default_rng(20261222)
    vid_ag = np.stack([np.bincount(r.integers(0, len(V), len(V)), minlength=len(V)) for _ in range(N)])
    sah = np.array([v.split("_")[0] for v in V]); us = np.unique(sah)
    sah_ag = np.stack([np.bincount(r.integers(0, len(us), len(us)), minlength=len(us))[np.searchsorted(us, sah)] for _ in range(N)])
    for b in [x for x in kollar if x != "S0"]:
        for g, ad in ((0, "hepsi"), (1, "v+k")):
            d = F(C["S0"][g].sum(0)) - F(C[b][g].sum(0))
            y = ["%s [%+.3f; %+.3f] P(fark<=0) %.3f" % (n, *np.percentile(F(w @ C["S0"][g]) - F(w @ C[b][g]), [2.5, 97.5]), np.mean(F(w @ C["S0"][g]) - F(w @ C[b][g]) <= 0))
                 for n, w in ((("video", vid_ag), ("sahne", sah_ag)) if ds == "shanghaitech" else (("video", vid_ag),))]
            print("   S0-%-6s %-5s %+.3f  %s" % (b, ad, d, "  ".join(y)))
