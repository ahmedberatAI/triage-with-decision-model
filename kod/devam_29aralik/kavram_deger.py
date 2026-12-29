# -*- coding: utf-8 -*-
"""29 Aralik deneylerinin gercek videolardaki degerlendirmesi (tanimlar ON_KAYIT.md, 29 Aralik; etiketler yalniz burada okunur).
 video  : tek kavram cumlesi ("tekerlekli hicbir sey") -> ShanghaiTech'in tekerlekli tur olaylari ve UCSD'nin butun olaylari
 sonradan: tur sozlesmeye sonradan eklenirse; oteki turler yazilan kurallarda, eklenen tur karar modelinde (raporda onerilen duzen)
  python devam_29aralik/kavram_deger.py [--boot 2000]   -> sonuclar/pc/kavram_video.json"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import common as C  # noqa: E402
import esit_butce as EB  # noqa: E402
import etiketsiz_deger as D  # noqa: E402
import temiz_test as TT  # noqa: E402
import yanlis_uyari as YU  # noqa: E402

TEK = ("bicycle", "car", "motorcycle", "skateboarding", "hand_truck")
PC = os.path.join(C.SONUC, "pc")


def kol(kume, dosya, T, fps):
    return YU.kol_oku(kume, "x=" + dosya, T, fps, 1098.0, 1.5)[1]


def boy(kume):
    z = np.load(os.path.join(EB.EK.KOK, "%s_R0.npz" % kume))
    return {v: len(z[v]) for v in z.files}


def ar(x):
    return [float(v) for v in np.nanpercentile(x, [2.5, 97.5])]


def ozet(B, P, ad):
    """B: {kol: [bolum, 5]} -> nokta + aralik"""
    o = {}
    for k, c in B.items():
        m, b = TT.olc(c.sum(0)), np.array([TT.olc(x) for x in c[P].sum(1)])
        o[k] = {"f1": [float(m[0])] + ar(b[:, 0]), "yakalama": [float(m[1])] + ar(b[:, 1]), "olay": int(c[:, 0].sum()), "yakalanan": int(c[:, 1].sum()), "yanlis_dk_saat": float(m[3]), "_b": b}
        print("  %-26s yakalanan %3d/%3d (%%%.0f)  F1 %.3f [%.3f, %.3f]  olay disi yanlis uyari %.1f dk/saat" % (k, o[k]["yakalanan"], o[k]["olay"], 100 * m[1], *o[k]["f1"], m[3]), flush=True)
    return o


def video(a):
    out = {}
    for ds, KOL, sut in (("shanghaitech", {"cumle_en": ("K1", 0.60, [-1]), "cumle_tr": ("K1tr", 0.60, [-1]), "bes_madde": ("S30", 0.60, TEK), "yazilan_kural": ("Ce", 0.5, TEK), "yeniden_yazilan_kural": ("CK", 0.39, [-1])}, TEK),
                         ("ucsd", {"cumle_en": ("K1", 0.60, None), "cumle_tr": ("K1tr", 0.60, None), "uc_madde": ("S30", 0.60, None), "yazilan_kural": ("Ce", 0.5, None), "yeniden_yazilan_kural": ("CK", 0.39, None)}, None)):
        fps, ct = C.get_dataset_cfg(ds)["fps"], list(C.get_dataset_cfg(ds)["cats"])
        T, TN = boy(ds), boy(ds + "_normal")
        E_ = TT.etiket(ds, T)
        V = sorted(T)
        B, N = {}, {}
        for k, (d, e, s) in KOL.items():
            if not any(os.path.exists(os.path.join(PC, "%s_%s%s" % (ds, d, u))) for u in (".npz", ".jsonl")):
                print("yok:", ds, d)
                continue
            ix = None if s is None else [ct.index(x) if isinstance(x, str) else x for x in s]
            sec = lambda S: (S.max(1) if ix is None else S[:, ix].max(1)) >= e  # noqa: E731, B023
            S, SN = kol(ds, d, T, fps), kol(ds + "_normal", d, TN, fps)
            yg = {v: E_[v]["anom"] if sut is None else E_[v]["cats"][:, [ct.index(x) for x in sut]].max(1) for v in V}
            B[k] = np.concatenate([TT.bolum_sayim(yg[v], E_[v]["anom"], sec(S[v]), fps, E_[v].get("belirsiz")) for v in V])
            N[k] = 60.0 * float(np.concatenate([sec(SN[v]) for v in SN]).mean())
        P = np.random.RandomState(0).randint(0, len(B["cumle_en"]), (a.boot, len(B["cumle_en"])))
        print(ds, "bolum", len(B["cumle_en"]), flush=True)
        o = ozet(B, P, ds)
        ref = "bes_madde" if ds == "shanghaitech" else "uc_madde"
        for k in [k for k in o if k != ref]:
            f, y = o[k]["_b"][:, 0] - o[ref]["_b"][:, 0], o[k]["_b"][:, 1] - o[ref]["_b"][:, 1]
            o[k]["fark_f1"], o[k]["fark_yakalama"] = [o[k]["f1"][0] - o[ref]["f1"][0]] + ar(f), [o[k]["yakalama"][0] - o[ref]["yakalama"][0]] + ar(y)
            print("  %-26s ayri maddelere gore F1 %+.3f [%+.3f, %+.3f]" % (k, *o[k]["fark_f1"]))
        for k in o:
            o[k].pop("_b")
            o[k]["olaysiz_dk_saat"] = N[k]
        print("  olaysiz kayitta dk/saat:", {k: round(v, 1) for k, v in N.items()}, flush=True)
        out[ds] = o
    return out


def sonradan(a):
    out, top = {}, {}
    for ds in ("shanghaitech", "avenue"):
        fps, ct = C.get_dataset_cfg(ds)["fps"], list(C.get_dataset_cfg(ds)["cats"])
        T, TN = boy(ds), boy(ds + "_normal")
        E_, V = TT.etiket(ds, T), sorted(T)
        S, R = kol(ds, "S30e", T, fps), kol(ds, "Ce", T, fps)
        SN, RN = kol(ds + "_normal", "S30e", TN, fps), kol(ds + "_normal", "Ce", TN, fps)
        o_, q_ = D.pay(fps)
        for j, t in enumerate(ct):
            ev = [(v, b, e) for v in V for b, e in C.runs(E_[v]["cats"][:, j] > 0)]
            if len(ev) < 5:
                continue
            yak = lambda X: sum(bool((X[v][max(b - o_, 0):e + 1 + q_, j] >= 0.5).any()) for v, b, e in ev)  # noqa: E731, B023
            ot = [i for i in range(len(ct)) if i != j]
            KOL = {"tur_bilinmiyor": {v: R[v][:, ot].max(1) for v in V}, "cumleyle_eklendi": {v: np.maximum(R[v][:, ot].max(1), S[v][:, j]) for v in V}, "kural_yazildi": {v: R[v].max(1) for v in V}}
            B = {k: np.concatenate([TT.bolum_sayim(E_[v]["anom"], E_[v]["anom"], X[v] >= 0.5, fps, E_[v].get("belirsiz")) for v in V]) for k, X in KOL.items()}
            dk = lambda X: 60.0 * float(np.concatenate([X[v][:, j] >= 0.5 for v in X]).mean())  # noqa: E731, B023
            r = {"olay": len(ev), "cumleyle": yak(S), "kuralla": yak(R), "f1": {k: float(TT.olc(c.sum(0))[0]) for k, c in B.items()}, "olaysiz_dk_saat": {"cumleyle": dk(SN), "kuralla": dk(RN)}}
            out["%s/%s" % (ds, t)] = r
            P = np.random.RandomState(0).randint(0, len(B["kural_yazildi"]), (a.boot, len(B["kural_yazildi"])))
            top["%s/%s" % (ds, t)] = {k: np.array([TT.olc(x)[0] for x in c[P].sum(1)]) for k, c in B.items()}
            print("%-26s olay %2d  dogru turle: cumleyle %2d, kuralla %2d | F1 turu bilmeden %.3f, cumleyle %.3f, kuralla %.3f | olaysiz dk/saat %.1f / %.1f" % (
                "%s/%s" % (ds, t), r["olay"], r["cumleyle"], r["kuralla"], r["f1"]["tur_bilinmiyor"], r["f1"]["cumleyle_eklendi"], r["f1"]["kural_yazildi"], r["olaysiz_dk_saat"]["cumleyle"], r["olaysiz_dk_saat"]["kuralla"]), flush=True)
    n = {k: sum(r[k] for r in out.values()) for k in ("olay", "cumleyle", "kuralla")}
    f = {k: float(np.mean([r["f1"][k] for r in out.values()])) for k in ("tur_bilinmiyor", "cumleyle_eklendi", "kural_yazildi")}
    fb = {k: np.mean([x[k] for x in top.values()], 0) for k in f}
    g = {"n": n, "f1_ort": f, "cumleyle_eksi_bilinmiyor": [f["cumleyle_eklendi"] - f["tur_bilinmiyor"]] + ar(fb["cumleyle_eklendi"] - fb["tur_bilinmiyor"]),
         "cumleyle_eksi_kural": [f["cumleyle_eklendi"] - f["kural_yazildi"]] + ar(fb["cumleyle_eklendi"] - fb["kural_yazildi"])}
    print("TOPLAM", g)
    return {"tur": out, "toplam": g}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args()
    C.save_json(os.path.join(PC, "kavram_video.json"), {"video": video(a), "sonradan": sonradan(a)})
