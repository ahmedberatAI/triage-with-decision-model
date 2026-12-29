# Literaturun olcusu: butun test videolarinin kareleri birlestirilerek kare duzeyinde AUC (micro). Skor = kare basina en yuksek uyari puani. Normallestirme yok; ayrica 0,5 s Gauss yumusatmasiyla.
import os, sys, glob, numpy as np
import common as C, esit_butce as EB, labels as LB
def auc(y, s):
    o = np.argsort(s, kind="stable"); s2 = s[o]; r = np.empty(len(s)); i = np.r_[0, np.flatnonzero(np.diff(s2)) + 1, len(s)]
    for a, b in zip(i[:-1], i[1:]): r[o[a:b]] = (a + b - 1) / 2.0
    p = y.sum(); return (r[y].sum() - p * (p - 1) / 2.0) / (p * (len(y) - p))
def yum(x, sg):
    k = int(3 * sg) | 1; g = np.exp(-0.5 * (np.arange(-k, k + 1) / sg) ** 2); g /= g.sum(); return np.convolve(np.pad(x, k, mode="edge"), g, "valid")


def main():
    R = {}
    for ds in ("shanghaitech", "avenue"):
        fps = C.get_dataset_cfg(ds)["fps"]; ek = [k for k in ("Ms", "Msd", "Ms2d", "S1", "S4k400", "S5k100", "SC0", "SC4", "SCd") if glob.glob(os.path.join(C.SONUC, "pc", "%s_%s.*" % (ds, k)))]
        A = EB.yukle(ds, ds, [], ek_kol=["%s=%s" % (k, k) for k in ek])
        for y in sorted(glob.glob(os.path.join(C.SONUC, "etiketsiz", ds + "_*.npz"))):
            ad = os.path.basename(y)[len(ds) + 1:-4]
            if ad.split("_")[0] in ("M", "R", "D", "Rortak", "M10") and not ad.startswith("normal"): z = np.load(y); A["[etiketli] " + ad] = {v: z[v] for v in z.files}
        L = {v: np.asarray(LB.load_labels(ds, v)["anom"]) > 0 for v in A["R0"]}
        for k, S in A.items():
            if set(S) != set(L): R.setdefault(k, {})[ds] = (len(S), None, None); continue
            n = {v: min(len(L[v]), len(S[v])) for v in L}; Y = np.concatenate([L[v][:n[v]] for v in sorted(L)]); m = {v: np.asarray(S[v], float).max(1)[:n[v]] for v in L}
            R.setdefault(k, {})[ds] = (len(S), auc(Y, np.concatenate([m[v] for v in sorted(L)])), auc(Y, np.concatenate([yum(m[v], 0.5 * fps) for v in sorted(L)])))
        print(ds, "video", len(L), "kare", len(Y), "olayli kare payi %.3f" % Y.mean())
    print("%-28s %-28s %-28s" % ("kol", "ShanghaiTech AUC ham / yum.", "Avenue AUC ham / yum."))
    for k, r in R.items(): print("%-28s " % k + " ".join("%-28s" % ("yok" if d not in r else "video %d, eksik" % r[d][0] if r[d][1] is None else "%.1f / %.1f" % (100 * r[d][1], 100 * r[d][2])) for d in ("shanghaitech", "avenue")))


if __name__ == "__main__":
    main()
