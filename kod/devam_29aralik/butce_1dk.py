# -*- coding: utf-8 -*-
"""1 dk/saat siniri (29 Aralik; 24 Aralik betiginin ayni tanimlariyla, yalniz sinir farkli). Yanlis uyari siniri daralinca ne olur? (ikincil cozumleme: ON_KAYIT.md 24 Aralik 10.48 "esit yanlis uyari butcesinde"; hicbir esik ya da tanim buna gore degistirilmez)
Sinirlar B = 10, 5, 2 dk/saat. Iki esikleme:
  tasinan: esik iki gelistirme kumesinin olaysiz kayitlarinda ortalama yanlis uyari <= B olacak en dusuk deger; hedef kumelere aynen tasinir (rapordaki kural)
  saha   : esik hedef kumenin kendi olaysiz kaydinda ayni kuralla bulunur
R0A: hazir kurallar hedef kumenin kendi olaysiz kaydinda B'ye kadar sikilir (yaygin_rakipler.kural ile ayni adimlar); iki esiklemede de aynidir.
NK, OK ve H her kameranin olaysiz kaydini ister: hedeflerin hepsinde yoksa ortalamaya girmez, tek tek verilir.
  python devam_24aralik/butce_duyarlik.py                                      gelistirme kumeleri -> sonuclar/pc/butce_duyarlik.json
  python devam_24aralik/butce_duyarlik.py --hedef ucsd caviar --cikti butce_temiz   (temiz testten SONRA; BEHAVE'in olaysiz kaydi yok)
  ... --etiketsiz    yalniz esikler ve olaysiz kayittaki yanlis uyari; etiket okunmaz"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common as C  # noqa: E402
import esit_butce as EB  # noqa: E402
import features as F  # noqa: E402
import rules as R  # noqa: E402
import sc_kol as SC  # noqa: E402
import temiz_test as TT  # noqa: E402
import yaygin_rakipler as YR  # noqa: E402

GEL, BUT, KOL = ("shanghaitech", "avenue"), (1.0,), ("R0", "C", "S30", "SC30", "NK", "OK", "H")
ap = argparse.ArgumentParser()
ap.add_argument("--hedef", nargs="+", default=list(GEL))
ap.add_argument("--cikti", default="butce_duyarlik")
ap.add_argument("--etiketsiz", action="store_true")
a = ap.parse_args()
fps = {d: C.get_dataset_cfg(d)["fps"] for d in set(GEL) | set(a.hedef)}


def oku(ds, onek):
    ek = ["%s=%s" % (k, k) for k in KOL[2:] if k != "SC30" and any(os.path.exists(os.path.join(C.SONUC, "pc", "%s_%s%s" % (onek, k, u))) for u in (".npz", ".jsonl"))]
    X = EB.yukle(ds, onek, [], ek_kol=ek)
    X["SC30"] = {v: SC.birlestir(X["C"][v], X["S30"][v]) for v in X["C"]}  # sc_kol.py'deki tanim
    y = os.path.join(C.SONUC, "pc", onek + "_SC30.npz")
    if os.path.exists(y):
        z = np.load(y)
        assert max(float(np.abs(z[v] - X["SC30"][v]).max()) for v in z.files) < 1e-6, onek
    return {k: X[k] for k in KOL if k in X}


def esik(P, B):
    """P: olaysiz kare puanlari (kume listesi). Kumelerin ortalama yanlis uyarisi <= B olan en dusuk esik; 10 icin rapordaki 0,01 adimi, dar sinirlarda 0,001"""
    for i in range(10, 1000, 10 if B == 10 and len(P) > 1 else 1):
        if np.mean([60 * (p >= i / 1000.0).mean() for p in P]) <= B:
            return i / 1000.0
    return None


def r0a(ds, X, B):
    cats = list(C.get_dataset_cfg(ds)["cats"])
    par, kat = R.default_params(cats), {c: 1.0 for c in cats}
    puan = lambda o: {v: R.rule_scores(x, F.FEATURE_NAMES, par, cats, np.array(["v"] * len(x))) for v, x in X[o].items()}  # noqa: E731
    for _ in range(400):
        U = np.concatenate(list(puan(ds + "_normal").values())) >= 0.5
        if 60 * U.any(1).mean() <= B:
            break
        c = cats[int(np.argmax([(U[:, j] & (U.sum(1) == 1)).mean() + 1e-3 * U[:, j].mean() for j in range(len(cats))]))]
        kat[c] = round(kat[c] + 0.1, 1)
        rd = R.RULE_DEFS[c]
        for f, op, ad in rd["conds"]:
            t = rd["th"][ad]
            par["cats"][c]["th"][ad] = (min(t * kat[c], 0.95) if f.startswith("conf") else t * kat[c]) if op == ">=" else t / kat[c]
    return puan(ds), 60 * float(U.any(1).mean()), {c: k for c, k in kat.items() if k > 1}


Ngel = {d: oku(d, d + "_normal") for d in GEL}
N = {d: Ngel[d] if d in GEL else oku(d, d + "_normal") for d in a.hedef}
duz = lambda X, k: np.concatenate([s.max(1) for s in X[k].values()])  # noqa: E731
X = {d: {o: {v: F.compute_features(YR.kareler(o, v, fps[d]), fps=fps[d]) for v in YR.videolar(o)} for o in (d, d + "_normal")} for d in a.hedef}
S = {d: oku(d, d) for d in a.hedef}
E = {} if a.etiketsiz else {d: TT.etiket(d, {v: len(s) for v, s in S[d]["R0"].items()}) for d in a.hedef}
seg = lambda d, P, t: np.concatenate([TT.bolum_sayim(E[d][v]["anom"], E[d][v]["anom"], P[v].max(1) >= t, fps[d], E[d][v].get("belirsiz")) for v in sorted(E[d])])  # noqa: E731
rng, pk, out = np.random.RandomState(0), {}, {}
for B in BUT:
    sik = {d: r0a(d, X[d], B) for d in a.hedef}
    for d in a.hedef:
        print("R0A %s, sinir %g: olaysiz %.1f dk/saat, sikilan %s" % (d, B, sik[d][1], sik[d][2]))
    for kip in ("tasinan", "saha"):
        G, sat = {}, {}
        for k in ("R0A",) + KOL:
            kume = [d for d in a.hedef if k == "R0A" or (k in S[d] and k in N[d])]
            t = {d: 0.5 if k == "R0A" else esik([duz(Ngel[g], k) for g in GEL], B) if kip == "tasinan" else esik([duz(N[d], k)], B) for d in kume}
            if not kume or None in t.values():
                sat[k] = None
                print("%-7s %g dk/saat %-5s esikle inilemiyor" % (kip, B, k))
                continue
            bos = {d: sik[d][1] if k == "R0A" else 60 * float((duz(N[d], k) >= t[d]).mean()) for d in kume}
            sat[k] = {"kume": kume, "esik": t, "olaysiz": bos}
            if not a.etiketsiz:
                G[k] = {d: seg(d, sik[d][0] if k == "R0A" else S[d][k], t[d]) for d in kume}
                M = {d: TT.olc(g.sum(0)) for d, g in G[k].items()}
                sat[k].update(f1={d: float(m[0]) for d, m in M.items()}, yakalama={d: float(m[1]) for d, m in M.items()}, f1_ort=float(np.mean([m[0] for m in M.values()])))
            print("%-7s %g dk/saat %-5s esik %s | olaysiz %s" % (kip, B, k, " / ".join("%.3f" % x for x in t.values()), " / ".join("%.1f" % x for x in bos.values()))
                  + ("" if a.etiketsiz else " | F1 %s ort %.3f | yakalama %s" % (" / ".join("%.3f" % x for x in sat[k]["f1"].values()), sat[k]["f1_ort"], " / ".join("%.2f" % x for x in sat[k]["yakalama"].values()))), flush=True)
        if G:
            for d in a.hedef:
                if d not in pk:
                    pk[d] = rng.randint(0, len(G["R0A"][d]), (2000, len(G["R0A"][d])))
            b = np.mean([[TT.olc(x)[0] for x in G["SC30"][d][pk[d]].sum(1)] for d in a.hedef], 0) - np.mean([[TT.olc(x)[0] for x in G["R0A"][d][pk[d]].sum(1)] for d in a.hedef], 0)
            sat["SC30-R0A"] = [sat["SC30"]["f1_ort"] - sat["R0A"]["f1_ort"]] + [float(x) for x in np.nanpercentile(b, [2.5, 97.5])]
            print("%-7s %g dk/saat SC30 - R0A %+.3f [%+.3f, %+.3f]" % ((kip, B) + tuple(sat["SC30-R0A"])))
        out.setdefault(kip, {})["%g" % B] = sat
if not a.etiketsiz:
    C.save_json(os.path.join(C.SONUC, "pc", a.cikti + ".json"), out)
