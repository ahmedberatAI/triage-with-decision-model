# -*- coding: utf-8 -*-
"""Esit yanlis uyari butcesi (ON_KAYIT.md, 23 Aralik 00.05): esik, ayni sahanin olaysiz videolarinda saatte en cok B dakika uyari
verecek en dusuk degerdir (etiket gerekmez); test videolarina aynen uygulanir ve olay yakalama orani karsilastirilir.

python3 esit_butce.py shanghaitech|avenue [--boot 1000] [--sina] [--ek-kol S1=S1 Ms=Ms ... --cift S1:C ... --cikti-ek _s1]
"""
import argparse
import os

import numpy as np

import common as C
import etiketsiz_deger as D
import etiketsiz_kos as EK
import s0_kos as S0

BUTCE = (1.0, 2.0, 5.0, 10.0)
ETIKETSIZ = ("R0", "C", "C-T")


def yukle(ds, onek, etiketli, gecikme_ms=1098, adim_s=1.5, ek_kol=()):
    """onek: <ds> (test) ya da <ds>_normal -> {kol: {vid: S[T, K]}}"""
    fps, kol = C.get_dataset_cfg(ds)["fps"], {}
    for k, ek in [(k, "") for k in ETIKETSIZ] + [(k, e) for k, e in etiketli]:
        y = os.path.join(EK.KOK, "%s_%s%s.npz" % (onek, k, ek))
        if os.path.exists(y):
            z = np.load(y)
            kol[k] = {v: z[v] for v in z.files}
    T = {v: len(s) for v, s in kol["R0"].items()}
    kol["S0"], _ = S0.s0_skor(os.path.join(EK.KOK, "%s_S0_secim.jsonl" % onek), T, int(round(gecikme_ms / 1000.0 * fps)), int(round(adim_s * fps)))
    kol["S0+"] = {v: EK.toplam_kural(s) for v, s in kol["S0"].items()}
    kol["KD"], _ = EK.kademeli(kol["C"], kol["S0"], fps)
    for e in ek_kol:
        import yanlis_uyari as YU
        ad, kol[ad] = YU.kol_oku(onek, e, T, fps, gecikme_ms, adim_s)
        if ad[:2] in ("S1", "S2", "S3", "S4"):  # S1 -> KD1, S4 -> KD4
            kol["KD" + ad[1:]], _ = EK.kademeli(kol["C"], kol[ad], fps)
    return kol


def nadirlik(Sn, S):
    """Tur basina: olaysiz goruntude en az bu kadar yuksek skorun gorulme sikligi q; dondurulen deger 1 - q (buyuk = nadir).
    Sifir skor hicbir zaman uyari olamaz (-1)."""
    out = np.empty(S.shape, np.float64)
    for j in range(S.shape[1]):
        a = np.sort(Sn[:, j])
        q = (len(a) - np.searchsorted(a, S[:, j], side="left")) / float(len(a))
        out[:, j] = np.where(S[:, j] > 0, 1.0 - q, -1.0)
    return out


def esik(m, butce_dk):
    """m: olaysiz karelerin skoru. Uyarili kare sayisi butceyi asmayan en dusuk esik; butceye ulasilamiyorsa sonsuz.
    Skoru sifir (ya da -1) olan kare hicbir esikte uyari sayilmaz."""
    izin = int(np.floor(butce_dk / 60.0 * len(m) + 1e-9))
    d = np.unique(m[m > 0])[::-1]  # buyukten kucuge
    if not len(d):
        return 1e-12
    n = len(m) - np.searchsorted(np.sort(m), d, side="left")  # m >= d olan kare sayisi
    i = np.nonzero(n <= izin)[0]
    if not len(i):
        return np.nextafter(d[0], np.inf)  # olaysiz goruntude hic gorulmemis bir skor gerekir
    if i[-1] + 1 == len(d):
        return 1e-12  # sifirdan buyuk butun skorlar butceye sigiyor
    return np.nextafter(d[i[-1] + 1], np.inf)  # bir sonraki deger butceyi asar: onun hemen ustu


def sayimlar(m, mk, E_, V, k, tau, fps):
    """-> [video, 10] sayimlar: butun olaylar ve (k turleriyle) grup"""
    a = np.stack([D.sayim(E_[v]["anom"], E_[v]["anom"], m[v] >= tau, fps, E_[v].get("belirsiz")) for v in V])
    b = np.stack([D.sayim(E_[v]["cats"][:, k].max(1), E_[v]["anom"], mk[v] >= tau, fps, E_[v].get("belirsiz")) for v in V])
    return a, b


def bir_kol(Sn, S, E_, Vn, V, k, fps, kip, boot, pn, pt):
    """-> {butce: {esik, yakalama, yakalama_vk, ya_dk(test), f1, boot: [n, 2]}}"""
    def donustur(ornek):
        Xn = np.concatenate([Sn[v] for v in ornek])
        if kip == "tek":
            return Xn.max(1), {v: S[v].max(1) for v in V}, {v: S[v][:, k].max(1) for v in V}
        Rn = nadirlik(Xn, Xn)
        R = {v: nadirlik(Xn, S[v]) for v in V}
        return Rn.max(1), {v: R[v].max(1) for v in V}, {v: R[v][:, k].max(1) for v in V}
    out = {}
    mn, m, mk = donustur(Vn)
    for B in BUTCE:
        t = esik(mn, B)
        a, b = sayimlar(m, mk, E_, V, k, t, fps)
        A, G = D.olcut(a.sum(0), fps), D.olcut(b.sum(0), fps)
        out[B] = {"esik": float(t), "olaysizda_dk": 60.0 * float((mn >= t).mean()), "yakalama": A["yakalama"], "yakalama_vk": G["yakalama"], "ya_dk_test": A["ya_dk"], "f1": A["f1"], "f1_vk": G["f1"], "_b": []}
    for i in range(boot):
        mn, m, mk = donustur([Vn[j] for j in pn[i]])
        for B in BUTCE:
            a, b = sayimlar(m, mk, E_, V, k, esik(mn, B), fps)
            A, G = a[pt[i]].sum(0), b[pt[i]].sum(0)
            out[B]["_b"].append([D.oran(A[1], A[0]), D.oran(G[1], G[0])])
    for B in BUTCE:
        out[B]["_b"] = np.array(out[B]["_b"])
    return out


def ozetle(b):
    return [round(float(x), 3) for x in np.nanpercentile(b, [2.5, 97.5])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ds", choices=["shanghaitech", "avenue", "ucsd", "caviar"])
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--etiket", help="etiket npz'i (etiket_aktar.py); verilmezse labels.py ile okunur")
    ap.add_argument("--ek-kol", nargs="*", default=[], help="ad=dosya[@aralik,gecikme] (sonuclar/pc)")
    ap.add_argument("--cift", nargs="*", default=[], help="ek eslestirilmis farklar, A:B")
    ap.add_argument("--cikti-ek", default="")
    a = ap.parse_args()
    fps, ch = C.get_dataset_cfg(a.ds)["fps"], C.get_dataset_cfg(a.ds)["cats"]
    ave = a.ds != "shanghaitech"  # etiketli kollar baska sahadan aktarilmis
    Kn = yukle(a.ds, a.ds + "_normal", [(k, "") for k in ("D", "R", "Rortak", "M")] if ave else [], ek_kol=a.ek_kol)
    Kt = yukle(a.ds, a.ds, [(k, "_aktarim") for k in ("D", "R", "Rortak", "M")] if ave else [], ek_kol=a.ek_kol)
    kollar = [k for k in ("R0", "C", "C-T", "S0", "S0+", "KD", "D", "R", "Rortak", "M") if k in Kn and k in Kt]
    kollar += [k for k in Kn if k in Kt and k not in kollar]
    Vn, V = sorted(Kn["R0"]), sorted(Kt["R0"])
    if a.etiket:
        z = np.load(a.etiket)
        E_ = {v: {"anom": z[v + "_anom"], "cats": z[v + "_cats"]} for v in V}
    else:
        import temiz_test as TT
        E_ = TT.etiket(a.ds, {v: len(Kt["R0"][v]) for v in V})
    G = D.GRUP[a.ds]
    k = [ch.index(t) for t in G["varlik"] + G["kinematik"]]
    rng = np.random.RandomState(0)
    pn, pt = rng.randint(0, len(Vn), (a.boot, len(Vn))), rng.randint(0, len(V), (a.boot, len(V)))
    import multiprocessing as mp
    isler = [(kol, kip) for kip in ("tek", "nadir") for kol in kollar]
    with mp.Pool(a.jobs) as pool:
        sonuc = pool.starmap(bir_kol, [(Kn[kol], Kt[kol], E_, Vn, V, k, fps, kip, a.boot if kip == "tek" else min(a.boot, 300), pn, pt) for kol, kip in isler], chunksize=1)
    R = {kol + ("" if kip == "tek" else "-N"): r for (kol, kip), r in zip(isler, sonuc)}
    J = {}
    ner = sum(len(C.runs(E_[v]["anom"] > 0)) for v in V), sum(len(C.runs(E_[v]["cats"][:, k].max(1) > 0)) for v in V)
    print("%s: esik %d olaysiz videodan (%.1f dk); test %d video, %d olay (%d varlik + kinematik)" % (a.ds, len(Vn), sum(len(Kn["R0"][v]) for v in Vn) / fps / 60, len(V), ner[0], ner[1]))
    for ad, i in (("butun olaylar", 0), ("varlik + kinematik", 1)):
        print("\nYakalama orani, %s\n| Kol | %s |\n|---%s|" % (ad, " | ".join("%g dk/saat" % B for B in BUTCE), "|---" * len(BUTCE)))
        for n, r in R.items():
            print("| %s | " % n + " | ".join("%.2f [%.2f–%.2f]" % ((r[B]["yakalama_vk" if i else "yakalama"],) + tuple(ozetle(r[B]["_b"][:, i]))) for B in BUTCE) + " |")
    print("\nTest videolarinin olaysiz bolumlerinde gerceklesen yanlis uyari (dk/saat) ve bilesik F1 (butun / v+k), B = 5")
    for n, r in R.items():
        print("| %s | esik %.4f | olaysizda %.1f | testte %.1f | F1 %.3f / %.3f |" % (n, r[5.0]["esik"], r[5.0]["olaysizda_dk"], r[5.0]["ya_dk_test"], r[5.0]["f1"], r[5.0]["f1_vk"]))
    print("\nEslestirilmis farklar, yakalama orani (butun olaylar; varlik + kinematik)")
    for x, y in (("S0", "C"), ("S0", "R0"), ("KD", "C"), ("KD", "S0"), ("S0-N", "C-N"), ("S0-N", "R0-N"), ("KD-N", "C-N"), ("S0-N", "S0"), ("KD-N", "KD"), ("S0", "Rortak"), ("S0-N", "Rortak-N"), ("KD-N", "Rortak-N")) + tuple(tuple(c.split(":")) for c in a.cift):
        if x in R and y in R:
            for B in BUTCE:
                n = min(len(R[x][B]["_b"]), len(R[y][B]["_b"]))
                d = R[x][B]["_b"][:n] - R[y][B]["_b"][:n]
                f = [R[x][B]["yakalama"] - R[y][B]["yakalama"], R[x][B]["yakalama_vk"] - R[y][B]["yakalama_vk"]]
                J["%s-%s %g" % (x, y, B)] = [[f[i]] + ozetle(d[:, i]) for i in (0, 1)]
                if B in (2.0, 5.0):
                    print("- %s − %s, B = %g: %+.2f [%+.2f; %+.2f]; %+.2f [%+.2f; %+.2f]" % (x, y, B, f[0], *ozetle(d[:, 0]), f[1], *ozetle(d[:, 1])))
    for n, r in R.items():
        J[n] = {str(B): dict({q: v for q, v in r[B].items() if q != "_b"}, ci=[ozetle(r[B]["_b"][:, 0]), ozetle(r[B]["_b"][:, 1])]) for B in BUTCE}
    C.save_json(os.path.join(EK.KOK, "%s_esit_butce%s.json" % (a.ds, a.cikti_ek)), J)


if __name__ == "__main__":
    main()
