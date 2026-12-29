# -*- coding: utf-8 -*-
"""Normal video testi: iki veri kumesinin hic kullanilmamis egitim videolari yalnizca normal goruntu icerir; her uyari yanlistir.

python3 normal_test.py skor  [--jobs 6]     -> R0, C, C-T ve (butun ShanghaiTech test etiketleriyle ayarlanmis) D, R, Rortak, M skorlari
python3 normal_test.py deger [--gecikme-ms 1098]  -> normal goruntunun bir saatinde uyarili dakika ve uyari sayisi
S0 kosulari s0_kos.py ile uretilir (<kume>_S0_secim.jsonl, <kume>_S0-P_secim.jsonl).
"""
import argparse
import glob
import json
import multiprocessing as mp
import os

import numpy as np

import common as C
import etiketsiz_kos as EK
import s0_kos as S0

KOK = EK.KOK
KUME = {"shanghaitech": "shanghaitech_normal", "avenue": "avenue_normal"}
TEMIZ = {"ucsd": "ucsd_normal", "caviar": "caviar_normal"}
SIRA = ["R0", "C", "C-T", "S0", "S0+", "S0-P", "S0-P+", "KD", "KD-P", "D", "R", "Rortak", "M"]


def dokumler(ds):
    return sorted(glob.glob(os.path.join(C.SONUC, "dumps", KUME[ds], "*.jsonl")))


def skor(a):
    import etiketli_kos as EL
    import rules as R
    X, L, fps = EL.yukle("shanghaitech", a.jobs)
    ck, V = C.get_dataset_cfg("shanghaitech")["cats"], sorted(X)
    pD, pR = EL.ayar_D(X, L, V, ck, fps, "hepsi"), EL.ayar_R(X, L, V, ck, fps, "hepsi")
    net, ema, tau = EL.ayar_M(X, L, V, ck, fps, "hepsi")
    y = C.load_json(os.path.join(KOK, "avenue_aktarim_ayar.json"))
    ayni = json.loads(json.dumps({"D": pD, "R": pR, "M_ema": ema, "M_tau": tau}))
    print("ayarlar, daha once kaydedilen aktarim ayariyla ayni:", {k: ayni[k] == y[k] for k in ayni}, flush=True)
    if a.temiz is not None:
        KUME.clear()
        KUME.update({k: TEMIZ[k] for k in (a.temiz or TEMIZ)})
    for ds in KUME:
        ch, f = C.get_dataset_cfg(ds)["cats"], C.get_dataset_cfg(ds)["fps"]
        with mp.Pool(a.jobs) as pool:
            out = pool.map(EK._bir, [(p, f, ds) for p in dokumler(ds)], chunksize=1)
            Xh = dict(pool.map(EL._ozellik, [(p, f) for p in dokumler(ds)]))
        S = {k: {v: o[k] for v, o in out} for k in out[0][1]}
        vars_, sessiz = R.default_params(ch)["cats"], {"enabled": False, "th": {}, "n": 1}
        tasi = lambda p, yeni: {"cats": {c: p["cats"][c] if c in ck else (vars_[c] if yeni else sessiz) for c in ch}}  # noqa: E731
        S["D"], S["R"] = EL.kural_uygula(tasi(pD, False), Xh, Xh, ch), EL.kural_uygula(tasi(pR, True), Xh, Xh, ch)
        if ds != "shanghaitech":
            S["Rortak"] = EL.kural_uygula(tasi(pR, False), Xh, Xh, ch)
        S["M"] = {}
        for v in Xh:
            P = net.forward(Xh[v])
            P = C.ema_per_video(P, np.array([v] * len(P)), ema) if ema else P
            s = np.zeros((len(P), len(ch)), np.float32)
            for i, c in enumerate(ch):
                if c in ck:
                    s[:, i] = P[:, 1 + ck.index(c)]
            s[np.arange(len(s)), s.argmax(1)] = 1.0 - P[:, 0]
            S["M"][v] = EL.olcekle(s, tau)
        for k, s in S.items():
            np.savez_compressed(os.path.join(KOK, "%s_%s.npz" % (KUME[ds], k)), **s)
        print(ds, "video", len(Xh), "kare", sum(map(len, Xh.values())), {k: len(s) for k, s in S.items()}, flush=True)


def say(u):
    return np.array([int(u.sum()), len(u), len(C.runs(u))], float)


def deger(a):
    R_ = {}
    for ds in KUME:
        fps, ch = C.get_dataset_cfg(ds)["fps"], C.get_dataset_cfg(ds)["cats"]
        kol = {}
        for k in SIRA:
            y = os.path.join(KOK, "%s_%s.npz" % (KUME[ds], k))
            if os.path.exists(y):
                z = np.load(y)
                kol[k] = {v: z[v] for v in z.files}
        T = {v: len(s) for v, s in kol["R0"].items()}
        for k in ("S0", "S0-P"):
            y = os.path.join(KOK, "%s_%s_secim.jsonl" % (KUME[ds], k))
            if os.path.exists(y):
                kol[k], _ = S0.s0_skor(y, T, int(round(a.gecikme_ms / 1000.0 * fps)), int(round(a.adim_s * fps)))
                eksik = sum(1 for l in open(os.path.join(KOK, "%s_ozet%s.jsonl" % (KUME[ds], "P" if k == "S0-P" else "")), encoding="utf-8")) - (sum(1 for l in open(y, encoding="utf-8")) - 1)
                if eksik:
                    print("UYARI: %s %s kosusunda %d pencere eksik" % (ds, k, eksik))
                kol[k + "+"] = {v: EK.toplam_kural(s) for v, s in kol[k].items()}
                kol["KD" + k[2:]], _ = EK.kademeli(kol["C"], kol[k], fps)
        V, N = sorted(T), {}
        pick = [np.random.RandomState(0).randint(0, len(V), (2000, len(V)))][0]
        print("\n%s: %d normal video, %.1f dakika\n| Kol | Yanlış uyarı (dk/saat) | Uyarı sayısı (saatte) | En çok yanlış uyarı veren türler (toplam s) |\n|---|---|---|---|" % (KUME[ds], len(V), sum(T.values()) / fps / 60))
        for k in [k for k in SIRA if k in kol]:
            n = np.stack([say(kol[k][v].max(1) >= 0.5) for v in V])
            N[k] = n
            f = lambda c: (60 * c[..., 0] / c[..., 1], c[..., 2] / (c[..., 1] / fps / 3600))  # noqa: E731
            m, b = f(n.sum(0)), f(n[pick].sum(1))
            t = np.zeros(len(ch))
            for v in V:
                s = kol[k][v]
                t += np.bincount(s.argmax(1)[s.max(1) >= 0.5], minlength=len(ch)) / float(fps)
            en = ", ".join("%s %.0f" % (ch[i], t[i]) for i in np.argsort(-t)[:3] if t[i] > 0)
            R_["%s %s" % (ds, k)] = {"dk": m[0], "dk_ci": np.percentile(b[0], [2.5, 97.5]).tolist(), "say": m[1], "say_ci": np.percentile(b[1], [2.5, 97.5]).tolist(), "tur_s": dict(zip(ch, t.round(1).tolist()))}
            print("| %s | %.1f [%.1f–%.1f] | %.0f [%.0f–%.0f] | %s |" % (k, m[0], *np.percentile(b[0], [2.5, 97.5]), m[1], *np.percentile(b[1], [2.5, 97.5]), en))
        for x, y in (("S0", "R0"), ("S0", "C"), ("S0", "R"), ("S0-P", "S0"), ("S0-P", "R0"), ("S0-P", "C"), ("S0-P", "R"), ("KD", "C"), ("KD-P", "KD"), ("KD-P", "R")):
            if x in N and y in N:
                d = lambda c, e: 60 * (c[..., 0] - e[..., 0]) / c[..., 1]  # noqa: E731
                q = np.percentile(d(N[x][pick].sum(1), N[y][pick].sum(1)), [2.5, 97.5])
                R_["%s %s-%s" % (ds, x, y)] = [float(d(N[x].sum(0), N[y].sum(0)))] + q.tolist()
                print("- %s − %s: %+.1f [%+.1f; %+.1f] dk/saat" % (x, y, d(N[x].sum(0), N[y].sum(0)), *q))
    C.save_json(os.path.join(KOK, "normal_test.json"), R_)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ne", choices=["skor", "deger"])
    ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--temiz", nargs="*", choices=list(TEMIZ), help="temiz test kumelerinin olaysiz kayitlari (UCSD, CAVIAR)")
    ap.add_argument("--gecikme-ms", type=float, default=1098)
    ap.add_argument("--adim-s", type=float, default=1.5)
    a = ap.parse_args()
    {"skor": skor, "deger": deger}[a.ne](a)
