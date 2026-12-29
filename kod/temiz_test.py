# -*- coding: utf-8 -*-
"""Temiz test: UCSD, BEHAVE ve CAVIAR'da butun kollarin bir kez puanlanmasi. Etiketler acilmadan once yazildi (24 Aralik).

Birincil olcut: uc kumenin bilesik olay F1'lerinin ortalamasi (her kume esit agirlikta). Aralik: kume icinde bir dakikalik bolumlerin (kisa kliplerde
klibin kendisi) yeniden orneklenmesi; kollar ayni orneklerde karsilastirilir. Tek tek kumeler, tur dokumu ve olaysiz kayitlardaki yanlis uyari ayrica verilir.
  python temiz_test.py --kol S1=S1 SH=SH ... --cift SH:C ... --cikti temiz
  python temiz_test.py --kume shanghaitech avenue --kol ...     -> denetim: gelistirme kumelerinde bilinen sayilari vermeli
"""
import argparse
import os

import numpy as np

import common as C
import esit_butce as EB
import etiketsiz_deger as D
import labels_yeni as LY

AKT = ("D", "R", "Rortak", "M")


def bolum_sayim(yg, ya, u, fps, yok=None, sure=60.0):
    """-> [bolum, 5]: olay, yakalanan, olay icindeki uyari (s), yanlis uyari (s), normal sure (s). D.sayim ile ayni tanimlar; olay basladigi bolume yazilir."""
    o, s = D.pay(fps)
    yg, ya, u = np.asarray(yg) > 0, np.asarray(ya) > 0, np.asarray(u).astype(bool)
    n = max(int(round(len(u) / (sure * fps))), 1)
    b = np.minimum(np.arange(len(u)) * n // len(u), n - 1)
    dis = ~D.genislet(ya, o, s)
    if yok is not None:
        dis &= ~np.asarray(yok)
    c = np.zeros((n, 5))
    for x, e in C.runs(yg):
        c[b[x], :2] += [1, bool(u[max(x - o, 0):e + 1 + s].any())]
    for j, m in ((2, u & yg), (3, u & dis), (4, dis)):
        c[:, j] = np.bincount(b, m, n) / fps
    return c


def olc(c):
    r, p = D.oran(c[0 + 1], c[0]), D.oran(c[2], c[2] + c[3])
    return np.array([D.f1(r, p), r, p, 60 * D.oran(c[3], c[4])])


def etiket(ds, T):
    if ds in LY.YENI:
        return {v: LY.yukle(ds, v, T[v]) for v in T}
    import labels as LB  # yalnizca denetim
    return {v: LB.load_labels(ds, v) for v in T}


def kare_auc(E_, S, fps):
    """literaturun olcusu: butun kareler birlikte, 0,5 s yumusatma; belirsiz kareler disarida"""
    from kare_auc import auc, yum
    V = sorted(E_)
    m = np.concatenate([~np.asarray(E_[v].get("belirsiz", np.zeros(len(E_[v]["anom"]), bool))) for v in V])
    y = np.concatenate([np.asarray(E_[v]["anom"]) > 0 for v in V])[m]
    p = np.concatenate([yum(np.asarray(S[v], float).max(1), 0.5 * fps) for v in V])[m]
    return 100 * float(auc(y, p))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kume", nargs="+", default=list(LY.YENI))
    ap.add_argument("--kol", nargs="*", default=[], help="ad=dosya[@aralik,gecikme] (sonuclar/pc)")
    ap.add_argument("--cift", nargs="*", default=[])
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--cikti")
    a = ap.parse_args()
    S, N, E_, FPS = {}, {}, {}, {}
    for ds in a.kume:
        FPS[ds] = C.get_dataset_cfg(ds)["fps"]
        S[ds] = EB.yukle(ds, ds, [(k, "_aktarim") for k in AKT], ek_kol=a.kol)
        T = {v: len(s) for v, s in S[ds]["R0"].items()}
        E_[ds] = etiket(ds, T)
        for v in T:
            assert len(E_[ds][v]["anom"]) == T[v], (ds, v)
        n = ds + "_normal"
        if os.path.exists(os.path.join(EB.EK.KOK, n + "_R0.npz")):
            N[ds] = EB.yukle(ds, n, [(k, "") for k in AKT], ek_kol=a.kol)
        for X in [S[ds]] + ([N[ds]] if ds in N else []):  # EB.yukle'nin S* kollarindan turettigi kademeler: tanimli kol degil
            for k in [k for k in X if k[:2] == "KD" and k not in ("KD", "KDe")]:
                del X[k]
        S[ds]["HEP"] = {v: np.ones((t, 1), np.float32) for v, t in T.items()}  # hic susmayan kol: olcutun tabani
    kollar = [k for k in S[a.kume[0]] if all(k in S[d] for d in a.kume)]
    AUC = {k: [kare_auc(E_[d], S[d][k], FPS[d]) for d in a.kume] for k in kollar}
    B = {k: {d: np.concatenate([bolum_sayim(E_[d][v]["anom"], E_[d][v]["anom"], S[d][k][v].max(1) >= 0.5, FPS[d], E_[d][v].get("belirsiz")) for v in sorted(E_[d])]) for d in a.kume} for k in kollar}
    rng = np.random.RandomState(0)
    pk = {d: rng.randint(0, len(B[kollar[0]][d]), (a.boot, len(B[kollar[0]][d]))) for d in a.kume}
    M, BT, out = {}, {}, {}
    for k in kollar:
        M[k] = np.array([olc(B[k][d].sum(0)) for d in a.kume])
        BT[k] = np.array([[olc(x) for x in B[k][d][pk[d]].sum(1)] for d in a.kume])  # [kume, boot, 4]
    ar = lambda x: tuple(np.nanpercentile(x, [2.5, 97.5]))  # noqa: E731
    L = ["Kümeler: " + "; ".join("%s %d klip, %.1f dk, %d olay" % (d, len(E_[d]), sum(len(e["anom"]) for e in E_[d].values()) / FPS[d] / 60, B[kollar[0]][d][:, 0].sum()) for d in a.kume), "",
         "| Kol | Ortalama F1 [%95] | " + " | ".join("%s F1" % d for d in a.kume) + " | Yakalama (ort.) | Zaman kesinliği (ort.) | Yanlış uyarı dk/saat (ort.) | " + " | ".join("olaysız %s dk/saat" % d for d in N) + " | " + " | ".join("%s AUC" % d for d in a.kume) + " |",
         "|---" * (5 + 2 * len(a.kume) + len(N)) + "|"]
    for k in kollar:
        nn = [60 * D.oran(sum((s.max(1) >= 0.5).sum() for s in N[d][k].values()), sum(len(s) for s in N[d][k].values())) if k in N[d] else float("nan") for d in N]
        m = M[k].mean(0)
        L.append("| %s | %.3f [%.3f–%.3f] | " % ((k, m[0]) + ar(BT[k][:, :, 0].mean(0))) + " | ".join("%.3f" % x for x in M[k][:, 0]) + " | %.2f | %.2f | %.1f | " % tuple(m[1:]) + " | ".join("%.1f" % x for x in nn) + " | " + " | ".join("%.1f" % x for x in AUC[k]) + " |")
        out[k] = {"ortalama": m.tolist(), "f1_aralik": ar(BT[k][:, :, 0].mean(0)), "kume": {d: M[k][i].tolist() for i, d in enumerate(a.kume)}, "olaysiz": dict(zip(N, nn)), "auc": dict(zip(a.kume, AUC[k]))}
    L += ["", "Eşleştirilmiş farklar, F1 (ortalama; tek tek kümeler):"]
    for c in a.cift:
        x, y = c.split(":")
        if x in M and y in M:
            f = M[x][:, 0] - M[y][:, 0]
            b = BT[x][:, :, 0] - BT[y][:, :, 0]
            L.append("- %s − %s: %+.3f [%+.3f, %+.3f]; " % ((x, y, f.mean()) + ar(b.mean(0))) + "; ".join("%s %+.3f [%+.3f, %+.3f]" % ((d, f[i]) + ar(b[i])) for i, d in enumerate(a.kume)))
            out["%s-%s" % (x, y)] = {"ortalama": [f.mean()] + list(ar(b.mean(0))), "kume": {d: [f[i]] + list(ar(b[i])) for i, d in enumerate(a.kume)}}
    for d in a.kume:
        K = max(s.shape[1] for s in S[d]["R0"].values())  # tur bilmeyen kollarin puani tur disi bir sutuna yazilir: yakalama sayilir, dogru tur sayilmaz
        dok = {k: D.tur_dokumu({v: s if s.shape[1] >= K else np.c_[np.zeros((len(s), K), np.float32), s[:, :1]] for v, s in S[d][k].items()}, E_[d], FPS[d]) for k in kollar}
        if any(x[0] for x in dok[kollar[0]].values()):
            L += ["", "%s, tür başına yakalanan (doğru türle) / o türden yanlış uyarı süresi (s):" % d, "| Tür | olay | " + " | ".join(kollar) + " |", "|---" * (len(kollar) + 2) + "|"]
            L += ["| %s | %d | " % (t, dok[kollar[0]][t][0]) + " | ".join("%d (%d) / %.0f" % tuple(x[t][1:]) for x in dok.values()) + " |" for t in dok[kollar[0]]]
            out["tur_" + d] = dok
    print("\n".join(L))
    if a.cikti:
        C.save_json(os.path.join(C.SONUC, "pc", a.cikti + ".json"), out)
        with open(os.path.join(C.SONUC, "pc", a.cikti + ".md"), "w", encoding="utf-8") as f:
            f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
