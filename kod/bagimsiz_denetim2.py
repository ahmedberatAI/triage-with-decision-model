# -*- coding: utf-8 -*-
"""Rapordaki ana sayilarin ikinci, bagimsiz hesabi. Proje modullerinden hicbirini kullanmaz: ham karar dosyalarini (modelin olasiliklari, kurallarin kare puanlari)
ve ham etiket dosyalarini okur, tanimlari ON_KAYIT.md'den yeniden yazar, sonucu sonuclar/pc/{gelistirme,temiz}.json ile karsilastirir.
  python bagimsiz_denetim2.py gelistirme            (ShanghaiTech, Avenue)
  python bagimsiz_denetim2.py temiz                 (UCSD, BEHAVE, CAVIAR; yalnizca temiz test bittikten sonra)"""
import glob
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import numpy as np

P = os.path.expanduser("~/proje/")
E, Q = P + "sonuclar/etiketsiz/", P + "sonuclar/pc/"
FPS = {"shanghaitech": 24.0, "avenue": 25.0, "ucsd": 10.0, "behave": 25.0, "caviar": 25.0}


def dogruluk(ds, T):
    """-> {video: (olay karesi, sayilmayan kare)}"""
    A = {}
    if ds == "shanghaitech":
        for v in T:
            A[v] = np.load(P + "veri/shanghaitech/testing/test_frame_mask/%s.npy" % v).ravel() > 0
    elif ds == "avenue":
        from scipy.io import loadmat
        for v in T:
            A[v] = np.array([bool(np.asarray(x).any()) for x in loadmat(P + "veri/avenue/ground_truth_demo/testing_label_mask/%d_label.mat" % int(v))["volLabel"].ravel()])
    elif ds == "ucsd":
        for ped in ("ped1", "ped2"):
            y = glob.glob(P + "veri/ucsd/dogruluk/**/UCSD%s.m" % ped, recursive=True)[0]
            S = [re.sub(r"%.*", "", s) for s in open(y, encoding="latin-1") if "gt_frame" in re.sub(r"%.*", "", s) and "=" in s]
            for n, s in enumerate(S, 1):
                v = "%s_Test%03d" % (ped, n)
                if v in T:
                    a = np.zeros(T[v], bool)
                    for b, e in re.findall(r"(\d+)\s*:\s*(\d+)", s.split("=", 1)[1]):
                        a[int(b) - 1:int(e)] = True
                    A[v] = a
    elif ds == "behave":
        D = {v: (int(v.split("-")[0]), np.zeros(n, bool), np.zeros(n, bool)) for v, n in T.items()}
        for s in open(P + "veri/behave/dogruluk/markup.txt", encoding="latin-1"):
            p = [x.strip() for x in s.split("//")[0].split(";")]
            z = [int(x) for x in p if x.isdigit()]
            ad = "".join(x for x in p if x and not re.search(r"[\d\[\]]", x)).replace(" ", "").lower()
            if len(z) < 2 or not ad or "label" in ad:
                continue
            for n0, a, k in D.values():
                i, j = max(z[-2] - n0, 0), min(z[-1] - n0 + 1, len(a))
                if j > i:
                    k[i:j] = True
                    if ad in ("chase", "runtogether", "fight"):
                        a[i:j] = True
        return {v: (a, ~k) for v, (_, a, k) in D.items()}
    else:
        yerde = ("Rest_SlumpOnFloor", "Rest_WiggleOnFloor", "Rest_FallOnFloor")
        al = lambda h, t: re.sub(r"[\s_-]+", " ", (h.findtext(t) or "").strip().lower())  # noqa: E731
        for v, n in T.items():
            a, kap = np.zeros(n, bool), np.zeros(n, bool)
            for y in glob.glob(P + "veri/caviar/dogruluk/%s/*.xml" % v):
                for fr in ET.parse(y).getroot().iter("frame"):
                    t = int(fr.get("number"))
                    if t < n:
                        kap[t] = True
                        for h in fr.iter("hypothesis"):
                            m, r, c, s = (al(h, k) for k in ("movement", "role", "context", "situation"))
                            a[t] |= m == "running" or r in ("fighter", "fighters", "left object", "leftobject", "leaving object") or "victim" in r or (s == "inactive" and (c.startswith("drop") or v in yerde))
            A[v] = (a, ~kap)
        return A
    return {v: (a, np.zeros(len(a), bool)) for v, a in A.items()}


def kosular(m):
    d = np.flatnonzero(np.diff(np.concatenate([[0], np.asarray(m, int), [0]])))
    return list(zip(d[::2], d[1::2]))  # [bas, son)


def parca(olay, yok, uyari, fps):
    """bir dakikalik bolumler -> [bolum, 5]: olay, yakalanan, olay icinde uyari, bos uyari, normal sure"""
    T, o, s = len(olay), int(round(0.5 * fps)), int(round(2 * fps))
    yakin = np.zeros(T, bool)
    R = kosular(olay)
    for b, e in R:
        yakin[max(b - o, 0):e + s] = True
    dis = ~yakin & ~yok
    n = max(int(round(T / (60.0 * fps))), 1)
    c = np.zeros((n, 5))
    yer = np.minimum(np.arange(T) * n // T, n - 1)
    for b, e in R:
        c[yer[b], 0] += 1
        c[yer[b], 1] += uyari[max(b - o, 0):e + s].any()
    for i in range(n):
        k = yer == i
        c[i, 2:] = (uyari & olay & k).sum(), (uyari & dis & k).sum(), (dis & k).sum()
    c[:, 2:] /= fps
    return c


def puan(c):
    y, z = c[1] / c[0], (c[2] / (c[2] + c[3]) if c[2] + c[3] else np.nan)
    return (2 * y * z / (y + z) if np.isfinite(z) and y + z > 0 else 0.0), y, 60 * c[3] / c[4]


def logit(p):
    p = np.clip(p, 1e-3, 1 - 1e-3)
    return np.log(p / (1 - p))


def model(ds, T, fps):
    """modelin uyari olasiligi: karar kareden 1.098 ms sonra gecerli olur ve bir sonrakine kadar surer"""
    S, g = {v: np.zeros(n) for v, n in T.items()}, int(round(1.098 * fps))
    for l in open(Q + ds + "_S30.jsonl", encoding="utf-8").read().splitlines()[1:]:
        d = json.loads(l)
        x = 0.0
        if d.get("lg"):
            x = np.exp(np.array(d["lg"]) - max(d["lg"]))
            x = 1 - x[0] / x.sum()
        S[d["vid"]][d["f"] + g:] = x
    return S


def main(ad, kumeler):
    R, r, FARK, HEPSI = json.load(open(Q + ad + ".json", encoding="utf-8")), np.random.default_rng(7), {}, []
    for ds in kumeler:
        fps = FPS[ds]
        y0 = E + ds + "_R0A.npz" if os.path.exists(E + ds + "_R0A.npz") else Q + ds + "_R0A.npz"
        z = {k: np.load(y) for k, y in (("R0", E + ds + "_R0.npz"), ("C", E + ds + "_C.npz"), ("R0A", y0))}
        T = {v: len(z["R0"][v]) for v in z["R0"].files}
        D, S = dogruluk(ds, T), model(ds, T, fps)
        U = {"R0": lambda v: z["R0"][v].max(1) >= 0.5, "R0A": lambda v: z["R0A"][v].max(1) >= 0.5, "Ce": lambda v: z["C"][v].max(1) >= 0.39, "S30e": lambda v: S[v] >= 0.60,
             "SC30e": lambda v: 1 / (1 + np.exp(-0.5 * (logit(z["C"][v].max(1)) + logit(S[v])))) >= 0.47}
        B = {k: np.concatenate([parca(D[v][0], D[v][1], u(v), fps) for v in sorted(T)]) for k, u in U.items()}
        i = r.integers(0, len(B["R0"]), (4000, len(B["R0"])))
        for k, b in B.items():
            f = puan(b.sum(0))
            s = R[k]["kume"][ds]
            HEPSI.append(abs(f[0] - s[0]))
            print("%-12s %-6s F1 %.4f (ana program %.4f, fark %+.4f)  yakalama %.3f / %.3f  bos uyari %.2f / %.2f dk/saat  olay %d" % (ds, k, f[0], s[0], f[0] - s[0], f[1], s[1], f[2], s[3], b[:, 0].sum()))
        for k in ("R0", "R0A", "Ce", "S30e"):
            x = np.array([puan(p)[0] - puan(q)[0] for p, q in zip(B["SC30e"][i].sum(1), B[k][i].sum(1))])
            FARK.setdefault(k, []).append((puan(B["SC30e"].sum(0))[0] - puan(B[k].sum(0))[0], x))
    print("\nonerilen sistemin farki (kumelerin ortalamasi, bagimsiz yeniden ornekleme):")
    for k, L in FARK.items():
        a = np.percentile(np.mean([x for _, x in L], 0), [2.5, 97.5])
        s = R["SC30e-" + k]["ortalama"]
        print("  %-5s %+.3f [%+.3f, %+.3f]   ana program %+.3f [%+.3f, %+.3f]" % (k, np.mean([f for f, _ in L]), a[0], a[1], *s))
    print("en buyuk F1 farki: %.4f" % max(HEPSI))


if __name__ == "__main__":
    a = sys.argv[1]
    main(a, ("shanghaitech", "avenue") if a == "gelistirme" else ("ucsd", "behave", "caviar"))
